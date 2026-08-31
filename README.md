# Offline PDF Compressor

[![Build binaries](https://github.com/Ashutosh968/kompreson/actions/workflows/build.yml/badge.svg)](https://github.com/Ashutosh968/kompreson/actions/workflows/build.yml)
[![Latest release](https://img.shields.io/github/v/release/Ashutosh968/kompreson)](https://github.com/Ashutosh968/kompreson/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A desktop GUI app that compresses PDF files entirely on your own machine.
No internet connection is used at any point while compressing — everything
runs locally.

## Download (no Python required)

Grab the prebuilt binary for your OS from the
[Releases page](https://github.com/Ashutosh968/kompreson/releases/latest) -
no installation, no Python needed. Just download and run it.

| OS | File |
|---|---|
| Windows | `PDFCompressor.exe` |
| macOS | `PDFCompressor-macos` |
| Linux | `PDFCompressor-linux` |

> **Note:** the prebuilt binaries use the built-in Python compressor
> (image downsampling). For the best compression ratios, also install
> [Ghostscript](https://ghostscript.com/releases/gsdnld.html) - the app
> detects and uses it automatically if present on your system.
>
> **Windows users:** some antivirus tools flag PyInstaller-built `.exe`
> files as suspicious. This is a known false positive caused by how
> PyInstaller bundles the Python interpreter, not anything in this app's
> code - the source is public above if you'd like to verify yourself.

Prefer to run from source instead? See **Setup** below.

## How it compresses

- **If Ghostscript is installed**, the app uses it automatically. Ghostscript
  gives the best results because it re-encodes images, fonts, and internal
  PDF streams.
- **If Ghostscript is not installed**, the app falls back to a pure-Python
  method (using `pypdf` + `Pillow`) that downsamples and re-encodes the
  images embedded in the PDF — usually the biggest contributor to file size.

Either way, the app never makes a file larger than the original: if a
compression pass doesn't actually shrink the file, it keeps the original
instead.

## Setup (one-time, do this while online)

1. Make sure Python 3.9+ is installed.
2. Install the Python dependencies:
   ```
   pip install -r requirements.txt
   ```
3. (Optional, recommended for best compression) Install Ghostscript:
   - **Windows**: download the installer from ghostscript.com and run it.
   - **macOS**: `brew install ghostscript`
   - **Linux (Debian/Ubuntu)**: `sudo apt-get install ghostscript`

   If you skip this step, the app still works using the Python fallback —
   it just won't compress quite as aggressively.

After this setup, you can disconnect from the internet — the app itself
needs no network access to run.

## Running the app

```
python pdf_compressor.py
```

## Using it

1. Click **Add files...** and select one or more PDFs.
2. Pick a **compression level**:
   - *Low compression (best quality)* — smallest quality loss, least size reduction.
   - *Medium compression (balanced)* — good default for everyday documents.
   - *High compression (smallest size)* — most aggressive, best for scans/photos.
3. (Optional) Click **Choose output folder...** — otherwise compressed files
   are saved next to the originals with `_compressed` appended to the name.
4. Click **Compress**. Progress and before/after file sizes appear in the
   Results panel.

## Notes

- Works on Windows, macOS, and Linux (uses only the standard Tkinter GUI
  toolkit that ships with Python).
- Encrypted/password-protected PDFs aren't supported — remove the password
  first with another tool if needed.
- Compression ratio depends heavily on the source file: PDFs full of
  high-resolution scanned images shrink a lot; PDFs that are mostly text
  usually shrink very little (there's less to compress).

## Contributing

Issues and pull requests are welcome. If you run into a PDF that doesn't
compress well, opening an issue with the PDF's general characteristics
(scanned images vs text-heavy vs mixed) helps prioritize fixes.
