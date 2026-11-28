#!/usr/bin/env python3
"""Build a fixed-layout EPUB 3 package from the extracted Eaglercraft files."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "vendor"
SRC = ROOT / "src"
BUILD = ROOT / "build"
OUTPUT = BUILD / "eaglercraft-ios.epub"

CONTAINER_XML = '''<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml" />
  </rootfiles>
</container>
'''

NAV_XHTML = '''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en">
<head><title>Navigation</title><meta charset="UTF-8" /></head>
<body>
  <nav epub:type="toc" id="toc">
    <h1>Contents</h1>
    <ol><li><a href="index.xhtml">Eaglercraft Game Client</a></li></ol>
  </nav>
</body>
</html>
'''


def require_file(path: Path, label: str) -> bytes:
    if not path.is_file():
        raise SystemExit(f"ERROR: required {label} is missing: {path.relative_to(ROOT)}")
    data = path.read_bytes()
    if not data:
        raise SystemExit(f"ERROR: required {label} is empty: {path.relative_to(ROOT)}")
    return data


def create_opf(include_mobile: bool) -> str:
    modified = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    mobile_item = (
        '    <item id="mobile" href="js/eaglermobile.user.js" media-type="text/javascript" />\n'
        if include_mobile else ""
    )
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id"
         prefix="rendition: http://www.idpf.org/vocab/rendition/#">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="pub-id">net.eaglercraft.ios.epub</dc:identifier>
    <dc:title>EaglercraftX 1.8 — iOS/iPadOS</dc:title>
    <dc:language>en</dc:language>
    <meta property="dcterms:modified">{modified}</meta>
    <meta property="rendition:layout">pre-paginated</meta>
    <meta property="rendition:orientation">landscape</meta>
    <meta property="rendition:spread">none</meta>
  </metadata>
  <manifest>
    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav" />
    <item id="game" href="index.xhtml" media-type="application/xhtml+xml" properties="scripted" />
    <item id="config" href="js/config.js" media-type="text/javascript" />
    <item id="launch" href="js/launch.js" media-type="text/javascript" />
    <item id="engine" href="js/classes.js" media-type="text/javascript" />
    <item id="assets" href="js/assets.epk" media-type="application/octet-stream" />
{mobile_item}  </manifest>
  <spine>
    <itemref idref="game" />
  </spine>
</package>
'''


def main() -> int:
    engine = require_file(VENDOR / "classes.js", "TeaVM engine (classes.js)")
    assets = require_file(VENDOR / "assets.epk", "Eagler EPK asset pack (assets.epk)")
    if not assets.startswith(b"EAGPKG$$") or b"assets.epk\x00" not in assets[:64]:
        raise SystemExit("ERROR: vendor/assets.epk does not have the expected Eagler EPK v2 header.")

    config = require_file(SRC / "config.js", "launch configuration")
    launch = require_file(SRC / "launch.js", "launcher script")
    index_template = require_file(SRC / "index.xhtml", "XHTML document").decode("utf-8")

    mobile_path = VENDOR / "eaglermobile.user.js"
    mobile = mobile_path.read_bytes() if mobile_path.is_file() else None
    if mobile is not None and not mobile.strip():
        raise SystemExit("ERROR: vendor/eaglermobile.user.js exists but is empty.")

    mobile_tag = (
        '<script type="text/javascript" src="js/eaglermobile.user.js"></script>'
        if mobile is not None else ""
    )
    index_xhtml = index_template.replace("<!-- OPTIONAL_MOBILE_SCRIPT -->", mobile_tag)
    if "OPTIONAL_MOBILE_SCRIPT" in index_xhtml:
        raise SystemExit("ERROR: unresolved mobile-script placeholder in index.xhtml.")

    # Parse generated XML before packaging to catch malformed XHTML/OPF early.
    ET.fromstring(index_xhtml)
    ET.fromstring(NAV_XHTML)
    ET.fromstring(CONTAINER_XML)
    opf = create_opf(mobile is not None)
    ET.fromstring(opf)

    if BUILD.exists():
        shutil.rmtree(BUILD)
    oebps = BUILD / "OEBPS"
    js_dir = oebps / "js"
    (BUILD / "META-INF").mkdir(parents=True)
    js_dir.mkdir(parents=True)

    (BUILD / "mimetype").write_bytes(b"application/epub+zip")
    (BUILD / "META-INF" / "container.xml").write_text(CONTAINER_XML, encoding="utf-8")
    (oebps / "content.opf").write_text(opf, encoding="utf-8")
    (oebps / "nav.xhtml").write_text(NAV_XHTML, encoding="utf-8")
    (oebps / "index.xhtml").write_text(index_xhtml, encoding="utf-8")
    (js_dir / "config.js").write_bytes(config)
    (js_dir / "launch.js").write_bytes(launch)
    (js_dir / "classes.js").write_bytes(engine)
    (js_dir / "assets.epk").write_bytes(assets)
    if mobile is not None:
        (js_dir / "eaglermobile.user.js").write_bytes(mobile)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUTPUT, "w") as epub:
        # EPUB requirement: mimetype must be first and stored without compression.
        info = zipfile.ZipInfo("mimetype")
        info.compress_type = zipfile.ZIP_STORED
        info.external_attr = 0o100644 << 16
        epub.writestr(info, b"application/epub+zip")

        for path in sorted(
            p for p in BUILD.rglob("*")
            if p.is_file() and p.name != "mimetype" and p.resolve() != OUTPUT.resolve()
        ):
            arcname = path.relative_to(BUILD).as_posix()
            # EPK already contains compressed payload blocks; store it rather than
            # spending CPU recompressing it. Deflate text/XHTML/JavaScript resources.
            method = zipfile.ZIP_STORED if path.suffix.lower() == ".epk" else zipfile.ZIP_DEFLATED
            epub.write(path, arcname, compress_type=method, compresslevel=6)

    with zipfile.ZipFile(OUTPUT, "r") as epub:
        names = epub.namelist()
        if not names or names[0] != "mimetype":
            raise SystemExit("ERROR: EPUB mimetype is not the first ZIP entry.")
        if epub.getinfo("mimetype").compress_type != zipfile.ZIP_STORED:
            raise SystemExit("ERROR: EPUB mimetype is compressed.")
        if epub.read("mimetype") != b"application/epub+zip":
            raise SystemExit("ERROR: EPUB mimetype contents are incorrect.")
        bad_member = epub.testzip()
        if bad_member:
            raise SystemExit(f"ERROR: ZIP integrity test failed at {bad_member}")

    print(f"Built {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size:,} bytes)")
    print(f"Included optional EaglerMobile overlay: {'yes' if mobile is not None else 'no'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
