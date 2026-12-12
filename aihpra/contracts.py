"""Bounded JSON-only import. No file includes, remote references, installs or hooks."""

import json
import re
from .assurance import identifier


def pairs(items):
    result = {}
    for k, v in items:
        if k in result:
            raise ValueError("Duplicate JSON keys are ambiguous.")
        result[k] = v
    return result


def inspect_json(text, kind):
    if not isinstance(text, str) or len(text.encode()) > 65536:
        raise ValueError("Choose a JSON file up to 64 KiB.")
    try:
        parsed = json.loads(
            text,
            object_pairs_hook=pairs,
            parse_constant=lambda _: (_ for _ in ()).throw(
                ValueError("Invalid JSON number.")
            ),
        )
    except (RecursionError, json.JSONDecodeError):
        raise ValueError("Invalid or excessively nested JSON.") from None
    if not isinstance(parsed, dict):
        raise ValueError("An object is required.")
    if kind == "openapi":
        if not re.fullmatch(
            r"3\.[01]\.\d+", str(parsed.get("openapi", ""))
        ) or not isinstance(parsed.get("paths"), dict):
            raise ValueError("Choose an OpenAPI 3.0/3.1 JSON document.")
        total = declared = anonymous = unresolved = 0
        for item in parsed["paths"].values():
            if not isinstance(item, dict):
                raise ValueError("Invalid OpenAPI path item.")
            if "$ref" in item:
                unresolved += 1
            for method, op in item.items():
                if method not in {
                    "get",
                    "put",
                    "post",
                    "delete",
                    "patch",
                    "options",
                    "head",
                    "trace",
                }:
                    continue
                if not isinstance(op, dict):
                    raise ValueError("Invalid operation.")
                security = op.get("security", parsed.get("security", []))
                if not isinstance(security, list) or not all(
                    isinstance(s, dict)
                    and all(
                        isinstance(scopes, list)
                        and all(isinstance(scope, str) for scope in scopes)
                        for scopes in s.values()
                    )
                    for s in security
                ):
                    raise ValueError("Invalid security requirement.")
                total += 1
                if security and all(security):
                    declared += 1
                else:
                    anonymous += 1
        counts = {
            "operations": total,
            "declaredSecurity": declared,
            "noMandatorySecurityDeclared": anonymous,
            "unresolvedPathReferences": unresolved,
        }
        limit = "Describes contract declarations. Runtime enforcement and all referenced documents are unassessed."
    elif kind == "dependencies":
        if not any(k in parsed for k in ("dependencies", "devDependencies")):
            raise ValueError(
                "Choose a package.json containing dependency declarations."
            )
        counts = {"declarations": 0, "exactVersions": 0}
        for key in ("dependencies", "devDependencies"):
            entries = parsed.get(key, {})
            if not isinstance(entries, dict):
                raise ValueError("Invalid dependency map.")
            for v in entries.values():
                if not isinstance(v, str):
                    raise ValueError("Invalid version declaration.")
                counts["declarations"] += 1
                counts["exactVersions"] += bool(
                    re.fullmatch(r"\d+\.\d+\.\d+(?:-[\w.-]+)?", v)
                )
        limit = "Only manifest version declarations were inspected. Installed versions and advisory status are unassessed."
    else:
        raise ValueError("Unsupported adapter.")
    return {
        "id": identifier("INPUT", kind, counts),
        "schema": "input-summary/1",
        "kind": kind,
        "counts": counts,
        "limitation": limit,
        "retention": "none",
    }
