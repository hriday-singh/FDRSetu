"""Stage 1: type by magic bytes, page count, hash, PDF context notes and signatures."""

import hashlib
import io
import logging
from typing import Any

import pymupdf

log = logging.getLogger(__name__)

MAGIC = {
    b"%PDF-": "application/pdf",
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
}


def sniff_type(data: bytes) -> str | None:
    return next((mime for magic, mime in MAGIC.items() if data.startswith(magic)), None)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def open_doc(data: bytes, content_type: str) -> pymupdf.Document:
    return pymupdf.open(stream=data, filetype=content_type.split("/")[1])


def count_pages(data: bytes, content_type: str) -> int:
    """Raises ValueError for corrupt or encrypted files."""
    try:
        with open_doc(data, content_type) as doc:
            if doc.needs_pass:
                raise ValueError("password-protected PDF")
            return int(doc.page_count)
    except (RuntimeError, pymupdf.FileDataError) as exc:
        raise ValueError("file cannot be opened") from exc


def pdf_meta(data: bytes) -> dict[str, Any]:
    """Context notes only, never proof: producer, dates, incremental saves, signatures."""
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        meta = doc.metadata or {}
        notes: dict[str, Any] = {
            "producer": meta.get("producer") or None,
            "creator": meta.get("creator") or None,
            "created": meta.get("creationDate") or None,
            "modified": meta.get("modDate") or None,
            "incremental_saves": max(data.count(b"%%EOF") - 1, 0),
        }
    notes["signatures"] = pdf_signatures(data)
    return notes


def pdf_signatures(data: bytes) -> list[dict[str, Any]]:
    """Embedded signatures with integrity status. Signer trust is not checked: no CCA roots here."""
    from pyhanko.pdf_utils.reader import PdfFileReader
    from pyhanko.sign.validation import validate_pdf_signature
    from pyhanko_certvalidator import ValidationContext

    out: list[dict[str, Any]] = []
    try:
        reader = PdfFileReader(io.BytesIO(data), strict=False)
        for sig in reader.embedded_signatures:
            status = validate_pdf_signature(sig, ValidationContext(allow_fetching=False))
            out.append(
                {
                    "field": sig.field_name,
                    "intact": bool(status.intact),
                    "covers_document": status.coverage is not None
                    and status.coverage.name == "ENTIRE_FILE",
                    "signer": status.signing_cert.subject.human_friendly,
                    "trusted": bool(status.trusted),
                }
            )
    except Exception as exc:  # a broken signature dictionary is a finding, not a crash
        log.warning("signature read failed: %s", exc)
        out.append({"error": "signature could not be read"})
    return out
