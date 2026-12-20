"""Assign a workspace role to an existing local account with an audit record."""
import argparse
from pathlib import Path
import sqlite3

from aihpra.migrations import ROLES, change_role


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--user-id", type=int, required=True)
    parser.add_argument("--role", choices=ROLES, required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not args.apply:
        print("No database opened. Use --apply only with authorization and a verified backup.")
        return
    uri = args.database.resolve().as_uri() + "?mode=rw"
    with sqlite3.connect(uri, uri=True) as conn:
        conn.execute("PRAGMA foreign_keys=ON")
        changed = change_role(conn, args.user_id, args.role)
    print("Role changed and recorded." if changed else "Role already assigned.")


if __name__ == "__main__":
    main()
