"""Check selected source files for a small set of token patterns without printing values."""
import argparse
from pathlib import Path
import re
import subprocess

PATTERNS = (
    re.compile(r"(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)
SUFFIXES = {".py", ".js", ".mjs", ".ts", ".yml", ".yaml", ".sh", ".md", ".tex", ".json", ".cff"}


def findings(text):
    return [i for i, line in enumerate(text.splitlines(), 1)
            if any(pattern.search(line) for pattern in PATTERNS)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--staged", action="store_true")
    mode.add_argument("--base")
    args = parser.parse_args()
    files = args.files
    if args.staged or args.base:
        command = ["git", "diff", "--name-only", "--diff-filter=ACM", "-z"]
        command += ["--cached"] if args.staged else [args.base, "HEAD"]
        files = subprocess.check_output(command).decode().split("\0")
    failed = False
    for name in files:
        path = Path(name)
        if not name or path.is_absolute() or ".." in path.parts or path.is_symlink():
            continue
        if path.suffix.lower() not in SUFFIXES or any(
            part.startswith(".env") or part.lower() in {"secrets", "credentials"} for part in path.parts
        ):
            continue
        if args.staged:
            content = subprocess.check_output(["git", "show", ":" + name])
        elif path.is_file() and path.stat().st_size <= 1_000_000:
            content = path.read_bytes()
        else:
            continue
        if len(content) > 1_000_000:
            continue
        try:
            matches = findings(content.decode("utf-8"))
        except UnicodeDecodeError:
            continue
        for line in matches:
            print(f"{name}:{line}: possible secret pattern, value withheld")
            failed = True
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
