"""Check intended local container controls without starting services."""
import re
from pathlib import Path

import yaml


def main():
    dockerfile = Path("Dockerfile").read_text()
    compose = yaml.safe_load(Path("compose.yaml").read_text())
    studio = compose["services"]["studio"]
    users = re.findall(r"^USER\s+(\S+)", dockerfile, flags=re.MULTILINE | re.IGNORECASE)
    checks = {
        "non-root runtime": bool(users) and users[-1] not in ("root", "0"),
        "read-only filesystem": studio.get("read_only") is True,
        "capabilities dropped": "ALL" in studio.get("cap_drop", []),
        "no privilege escalation": any("no-new-privileges" in item for item in studio.get("security_opt", [])),
        "health check": bool(studio.get("healthcheck")),
        "memory limit": bool(studio.get("mem_limit")),
        "loopback binding": all(str(port).startswith("127.0.0.1:") for port in studio.get("ports", []))
                            and bool(studio.get("ports")),
    }
    for name, ok in checks.items():
        print(("PASS " if ok else "FAIL ") + name)
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
