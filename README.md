# Eaglercraft EPUB project

This repository packages the EaglercraftX 1.8 HTML client supplied for this project as a fixed-layout EPUB 3 publication. It is structured as a local-first project that can be pushed to a **private GitHub repository** and built by GitHub Actions.

## What has been extracted

The supplied `eaglercraft1-8.html` contained three inline scripts. The project extracts:

- `vendor/classes.js` — the TeaVM-compiled engine from the large script that assigns `document.currentScript` to `window.eaglercraftXClientScriptElement`.
- `vendor/assets.epk` — the embedded Eagler EPK payload, decoded from the `data:application/octet-stream;base64,...` URI in the third script.

The asset payload is **not a ZIP archive**. Its decoded bytes begin with the Eagler-specific `EAGPKG$$` signature and identify themselves as `assets.epk`. The base64 prefix is `RUFHUEtH...`, not `UEsDB...`.

Extraction hashes and sizes are recorded in `vendor/extraction-metadata.json`.

## Build locally

Requires Python 3.10 or newer. No Node.js packages or JavaScript bundler are needed.

```bash
python scripts/build_epub.py
```

The result is `build/eaglercraft-ios.epub`. The build script verifies that the JavaScript engine exists, checks the EPK signature, generates the EPUB 3 package metadata, creates the archive with an uncompressed first `mimetype` entry, and runs ZIP/XML sanity checks.

## Re-extract from the original HTML

Keep the original HTML outside the repository, then run:

```bash
python scripts/extract_client.py "C:/path/to/eaglercraft1-8.html"
```

By default, extracted files are written to `vendor/` and the metadata file is refreshed. Add `--force` to replace existing extraction outputs.

## Optional EaglerMobile overlay

The project does **not** currently vendor `eaglermobile.user.js`. The repository referenced in the supplied instructions has a GitHub DMCA notice dated 2026-10-14 that alleges the repository infringes copyright. A notice is an allegation, not a court judgment, but its status should be resolved before copying or redistributing that code. This project does not fetch it from a mirror or silently bundle a third-party copy.

The uploaded Eaglercraft client can still be built without that optional overlay. If you have a copy whose use and redistribution are authorized, put it at `vendor/eaglermobile.user.js` and include the applicable license/attribution file. The build will then include it as a classic script before `classes.js`. The optional script is kept separate; it is not imported as an ES module or bundled through esbuild.

The EaglercraftX source documentation describes built-in touch-screen mode on mobile browsers, so the extra overlay is an enhancement rather than a prerequisite for the basic mobile input path.

## GitHub setup

1. Extract this ZIP to a folder named `eaglercraft-epub`.
2. Create a **private** repository on GitHub.
3. In this folder, run:

   ```bash
   git init
   git add .
   git commit -m "Initial Eaglercraft EPUB project"
   git branch -M main
   git remote add origin https://github.com/YOUR-ACCOUNT/eaglercraft-epub.git
   git push -u origin main
   ```

4. Open the repository's **Actions** tab and run **Build Eaglercraft EPUB**. A build also runs on every push to `main`.
5. Download `eaglercraft-apple-books-artifact` from the completed workflow run.

Keep the repository private unless you have confirmed that the rights and license terms applicable to this exact client build and its asset pack permit public distribution. The build workflow publishes an Actions artifact to the repository; repository collaborators may be able to access it.

## Important compatibility note

A structurally valid EPUB is not proof that Apple Books will run every part of the game. EPUBCheck verifies EPUB conformance, not Apple Books' JavaScript, WebGL, IndexedDB, pointer-lock, fullscreen, or input behavior. Test the produced EPUB in Apple Books on the target iPhone/iPad. The localStorage fallback from the original proposal was omitted: localStorage is not a substitute for IndexedDB, which the game uses for world storage, and assigning over `window.localStorage` is not a reliable WebKit compatibility fix.

## Project layout

```text
eaglercraft-epub/
├── .github/
│   └── workflows/
│       └── build-epub.yml
├── scripts/
│   ├── build_epub.py
│   └── extract_client.py
├── src/
│   ├── config.js
│   ├── index.xhtml
│   └── launch.js
└── vendor/
    ├── assets.epk
    ├── classes.js
    ├── extraction-metadata.json
    └── README.md
```

