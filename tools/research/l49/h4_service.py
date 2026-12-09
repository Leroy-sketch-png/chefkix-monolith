"""Loopback-only H4 service; supplied case inventories are source-verified.

Preview is the default. Enrollment requires explicit opt-in and a complete config;
neither this gate nor the service proves study approval or source-use clearance.
"""
from __future__ import annotations

import argparse
import json
import os
import stat
from datetime import datetime
from pathlib import Path
from threading import Event

from .operator_cli import load_cases
from .operator_flow import EnrollmentNotice, serve
from .operator_scoring import assigned_store


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--inventory-sha256", required=True)
    parser.add_argument("--source-archive", type=Path, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--profile-provenance", type=Path, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--schedule-sha256", required=True)
    parser.add_argument("--state-dir", type=Path, required=True)
    parser.add_argument("--bind", default=os.environ.get("H4_BIND", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("H4_PORT", "18888")))
    parser.add_argument("--base-path", default=os.environ.get("H4_BASE_PATH", "/h4"))
    parser.add_argument("--mode", choices=("preview", "enrollment"), default="preview")
    parser.add_argument("--enrollment-config", type=Path)
    args = parser.parse_args()
    if args.bind not in {"127.0.0.1", "::1", "localhost"}:
        parser.error("H4 service must bind loopback")
    if not args.state_dir.is_dir():
        parser.error("state_dir_must_exist_and_be_private")
    if args.mode == "enrollment":
        if os.name != "posix":
            parser.error("enrollment_private_storage_permissions_unverified")
        state_mode = stat.S_IMODE(args.state_dir.stat().st_mode)
        if state_mode & 0o077 or state_mode & 0o700 != 0o700:
            parser.error("enrollment_state_dir_not_private")
    notice = None
    if args.mode == "enrollment":
        if os.environ.get("H4_ENABLE_ENROLLMENT") != "true":
            parser.error("enrollment_disabled_by_default")
        if not args.enrollment_config or not args.enrollment_config.is_file():
            parser.error("enrollment_config_required")
        try:
            config = json.loads(args.enrollment_config.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            parser.error("enrollment_config_invalid")
        required = ("consent_notice", "contact", "retention", "withdrawal", "cutoff", "compensation", "study_pin",
                    "inventory_sha256", "schedule_sha256", "withdrawal_deadline")
        if not isinstance(config, dict) or any(
            not isinstance(config.get(key), str) or not config[key].strip() for key in required
        ):
            parser.error("enrollment_config_incomplete")
        if config["inventory_sha256"].lower() != args.inventory_sha256.lower() or config["schedule_sha256"].lower() != args.schedule_sha256.lower():
            parser.error("enrollment_pin_mismatch")
        try:
            cutoff = datetime.fromisoformat(config["withdrawal_deadline"])
        except ValueError:
            parser.error("withdrawal_deadline_requires_iso_datetime")
        if cutoff.tzinfo is None or datetime.now(cutoff.tzinfo) > cutoff:
            parser.error("withdrawal_deadline_passed_or_invalid")
        notice = EnrollmentNotice(*(config[key] for key in required[:6]))
    cases = load_cases(
        args.inventory, args.inventory_sha256, args.source_archive,
        args.profile, args.profile_provenance,
    )
    ledger = args.state_dir / ("responses.jsonl" if args.mode == "enrollment" else "preview-responses.jsonl")
    if args.mode == "enrollment" and ledger.exists():
        ledger_mode = stat.S_IMODE(ledger.stat().st_mode)
        if ledger_mode & 0o077 or ledger_mode & 0o600 != 0o600:
            parser.error("enrollment_ledger_not_private")
    store = assigned_store(cases, args.seed, args.schedule_sha256, str(ledger))
    server = serve(store, sequential_only=True, host=args.bind, port=args.port, base_path=args.base_path,
                   enrollment=notice)
    print(f"H4_{args.mode.upper()}_READY http://{args.bind}:{server.server_port}{args.base_path}/", flush=True)
    try:
        Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
