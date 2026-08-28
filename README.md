# Offline PDF Compressor

A desktop GUI app that compresses PDF files entirely on your own machine.
No internet connection is used at any point while compressing — everything
runs locally.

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
