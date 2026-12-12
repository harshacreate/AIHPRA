"""Read-only adapter for static Netlify header declarations in one TOML file."""

import re
import tomllib

BEFORE = """[[headers]]
for = "/*"
[headers.values]
Referrer-Policy = "same-origin"
"""
AFTER = BEFORE + 'X-Content-Type-Options = "nosniff"\n'
CONTROL = "X-Content-Type-Options"
VERSION = "netlify-static/1"
PATH = re.compile(r"/(?:[a-zA-Z0-9._~-]+/)*[a-zA-Z0-9._~-]*\Z")


def literal_route(route):
    return (
        isinstance(route, str)
        and len(route) <= 256
        and PATH.fullmatch(route)
        and all(p not in (".", "..") for p in route.split("/"))
    )


def locate(text, index, present, field=CONTROL):
    """Emit a location only for a canonical, unambiguous spelling."""
    if '"""' in text or "'''" in text or "\\" in text:
        return None
    # Table-index line tracking is valid only with canonical table declarations.
    for raw in text.splitlines():
        stripped = raw.strip()
        if stripped.startswith("[") and not re.fullmatch(
            r"(?:\[\[headers\]\]|\[headers\.values\])\s*(?:#.*)?", stripped
        ):
            return None
    block = -1
    in_values = False
    anchor = None
    for line_no, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if re.fullmatch(r"\[\[headers\]\]\s*(?:#.*)?", line):
            block += 1
            in_values = False
        elif line.startswith("["):
            in_values = (
                bool(re.fullmatch(r"\[headers\.values\]\s*(?:#.*)?", line))
                and block == index
            )
            if in_values:
                anchor = line_no
        elif (
            in_values
            and present
            and re.match(
                r"""(?i)(?:"{key}"|'{key}'|{key})\s*=""".format(key=re.escape(field)),
                line,
            )
        ):
            return {"file": "netlify.toml", "line": line_no, "kind": "declaration"}
    if not present and anchor:
        return {
            "file": "netlify.toml",
            "line": anchor,
            "kind": "candidate insertion table",
        }


def review(text, route):
    if (
        not isinstance(text, str)
        or len(text.encode()) > 65536
        or not literal_route(route)
    ):
        raise ValueError(
            "Select a UTF-8 netlify.toml up to 64 KiB and a literal static route."
        )
    try:
        config = tomllib.loads(text)
    except (tomllib.TOMLDecodeError, RecursionError, ValueError):
        raise ValueError("Cannot parse the selected TOML.") from None
    result = {
        "adapter": VERSION,
        "control": "nosniff",
        "file": "netlify.toml",
        "route": route,
        "state": "unassessed",
        "locator": None,
        "scope": "Selected file and static route only. Runtime confirmation required.",
    }
    if any(
        k in config for k in ("redirects", "context", "edge_functions", "functions")
    ):
        return result | {
            "reason": "Routing or deployment-context declarations require separate resolution."
        }
    blocks = config.get("headers", [])
    if not isinstance(blocks, list) or len(blocks) > 128:
        raise ValueError("Expected at most 128 header blocks.")
    matches = []
    for i, b in enumerate(blocks):
        if (
            not isinstance(b, dict)
            or set(b) - {"for", "values"}
            or not isinstance(b.get("values", {}), dict)
        ):
            return result | {"reason": "Unrecognized header block."}
        pattern = b.get("for")
        if pattern != "/*" and not literal_route(pattern):
            return result | {
                "reason": "Unsupported route pattern could overlap the selected route."
            }
        if pattern in ("/*", route):
            matches.append((i, b.get("values", {})))
    if len(matches) > 1:
        return result | {
            "reason": "Multiple matching declarations require deployment-specific resolution."
        }
    i, values = matches[0] if matches else (-1, {})
    fields = [v for k, v in values.items() if k.lower() == CONTROL.lower()]
    if len(fields) > 1 or (fields and not isinstance(fields[0], str)):
        return result | {"reason": "Ambiguous header value."}
    ok = bool(fields and fields[0].strip().lower() == "nosniff")
    from .assess import policy, hygiene
    from .collect import Capture

    headers = {
        "content-security-policy",
        "x-frame-options",
        "x-content-type-options",
        "referrer-policy",
    }
    selected = [(k, v) for k, v in values.items() if k.lower() in headers]
    if any(not isinstance(v, str) for k, v in selected) or len(
        {k.lower() for k, v in selected}
    ) != len(selected):
        return result | {"reason": "Multiple or non-string values need manual review."}
    probe = Capture(
        "https://static.fixture.example",
        200,
        [("Content-Type", "text/html")] + selected,
        "",
        True,
        0,
    )
    known = {k.lower() for k, v in selected}
    declarations = []
    for observation in policy(probe) + hygiene(probe):
        control, value = observation.control, observation.value
        names = {
            "csp": ["content-security-policy"],
            "framing": ["content-security-policy", "x-frame-options"],
            "nosniff": ["x-content-type-options"],
            "referrer": ["referrer-policy"],
        }[control]
        origin = [name for name in names if name in known]
        declarations.append(
            {
                "control": control,
                "state": {
                    "present": "declared",
                    "missing": "review",
                    "unknown": "unassessed",
                }[value],
                "locator": locate(
                    text, i, bool(origin), origin[0] if origin else names[0]
                )
                if len(origin) <= 1
                else None,
            }
        )
    return result | {
        "state": "declared" if ok else "review",
        "declarations": declarations,
        "locator": locate(text, i, bool(fields)),
        "reason": "The selected declaration specifies nosniff."
        if ok
        else "No effective nosniff token in the selected declaration.",
        "impact": "Validate script and stylesheet MIME types before rollout; mismatches can block loading.",
    }
