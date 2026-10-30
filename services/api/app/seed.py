"""Synthetic demo data. Run after applying migrations: `uv run python -m app.seed`.

Creates SYNTHETIC institutions and one user per role, syncs the rule files, and registers
SimBank's public key if SimBank is reachable. Safe to run twice."""

import os
import secrets
from datetime import date

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import audit
from app.config import get_settings
from app.db import SessionLocal
from app.models import Institution, TrustedKey, User
from app.models.enums import LandStatus, Ownership, Role
from app.rules.loader import sync
from app.security import hash_password

INSTITUTIONS = [
    dict(
        permanent_id="1-SYNTH-0001",
        name="Synthetic Institute of Technology (TEST DATA)",
        trust_name="Synthetic Educational Trust",
        ownership=Ownership.PRIVATE,
        land_status=LandStatus.LEASED_PRIVATE,
        inception_date=date(2019, 6, 1),
    ),
    dict(
        permanent_id="1-SYNTH-0002",
        name="Demo College of Management (TEST DATA)",
        trust_name="Demo Learning Society",
        ownership=Ownership.PRIVATE,
        land_status=LandStatus.OWNED,
        inception_date=date(2008, 4, 1),
    ),
]

USERS = [
    ("Institution User (synthetic)", "institution@fdrsetu.test", Role.INSTITUTION, None, 0),
    ("Scrutiny Officer (synthetic)", "scrutiny@fdrsetu.test", Role.SCRUTINY, None, None),
    ("Approving Officer (synthetic)", "approver@fdrsetu.test", Role.APPROVER, None, None),
    ("PGRC Desk (synthetic)", "pgrc@fdrsetu.test", Role.CLEARANCE, "pgrc", None),
    ("Vigilance Desk (synthetic)", "vigilance@fdrsetu.test", Role.CLEARANCE, "vigilance", None),
    ("Grant Bureau Desk (synthetic)", "grants@fdrsetu.test", Role.CLEARANCE, "grant_bureau", None),
    ("Approval Bureau (synthetic)", "bureau@fdrsetu.test", Role.APPROVAL_BUREAU, None, None),
    ("Council Desk (synthetic)", "council@fdrsetu.test", Role.COUNCIL, None, None),
    ("Admin (synthetic)", "admin@fdrsetu.test", Role.ADMIN, None, None),
    ("Auditor (synthetic)", "auditor@fdrsetu.test", Role.AUDITOR, None, None),
]


def main() -> None:
    password = os.environ.get("SEED_PASSWORD") or secrets.token_urlsafe(12)
    with SessionLocal() as session:
        sync(session)
        insts = []
        for data in INSTITUTIONS:
            inst = session.scalar(
                select(Institution).where(Institution.permanent_id == data["permanent_id"])
            )
            if inst is None:
                inst = Institution(**data)
                session.add(inst)
                session.flush()
            insts.append(inst)
        created = []
        for name, email, role, unit, inst_index in USERS:
            if session.scalar(select(User).where(User.email == email)):
                continue
            user = User(
                name=name,
                email=email,
                role=role,
                unit=unit,
                institution_id=insts[inst_index].id if inst_index is not None else None,
                password_hash=hash_password(password),
            )
            session.add(user)
            session.flush()
            created.append(email)
        admin = session.scalar(select(User).where(User.role == Role.ADMIN))
        _register_simbank_key(session, admin.id if admin else None)
        _register_aicte_key_with_simbank()
        audit.write(
            session,
            actor_id=None,
            action="seed.run",
            entity="system",
            entity_id="seed",
            new={"users": created},
        )
        session.commit()
    if created:
        print(f"Created {len(created)} synthetic users; password for all: {password}")
        print("  " + "\n  ".join(created))
    else:
        print("Seed data already present.")


def _register_simbank_key(session: Session, admin_id: int | None) -> None:
    settings = get_settings()
    try:
        pk = httpx.get(f"{settings.simbank_url}/public-key", timeout=5).json()
    except (httpx.HTTPError, ValueError):
        print("SimBank not reachable; add its key later under Admin > Trusted keys.")
        return
    exists = session.scalar(
        select(TrustedKey).where(
            TrustedKey.bank_id == pk["bank_id"], TrustedKey.key_id == pk["key_id"]
        )
    )
    if exists is None and admin_id is not None:
        session.add(
            TrustedKey(
                bank_id=pk["bank_id"],
                key_id=pk["key_id"],
                public_key=pk["public_key"],
                added_by=admin_id,
            )
        )
        print(f"Trusted SimBank key {pk['key_id']} registered.")


def _register_aicte_key_with_simbank() -> None:
    settings = get_settings()
    try:
        from app.services.release import public_key as get_aicte_key

        key_info = get_aicte_key()
        resp = httpx.post(
            f"{settings.simbank_url}/admin/keys",
            json={
                "key_id": key_info["key_id"],
                "owner": "AICTE",
                "public_key": key_info["public_key"],
            },
            timeout=5,
        )
        if resp.status_code in (200, 201):
            print(f"Registered AICTE key {key_info['key_id']} with SimBank.")
        else:
            print(f"SimBank key registration replied with status {resp.status_code}.")
    except Exception as exc:
        print(f"SimBank not reachable to register AICTE key ({exc}); register later via SimBank admin.")


if __name__ == "__main__":
    main()
