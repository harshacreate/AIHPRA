"""Local, offline assessment artifact commands."""

import argparse
import json
from pathlib import Path
from .assurance import compare, snapshot
from .laboratory import CASES, case
from .contracts import inspect_json
from .workspace import demo


def main():
    parser = argparse.ArgumentParser(prog="python -m aihpra.cli")
    cmds = parser.add_subparsers(dest="command", required=True)
    cmd = cmds.add_parser("check-config")
    cmd.add_argument("file", type=Path)
    cmd.add_argument("--route", default="/")
    cmd.add_argument(
        "--control",
        choices=["nosniff", "referrer", "framing", "csp"],
        default="nosniff",
    )
    cmd = cmds.add_parser("demo")
    cmd.add_argument("stage", choices=["before", "after", "lost", "migration-http", "migration-https", "migration-followup"])
    cmd = cmds.add_parser("challenge")
    cmd.add_argument("mutation", choices=CASES)
    cmd = cmds.add_parser("compare")
    cmd.add_argument("before", type=Path)
    cmd.add_argument("after", type=Path)
    cmd = cmds.add_parser("inspect")
    cmd.add_argument("kind", choices=["openapi", "dependencies"])
    cmd.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "check-config":
            from .config_review import review

            if args.file.name != "netlify.toml" or args.file.stat().st_size > 65536:
                raise ValueError("Select netlify.toml up to 64 KiB.")
            result = review(args.file.read_text(encoding="utf-8"), args.route)
            print(json.dumps(result, indent=2))
            state = next(
                (
                    d["state"]
                    for d in result.get("declarations", [])
                    if d["control"] == args.control
                ),
                "unassessed",
            )
            return {"declared": 0, "review": 1, "unassessed": 3}[state]
        if args.command == "demo":
            result = demo(args.stage, b"public Atlas fixture only")
        elif args.command == "challenge":
            result = case(args.mutation)
        elif args.command == "inspect":
            if args.file.stat().st_size > 65536:
                raise ValueError("File exceeds 64 KiB.")
            result = inspect_json(args.file.read_text(), args.kind)
        else:

            def load(path):
                if path.stat().st_size > 1024 * 1024:
                    raise ValueError("Report exceeds 1 MiB.")
                return snapshot(json.loads(path.read_text()))

            result = compare(load(args.before), load(args.after))
        print(json.dumps(result, indent=2))
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.exit(2, f"Input unavailable or incompatible: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
