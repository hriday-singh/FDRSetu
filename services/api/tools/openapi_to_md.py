"""Render openapi.json as a Markdown API reference.

Usage (from services/api):
    uv run python tools/openapi_to_md.py openapi.json ../../docs/frontend/API_REFERENCE.md
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

Schema = dict[str, Any]


def ref_name(ref: str) -> str:
    return ref.rsplit("/", 1)[-1]


def type_of(s: Schema) -> str:
    """Compact, readable type for a schema node: links $refs, unwraps nullables and arrays."""
    if "$ref" in s:
        name = ref_name(s["$ref"])
        return f"[{name}](#{name.lower()})"
    for key in ("anyOf", "oneOf", "allOf"):
        if key in s:
            parts = [type_of(x) for x in s[key]]
            non_null = [p for p in parts if p != "null"]
            out = " | ".join(dict.fromkeys(non_null))
            return f"{out} | null" if len(non_null) < len(parts) else out
    t = s.get("type")
    if t == "array":
        return f"{type_of(s.get('items', {}))}[]"
    if "enum" in s:
        return " | ".join(f"`{v}`" for v in s["enum"])
    if "const" in s:
        return f"`{s['const']}`"
    if (
        t == "object"
        and "additionalProperties" in s
        and isinstance(s["additionalProperties"], dict)
    ):
        return f"map&lt;string, {type_of(s['additionalProperties'])}&gt;"
    fmt = s.get("format")
    return f"{t} ({fmt})" if fmt else (t or "any")


def constraints(s: Schema) -> str:
    keys = [
        "minLength",
        "maxLength",
        "minimum",
        "maximum",
        "exclusiveMinimum",
        "exclusiveMaximum",
        "pattern",
        "default",
    ]
    bits = [f"{k}: `{s[k]}`" for k in keys if k in s]
    return ", ".join(bits)


def cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ").strip()


def body_schema(op: Schema) -> str:
    content = op.get("requestBody", {}).get("content", {})
    for mime, media in content.items():
        return f"{type_of(media.get('schema', {}))} ({mime})"
    return "—"


def ok_response(op: Schema) -> str:
    for code, resp in op.get("responses", {}).items():
        if code.startswith("2"):
            for media in resp.get("content", {}).values():
                return f"{code} {type_of(media.get('schema', {}))}"
            return f"{code} (no body)"
    return "—"


def render(spec: Schema) -> str:
    info = spec["info"]
    schemas: dict[str, Schema] = spec.get("components", {}).get("schemas", {})
    by_tag: dict[str, list[tuple[str, str, Schema]]] = defaultdict(list)
    for path, item in spec["paths"].items():
        for method, op in item.items():
            by_tag[(op.get("tags") or ["untagged"])[0]].append((method.upper(), path, op))

    out: list[str] = [
        f"# {info['title']} reference (v{info['version']})",
        "",
        "Generated from `services/api/openapi.json` by `services/api/tools/openapi_to_md.py`. "
        "Do not edit by hand; regenerate after API changes.",
        "",
        "- Base URL: `http://localhost:8000/api/v1` (local). "
        "Interactive docs: `http://localhost:8000/docs`.",
        "- Auth: `Authorization: Bearer <access_token>` on every endpoint marked 🔒; "
        "the refresh token lives in an httpOnly cookie and is rotated by `POST /auth/refresh`.",
        f"- {sum(len(v) for v in by_tag.values())} operations, {len(schemas)} schemas.",
        "",
        "## Endpoints",
        "",
    ]
    for tag in sorted(by_tag):
        out += [
            f"### {tag}",
            "",
            "| Method | Path | Summary | Query / path params | Body | Success |",
            "|---|---|---|---|---|---|",
        ]
        for method, path, op in sorted(by_tag[tag], key=lambda x: (x[1], x[0])):
            lock = " 🔒" if op.get("security") or spec.get("security") else ""
            params = (
                ", ".join(
                    f"`{p['name']}`{'*' if p.get('required') else ''} "
                    f"({p['in']}: {type_of(p.get('schema', {}))})"
                    for p in op.get("parameters", [])
                )
                or "—"
            )
            out.append(
                f"| {method} | `{path}`{lock} | {cell(op.get('summary', ''))} | {cell(params)} "
                f"| {cell(body_schema(op))} | {cell(ok_response(op))} |"
            )
        out.append("")

    out += [
        "## Error shape",
        "",
        "Every error uses one envelope (`app/errors.py`). Validation failures are `422` with "
        "`code: VALIDATION_ERROR` and `details.fields: [{loc, msg, type}]`; rate limits are "
        "`429 RATE_LIMITED`.",
        "",
        "```json",
        '{"error": {"code": "FORBIDDEN", "message": "Not allowed for this role",',
        '           "details": {}, "request_id": "..."}}',
        "```",
        "",
        "## Schemas",
        "",
    ]
    for name in sorted(schemas):
        s = schemas[name]
        out += [f"### {name}", ""]
        if s.get("description"):
            out += [cell(s["description"]), ""]
        props: Schema = s.get("properties", {})
        required = set(s.get("required", []))
        if props:
            out += [
                "| Field | Type | Required | Constraints | Description |",
                "|---|---|---|---|---|",
            ]
            for field, fs in props.items():
                out.append(
                    f"| `{field}` | {cell(type_of(fs))} | {'yes' if field in required else 'no'} | "
                    f"{cell(constraints(fs))} "
                    f"| {cell(fs.get('description', fs.get('title', '')))} |"
                )
            out.append("")
        elif "enum" in s:
            out += [f"Enum: {type_of(s).replace(' | ', ', ')}", ""]
        out += [
            "<details><summary>OpenAPI JSON</summary>",
            "",
            "```json",
            json.dumps(s, indent=2),
            "```",
            "",
            "</details>",
            "",
        ]
    return "\n".join(out)


if __name__ == "__main__":
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    dst.write_text(render(json.loads(src.read_text(encoding="utf-8"))), encoding="utf-8")
    print(f"wrote {dst}")
