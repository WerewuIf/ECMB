#!/usr/bin/env python3
"""Extract the TeaVM engine and EPK asset payload from a standalone client HTML."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import sys
from pathlib import Path

SCRIPT_RE = re.compile(r"<script\b([^>]*)>(.*?)</script\s*>", re.IGNORECASE | re.DOTALL)
ASSET_RE = re.compile(
    r'window\.eaglercraftXOpts\.assetsURI\s*=\s*"data:application/octet-stream;base64,([A-Za-z0-9+/=\s]+)"\s*;',
    re.DOTALL,
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="Path to the standalone Eaglercraft HTML file")
    parser.add_argument("--out", type=Path, default=Path("vendor"), help="Output directory (default: vendor)")
    parser.add_argument("--force", action="store_true", help="Replace existing extracted files")
    args = parser.parse_args()

    if not args.html.is_file():
        parser.error(f"Input file does not exist: {args.html}")

    html = args.html.read_text(encoding="utf-8", errors="strict")
    scripts = [m.group(2) for m in SCRIPT_RE.finditer(html)]

    engine = next(
        (body for body in scripts if "eaglercraftXClientScriptElement" in body and "$rt_globals" in body),
        None,
    )
    if engine is None:
        raise SystemExit("ERROR: TeaVM engine script not found (expected eaglercraftXClientScriptElement and $rt_globals).")

    loader = next((body for body in scripts if "window.eaglercraftXOpts.assetsURI" in body), None)
    if loader is None:
        raise SystemExit("ERROR: assetsURI loader script not found.")

    match = ASSET_RE.search(loader)
    if not match:
        raise SystemExit("ERROR: embedded base64 assets.epk data URI not found.")

    encoded = re.sub(r"\s+", "", match.group(1))
    try:
        assets = base64.b64decode(encoded, validate=True)
    except ValueError as exc:
        raise SystemExit(f"ERROR: embedded asset data is not valid base64: {exc}") from exc

    if not assets.startswith(b"EAGPKG$$") or b"assets.epk\x00" not in assets[:64]:
        raise SystemExit("ERROR: decoded asset does not have the expected Eagler EPK header.")

    engine_bytes = engine.encode("utf-8")
    args.out.mkdir(parents=True, exist_ok=True)
    outputs = {
        args.out / "classes.js": engine_bytes,
        args.out / "assets.epk": assets,
    }
    conflicts = [path for path in outputs if path.exists()]
    if conflicts and not args.force:
        raise SystemExit("ERROR: output exists; pass --force to replace: " + ", ".join(map(str, conflicts)))

    for path, payload in outputs.items():
        path.write_bytes(payload)

    metadata = {
        "source_file": args.html.name,
        "engine_bytes": len(engine_bytes),
        "engine_sha256": sha256(engine_bytes),
        "assets_format": "Eagler EPK v2.0",
        "assets_bytes": len(assets),
        "assets_sha256": sha256(assets),
        "assets_header": assets[:64].decode("latin1"),
    }
    (args.out / "extraction-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2))
    print(f"Extracted engine and assets into {args.out.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
