"""Create an SPDX inventory of pinned Python requirements."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import quote


def parse_pins(text):
    pins = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([A-Za-z0-9_.+!-]+)", line)
        if not match:
            raise ValueError("Every requirement must be pinned exactly.")
        name = re.sub(r"[-_.]+", "-", match[1]).lower()
        if name in pins:
            raise ValueError("Duplicate requirement.")
        pins[name] = match[2]
    return sorted(pins.items())


def spdx_document(pins, digest, created):
    packages = []
    for name, version in pins:
        identifier = "SPDXRef-Package-" + name
        packages.append({
            "SPDXID": identifier, "name": name, "versionInfo": version,
            "downloadLocation": "NOASSERTION", "filesAnalyzed": False,
            "licenseConcluded": "NOASSERTION", "licenseDeclared": "NOASSERTION",
            "copyrightText": "NOASSERTION",
            "externalRefs": [{
                "referenceCategory": "PACKAGE-MANAGER", "referenceType": "purl",
                "referenceLocator": f"pkg:pypi/{quote(name)}@{quote(version)}",
            }],
        })
    return {
        "spdxVersion": "SPDX-2.3", "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT", "name": "AIHPRA declared Python dependencies",
        "documentNamespace": f"https://spdx.org/spdxdocs/aihpra-python-{digest}",
        "creationInfo": {"created": created, "creators": ["Tool: AIHPRA build_sbom"]},
        "packages": packages,
        "relationships": [
            {"spdxElementId": "SPDXRef-DOCUMENT", "relationshipType": "DESCRIBES",
             "relatedSpdxElement": package["SPDXID"]} for package in packages
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requirements", type=Path, default=Path("requirements.txt"))
    parser.add_argument("--output", type=Path, default=Path("release/python-sbom.spdx.json"))
    parser.add_argument("--created", default=None)
    args = parser.parse_args()
    source = args.requirements.read_bytes()
    created = args.created or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    digest = hashlib.sha256(source + created.encode()).hexdigest()
    doc = spdx_document(parse_pins(source.decode()), digest, created)
    args.output.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
