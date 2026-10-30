"""Runs stages 3 to 6 (plus extraction and seal findings) for one instrument.
Reads the DB, calls pure pipeline functions, then replaces this instrument's results in one
short transaction. Rerunnable at any time, e.g. after a correction or a rule change."""

from collections.abc import Iterable

from pydantic_core import to_jsonable_python
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import audit
from app.config import get_settings
from app.db import SessionLocal
from app.models import (
    Application,
    CheckResult,
    Document,
    FieldExtract,
    Institution,
    Instrument,
    LetterResult,
    SealCheck,
)
from app.models.enums import (
    DecisionStatus,
    DocKind,
    OwnerType,
    ScreeningStatus,
    SealResult,
    Severity,
)
from app.pipeline import amount, compare, dates, duplicates, priority
from app.pipeline.findings import Finding
from app.pipeline.normalise import parse_date
from app.repositories import documents as docs_repo
from app.repositories import records as records_repo
from app.rules.loader import RuleView, views

EVIDENCE_KINDS = {DocKind.FDR_ADVICE, DocKind.PAYMENT_RECEIPT}
OWNED_STAGES = ("extract", "compare", "dates", "duplicates", "amount", "seal", "flags", "letter")


def is_evidence(doc: Document) -> bool:
    return doc.kind in EVIDENCE_KINDS or doc.detected_kind in EVIDENCE_KINDS


def extracted_map(
    docs: Iterable[Document], fields: Iterable[FieldExtract]
) -> dict[str, list[compare.Extracted]]:
    ids = {d.id for d in docs}
    out: dict[str, list[compare.Extracted]] = {}
    for f in fields:
        if f.document_id in ids and f.value is not None:
            out.setdefault(f.field_name, []).append(
                compare.Extracted(f.document_id, f.value, f.raw_text or f.value)
            )
    return out


def _extract_findings(docs: list[Document], fields: list[FieldExtract]) -> list[Finding]:
    out = []
    by_doc: dict[int, dict[str, FieldExtract]] = {}
    for f in fields:
        by_doc.setdefault(f.document_id, {})[f.field_name] = f
    for d in docs:
        fs = by_doc.get(d.id, {})
        figures, words = fs.get("principal"), fs.get("amount_words")
        if figures and words and figures.value != words.value:
            out.append(
                Finding(
                    "extract",
                    "amount_words_match",
                    "extract@1",
                    "mismatch",
                    Severity.HIGH,
                    "Amount in figures does not match amount in words",
                    {"document_id": d.id, "figures": figures.value, "words": words.value},
                )
            )
        if d.detected_kind and d.detected_kind not in (DocKind.OTHER, d.kind):
            out.append(
                Finding(
                    "extract",
                    "kind_mismatch",
                    "extract@1",
                    "review",
                    Severity.LOW,
                    f"Uploaded as {d.kind}, reads like {d.detected_kind}",
                    {"document_id": d.id, "score": d.kind_score},
                )
            )
        if d.detected_kind == DocKind.OTHER:
            out.append(
                Finding(
                    "extract",
                    "kind_unclear",
                    "extract@1",
                    "review",
                    Severity.LOW,
                    "Document type unclear; a reviewer should pick it",
                    {"document_id": d.id, "score": d.kind_score},
                )
            )
    return out


def _seal_findings(session: Session, instrument_id: int) -> list[Finding]:
    latest: dict[int | None, SealCheck] = {}
    for s in docs_repo.seals_for(session, instrument_id):  # newest first
        latest.setdefault(s.document_id, s)
    sev = {
        SealResult.SEAL_VALID: Severity.INFO,
        SealResult.SEAL_MISMATCH: Severity.CRITICAL,
        SealResult.UNSEALED: Severity.INFO,
        SealResult.UNKNOWN_ISSUER: Severity.HIGH,
    }
    return [
        Finding(
            "seal",
            "seal_check",
            "seal@1",
            s.result,
            sev[SealResult(s.result)],
            f"Seal check: {s.result.replace('_', ' ')} (simulator)",
            {"document_id": s.document_id, "cert_id": s.cert_id, "differences": s.differences_json},
        )
        for s in latest.values()
    ]


def _amount_findings(
    session: Session, inst: Instrument, rules: dict[str, RuleView]
) -> list[Finding]:
    if inst.application_id is None:
        return [
            Finding(
                "amount",
                "required_deposit",
                "amount@1",
                "not_evaluated",
                Severity.INFO,
                "No application linked; amount rules not evaluated",
                {},
            )
        ]
    application = session.get(Application, inst.application_id)
    institution = session.get(Institution, inst.institution_id)
    assert application is not None and institution is not None
    payments = list(
        session.scalars(
            select(Instrument).where(
                Instrument.application_id == application.id,
                Instrument.decision_status != DecisionStatus.REJECTED,
            )
        )
    )
    facts = amount.Facts(
        ownership=institution.ownership,
        land_status=institution.land_status,
        region_category=institution.region_category,
        women_only=institution.women_only,
        pwd_only=institution.pwd_only,
        inception_date=institution.inception_date,
        academic_year=application.academic_year,
        application_type=application.type,
        programmes=[(p["discipline"], p["level"]) for p in application.programmes],
        submitted_paise=sum(p.principal for p in payments),
        payments=len(payments),
    )
    return amount.run(facts, rules)


def _duplicate_findings(session: Session, inst: Instrument, docs: list[Document]) -> list[Finding]:
    s = get_settings()
    key_matches = []
    if inst.bank_key and inst.number_norm:
        key_matches = [
            duplicates.KeyMatch(o.id, o.institution_id, o.principal, o.issue_date)
            for o in session.scalars(
                select(Instrument).where(
                    Instrument.bank_key == inst.bank_key,
                    Instrument.number_norm == inst.number_norm,
                    Instrument.id != inst.id,
                )
            )
        ]
    own = [duplicates.DocText(d.id, inst.id, d.text, d.phash) for d in docs if d.text]
    others: dict[int, duplicates.DocText] = {}
    for kind in {d.detected_kind for d in docs if d.text}:
        for o in docs_repo.similar_candidates(session, kind, inst.id, s.duplicate_scan_limit):
            others[o.id] = duplicates.DocText(o.id, o.owner_id, o.text, o.phash)
    return duplicates.run(
        instrument_id=inst.id,
        institution_id=inst.institution_id,
        chain_ids={i.id for i in records_repo.chain(session, inst)},
        principal=inst.principal,
        issue_date=inst.issue_date,
        key_matches=key_matches,
        own_docs=own,
        other_docs=list(others.values()),
        text_threshold=s.text_similarity_flag,
        phash_max=s.phash_max_distance,
    )


def _flag_findings(
    session: Session,
    inst: Instrument,
    docs: list[Document],
    fields: list[FieldExtract],
    rules: dict[str, RuleView],
    required: int | None,
) -> list[Finding]:
    kinds = {d.kind for d in docs} | {d.detected_kind for d in docs if d.detected_kind}
    if inst.application_id is not None:
        kinds |= set(
            session.scalars(
                select(Document.kind).where(
                    Document.owner_type == OwnerType.APPLICATION,
                    Document.owner_id == inst.application_id,
                )
            )
        )
    letters = {d.id for d in docs if DocKind.BANK_LETTER in (d.kind, d.detected_kind)}
    letter_lien = next(
        (
            int(f.value)
            for f in fields
            if f.document_id in letters and f.field_name == "lien_amount" and f.value
        ),
        None,
    )
    clauses = [
        priority.LetterClause(r.document_id, r.clause_id, r.state, r.quoted_text, r.page)
        for r in session.scalars(
            select(LetterResult)
            .where(LetterResult.document_id.in_(letters))
            .order_by(LetterResult.id)
        )
    ]
    return [
        *priority.missing_documents(inst.route, kinds, rules["required_documents"]),
        *priority.maturity_value(
            inst.principal,
            inst.rate,
            inst.issue_date,
            inst.maturity_date,
            inst.maturity_value,
            rules["maturity_value"],
        ),
        *priority.lien(
            inst.route,
            inst.principal,
            inst.lien_amount,
            inst.lien_beneficiary,
            required,
            letter_lien,
        ),
        *priority.letter(clauses),
        *priority.broken_signatures((d.id, d.pdf_meta) for d in docs),
    ]


def evaluate(session: Session, inst: Instrument) -> list[Finding]:
    s = get_settings()
    rules = views(session)
    docs = docs_repo.for_instrument(session, inst.id)
    fields = docs_repo.fields_for(session, [d.id for d in docs])
    evidence = [d for d in docs if is_evidence(d)]
    ex = extracted_map(evidence, fields)

    holding = rules["holding_period"]
    doc_dates = []
    for name in ("issue_date", "maturity_date"):
        for e in ex.get(name, []):
            parsed = parse_date(e.value)
            if parsed:
                doc_dates.append(dates.DocDate(e.document_id, name, parsed.value, e.raw))

    amount_findings = _amount_findings(session, inst, rules)
    required = next(
        (
            f.evidence.get("required")
            for f in amount_findings
            if f.rule_id == "required_deposit" and f.evidence.get("required")
        ),
        None,
    )
    findings = [
        *_extract_findings(docs, fields),
        *compare.run(inst.typed_fields(), ex, bool(evidence), s.name_match_min, s.name_review_min),
        *dates.run(
            route=inst.route,
            issue=inst.issue_date,
            maturity=inst.maturity_date,
            submitted_on=inst.created_at.date(),
            doc_dates=doc_dates,
            holding_years=int(holding.params["years"]),
            holding_ref=holding.ref,
            margin_days=s.date_tenure_margin_days,
            in_renewal_chain=inst.parent_instrument_id is not None,
        ),
        *_duplicate_findings(session, inst, docs),
        *amount_findings,
        *_seal_findings(session, inst.id),
        *_flag_findings(session, inst, docs, fields, rules, required),
    ]
    return findings


def _intake_findings(session: Session, instrument_id: int) -> list[Finding]:
    """Intake-stage flags (e.g. same file hash) are written at upload, outside this run."""
    return [
        Finding(r.stage, r.rule_id, r.rule_version, r.outcome, Severity(r.severity), r.message)
        for r in session.scalars(
            select(CheckResult).where(
                CheckResult.instrument_id == instrument_id, CheckResult.stage == "intake"
            )
        )
    ]


def run_checks(instrument_id: int) -> None:
    with SessionLocal() as session:
        inst = session.get(Instrument, instrument_id)
        if inst is None:
            return
        findings = evaluate(session, inst)
        session.execute(
            delete(CheckResult).where(
                CheckResult.instrument_id == inst.id, CheckResult.stage.in_(OWNED_STAGES)
            )
        )
        for f in findings:
            session.add(
                CheckResult(
                    instrument_id=inst.id,
                    stage=f.stage,
                    rule_id=f.rule_id,
                    rule_version=f.rule_version[:64],
                    outcome=f.outcome,
                    severity=f.severity,
                    message=f.message,
                    evidence_json=to_jsonable_python(f.evidence),
                )
            )
        has_docs = bool(docs_repo.for_instrument(session, inst.id))
        intake_flags = session.scalar(
            select(CheckResult.id)
            .where(CheckResult.instrument_id == inst.id, CheckResult.stage == "intake")
            .limit(1)
        )
        old = inst.screening_status
        old_priority = inst.review_priority
        inst.review_priority, inst.priority_reasons = priority.score(
            [*findings, *_intake_findings(session, inst.id)], views(session)["review_priority"]
        )
        if not has_docs:
            inst.screening_status = ScreeningStatus.CANNOT_EVALUATE
        elif any(f.is_flag for f in findings) or intake_flags:
            inst.screening_status = ScreeningStatus.FLAGS_PRESENT
        else:
            inst.screening_status = ScreeningStatus.NO_FLAGS
        versions = sorted({f.rule_version for f in findings})
        audit.write(
            session,
            actor_id=None,
            action="checks.run",
            entity="instrument",
            entity_id=inst.id,
            old={"screening_status": old, "review_priority": old_priority},
            new={
                "screening_status": inst.screening_status,
                "review_priority": inst.review_priority,
                "flags": sum(f.is_flag for f in findings),
                "results": len(findings),
            },
            rule_version=", ".join(versions)[:200],
        )
        session.commit()
