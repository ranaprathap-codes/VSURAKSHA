"""Seed rich Cyber Lab, Simulation CTF, and demo scenario data safely.

Idempotent: uses deterministic UUIDs and ON CONFLICT DO NOTHING so existing records remain intact.
Usage (from V-SURAKSHA/backend):
    python scripts/seed_test_scenarios.py
"""

from __future__ import annotations

import pathlib
import sys
import uuid

import psycopg2
import psycopg2.extras

psycopg2.extras.register_uuid()

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402

SCENARIOS = [
    (
        uuid.UUID("acacacac-acac-4cac-8cac-acacacacacac"),
        "demo_upi_phishing_defense",
        "public_educational",
        "UPI KYC Lure & Webhook Containment Lab",
        "Inspect spoofed KYC payment collect webhooks, isolate compromised relay hosts, and protect gateway endpoints.",
        "Contain all malicious UPI lure nodes in the synthetic banking topology while preserving legitimate settlement traffic. Flag format: VSK{...}",
        "medium",
    ),
    (
        uuid.UUID("adadadad-adad-4dad-8dad-adadadadadad"),
        "demo_purple_team_incident_ctf",
        "public_educational",
        "Purple Team Bank Impersonation Incident Drill",
        "Joint Red/Blue defensive drill modeling SIM-swap credential stuffing, domain impersonation, and rapid incident containment.",
        "Block spoofed callback nodes, record a state snapshot, reset if needed, and verify flag VSK{CONTAINED_SMS_LURE} in Control Room.",
        "hard",
    ),
]


def main() -> None:
    conn = psycopg2.connect(settings.database_url)
    conn.autocommit = True
    with conn.cursor() as cur:
        for sid, key, stype, title, desc, obj, diff in SCENARIOS:
            cur.execute(
                """
                insert into lab.scenarios
                    (id, scenario_key, scenario_version, scenario_type, title,
                     description, objective, difficulty, synthetic_data_only,
                     data_classification, is_published)
                values (%s, %s, 1, %s, %s, %s, %s, %s, true, 'public', true)
                on conflict (id) do nothing
                """,
                (sid, key, stype, title, desc, obj, diff),
            )
    conn.close()
    print("Seeded 2 additional lab & simulation scenarios cleanly.")


if __name__ == "__main__":
    main()
