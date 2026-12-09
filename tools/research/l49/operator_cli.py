"""Run or score the private, local H4 operator flow with pinned inputs."""
from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone
from getpass import getpass
from pathlib import Path
from threading import Event

from .operator_flow import AssignedCase, serve
from .operator_scoring import assigned_store, score_saved
from .operator_standalone import import_return, standalone_page


VI_FOOD_LABELS = {
    8: "Tỏi", 633: "Trứng", 643: "Mật ong", 667: "Bơ",
    54: "Chanh vàng", 714: "Sữa bơ (buttermilk)", 53: "Chanh xanh",
    825: "Bột (flour)", 941: "Dầu ô liu", 969: "Sữa hạnh nhân",
    970: "Nước cốt dừa", 973: "Dầu dừa",
}


def load_cases(path: Path, expected_sha256: str) -> list[AssignedCase]:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("inventory_pin_mismatch")
    rows = json.loads(raw)["cases"]
    if len(rows) != 12 or len({r["food_id"] for r in rows}) != 12:
        raise ValueError("expected_12_distinct_foods")
    if any(r["relation"] != "PRESENT" or r["export_filter_state"] != "EXPORT_ELIGIBLE" for r in rows):
        raise ValueError("non_exportable_record")
    return [
        AssignedCase(
            f"c{i:02d}", "", VI_FOOD_LABELS.get(int(row["food_id"]), row["food_name"]),
            row["compound_name"], "FooDB 1.0", "FooDB ghi nhận chất này trong nguyên liệu trên.",
        )
        for i, row in enumerate(rows, 1)
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("serve", "score", "issue", "import", "withdraw"))
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--inventory-sha256", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--schedule-sha256", required=True)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--participant")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--return-file", type=Path)
    parser.add_argument("--enrollment-config", type=Path)
    args = parser.parse_args()
    try:
        cases = load_cases(args.inventory, args.inventory_sha256)
        if args.action == "issue":
            if not args.participant or not args.out or not args.out.parent.is_dir():
                raise ValueError("issue_requires_participant_and_output_in_existing_private_directory")
            store = assigned_store(cases, args.seed, args.schedule_sha256)
            page = standalone_page(store, args.participant)
            with args.out.open("x", encoding="utf-8") as stream:
                stream.write(page)
            return
        if not args.ledger:
            raise ValueError("ledger_path_required")
        if args.ledger.resolve() == args.inventory.resolve():
            raise ValueError("ledger_must_not_overwrite_the_inventory")
        if not args.ledger.parent.is_dir():
            raise ValueError("ledger_requires_an_existing_private_directory")
        store = assigned_store(cases, args.seed, args.schedule_sha256, str(args.ledger))
        if args.action == "score":
            result = score_saved(cases, args.seed, args.schedule_sha256, str(args.ledger))
            print(json.dumps(asdict(result), sort_keys=True))
            return
        if args.action == "withdraw":
            if not args.enrollment_config:
                raise ValueError("withdraw_requires_enrollment_config")
            config = json.loads(args.enrollment_config.read_text(encoding="utf-8"))
            if (config["inventory_sha256"] != args.inventory_sha256
                    or config["schedule_sha256"] != args.schedule_sha256):
                raise ValueError("enrollment_pin_mismatch")
            deadline = datetime.fromisoformat(config["withdrawal_deadline"])
            if deadline.tzinfo is None or datetime.now(timezone.utc) > deadline:
                raise ValueError("withdrawal_deadline_passed_or_invalid")
            participant = store.withdraw(getpass("Withdrawal code: ").strip())
            print(json.dumps({"withdrawn": True, "participant_slot": participant}))
            return
        if args.action == "import":
            if not args.return_file or args.return_file.resolve() == args.ledger.resolve():
                raise ValueError("separate_return_file_required")
            print(json.dumps({"imported": import_return(store, args.return_file, args.ledger)}))
            return
    except (OSError, KeyError, ValueError) as exc:
        parser.exit(2, f"H4 refused: {exc}\n")
    server = serve(store, sequential_only=True)
    print(f"http://127.0.0.1:{server.server_port}/", flush=True)
    try:
        Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
