#!/usr/bin/env python3
"""
Offline PDF Compressor
======================
A self-contained desktop GUI app to compress PDF files locally.
No internet connection is required at any point - everything runs on your machine.

Compression strategy:
  1. If Ghostscript ("gs") is found on the system, use it - it gives the best
     compression ratios (it re-encodes fonts, images, and streams).
  2. Otherwise, fall back to a pure-Python method (pypdf + Pillow) that
     downsamples and re-encodes embedded images, which is the biggest
     contributor to PDF file size in most real-world documents.

Requirements (install once, offline afterwards):
    pip install pypdf Pillow

Run:
    python pdf_compressor.py
"""

import os
import shutil
import subprocess
import threading
import traceback
from dataclasses import dataclass, field
from pathlib import Path

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    from pypdf import PdfReader, PdfWriter
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


# ---------------------------------------------------------------------------
# Compression backends
# ---------------------------------------------------------------------------

# Ghostscript quality presets. Higher compression == lower image DPI/quality.
GS_PRESETS = {
    "Low compression (best quality)": "/prepress",
    "Medium compression (balanced)": "/ebook",
    "High compression (smallest size)": "/screen",
}

# Pure-Python fallback settings: (jpeg_quality, max_longest_edge_px)
PYPDF_PRESETS = {
    "Low compression (best quality)": (85, 2200),
    "Medium compression (balanced)": (65, 1500),
    "High compression (smallest size)": (35, 1000),
}


def find_ghostscript() -> str:
    """Return the path to a Ghostscript executable, or '' if not found."""
    for exe in ("gs", "gswin64c", "gswin32c"):
        path = shutil.which(exe)
        if path:
            return path
    return ""


def compress_with_ghostscript(gs_path: str, input_path: str, output_path: str, level: str) -> None:
    preset = GS_PRESETS[level]
    cmd = [
        gs_path,
        "-sDEVICE=pdfwrite",
        "-dCompatibilityLevel=1.4",
        f"-dPDFSETTINGS={preset}",
        "-dNOPAUSE",
        "-dBATCH",
        "-dQUIET",
        "-dDetectDuplicateImages=true",
        "-dCompressFonts=true",
        f"-sOutputFile={output_path}",
        input_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if result.returncode != 0 or not os.path.exists(output_path):
        raise RuntimeError(f"Ghostscript failed: {result.stderr.strip()[:500]}")


def compress_with_pypdf(input_path: str, output_path: str, level: str) -> None:
    if not (PYPDF_AVAILABLE and PIL_AVAILABLE):
        raise RuntimeError("pypdf and Pillow are required for the fallback method. "
                            "Install with: pip install pypdf Pillow")

    quality, max_edge = PYPDF_PRESETS[level]

    reader = PdfReader(input_path)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)

    # Downsample / recompress every embedded image.
    for page in writer.pages:
        for img in page.images:
            try:
                pil_img = img.image
                if pil_img is None:
                    continue

                w, h = pil_img.size
                longest = max(w, h)
                if longest > max_edge:
                    scale = max_edge / float(longest)
                    new_size = (max(1, int(w * scale)), max(1, int(h * scale)))
                    pil_img = pil_img.resize(new_size, Image.LANCZOS)

                if pil_img.mode in ("RGBA", "P", "LA"):
                    # JPEG has no alpha channel; flatten onto white.
                    background = Image.new("RGB", pil_img.size, (255, 255, 255))
                    rgba = pil_img.convert("RGBA")
                    background.paste(rgba, mask=rgba.split()[-1])
                    pil_img = background
                elif pil_img.mode != "RGB":
                    pil_img = pil_img.convert("RGB")

                img.replace(pil_img, quality=quality)
            except Exception:
                # If a single image can't be processed, skip it rather than
                # failing the whole document.
                continue

    # Drop cross-reference bloat / unused objects where possible.
    try:
        writer.compress_identical_objects()
    except Exception:
        pass

    with open(output_path, "wb") as f:
        writer.write(f)


def human_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


@dataclass
class JobResult:
    filename: str
    ok: bool
    original_size: int = 0
    new_size: int = 0
    message: str = ""


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------

class PDFCompressorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Offline PDF Compressor")
        self.root.geometry("720x560")
        self.root.minsize(640, 480)

        self.files: list[str] = []
        self.output_dir: str = ""
        self.gs_path = find_ghostscript()

        self._build_widgets()
        self._update_engine_label()

    # -- UI construction ----------------------------------------------------
    def _build_widgets(self):
        pad = {"padx": 10, "pady": 6}

        # Top: engine status
        self.engine_label = ttk.Label(self.root, text="", foreground="#555")
        self.engine_label.pack(fill="x", **pad)

        # File list
        list_frame = ttk.LabelFrame(self.root, text="PDF files to compress")
        list_frame.pack(fill="both", expand=True, **pad)

        self.listbox = tk.Listbox(list_frame, selectmode=tk.EXTENDED)
        self.listbox.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)

        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        scrollbar.pack(side="left", fill="y", pady=8)
        self.listbox.config(yscrollcommand=scrollbar.set)

        btn_col = ttk.Frame(list_frame)
        btn_col.pack(side="left", fill="y", padx=8, pady=8)
        ttk.Button(btn_col, text="Add files...", command=self.add_files).pack(fill="x", pady=2)
        ttk.Button(btn_col, text="Remove selected", command=self.remove_selected).pack(fill="x", pady=2)
        ttk.Button(btn_col, text="Clear all", command=self.clear_files).pack(fill="x", pady=2)

        # Options row
        opts_frame = ttk.Frame(self.root)
        opts_frame.pack(fill="x", **pad)

        ttk.Label(opts_frame, text="Compression level:").pack(side="left")
        self.level_var = tk.StringVar(value="Medium compression (balanced)")
        level_combo = ttk.Combobox(
            opts_frame, textvariable=self.level_var, state="readonly",
            values=list(GS_PRESETS.keys()), width=32,
        )
        level_combo.pack(side="left", padx=8)

        ttk.Button(opts_frame, text="Choose output folder...", command=self.choose_output_dir).pack(side="left", padx=8)
        self.output_label = ttk.Label(opts_frame, text="Output: same folder as input (adds _compressed)")
        self.output_label.pack(side="left", padx=4)

        # Compress button + progress
        action_frame = ttk.Frame(self.root)
        action_frame.pack(fill="x", **pad)

        self.compress_btn = ttk.Button(action_frame, text="Compress", command=self.start_compress)
        self.compress_btn.pack(side="left")

        self.progress = ttk.Progressbar(action_frame, mode="determinate")
        self.progress.pack(side="left", fill="x", expand=True, padx=10)

        # Log / results
        log_frame = ttk.LabelFrame(self.root, text="Results")
        log_frame.pack(fill="both", expand=True, **pad)

        self.log_text = tk.Text(log_frame, height=10, wrap="word", state="disabled")
        self.log_text.pack(fill="both", expand=True, padx=8, pady=8)

    def _update_engine_label(self):
        if self.gs_path:
            self.engine_label.config(
                text=f"Engine: Ghostscript found ({self.gs_path}) - best compression available.")
        elif PYPDF_AVAILABLE and PIL_AVAILABLE:
            self.engine_label.config(
                text="Engine: Ghostscript not found - using built-in Python compressor "
                     "(image downsampling/recompression). Install Ghostscript for better ratios.")
        else:
            self.engine_label.config(
                text="Missing dependencies: run 'pip install pypdf Pillow' to enable compression.",
                foreground="#b00020")

    # -- File management ------------------------------------------------------
    def add_files(self):
        paths = filedialog.askopenfilenames(
            title="Select PDF files", filetypes=[("PDF files", "*.pdf")]
        )
        for p in paths:
            if p not in self.files:
                self.files.append(p)
                self.listbox.insert(tk.END, os.path.basename(p))

    def remove_selected(self):
        selected = list(self.listbox.curselection())
        for i in reversed(selected):
            self.listbox.delete(i)
            del self.files[i]

    def clear_files(self):
        self.listbox.delete(0, tk.END)
        self.files.clear()

    def choose_output_dir(self):
        d = filedialog.askdirectory(title="Choose output folder")
        if d:
            self.output_dir = d
            self.output_label.config(text=f"Output: {d}")

    # -- Logging --------------------------------------------------------------
    def log(self, text: str):
        self.log_text.config(state="normal")
        self.log_text.insert(tk.END, text + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state="disabled")

    # -- Compression flow -------------------------------------------------------
    def start_compress(self):
        if not self.files:
            messagebox.showinfo("No files", "Add at least one PDF file first.")
            return
        if not self.gs_path and not (PYPDF_AVAILABLE and PIL_AVAILABLE):
            messagebox.showerror(
                "Missing dependencies",
                "Neither Ghostscript nor (pypdf + Pillow) is available.\n\n"
                "Install the Python fallback with:\n  pip install pypdf Pillow\n\n"
                "Or install Ghostscript for best results.",
            )
            return

        self.compress_btn.config(state="disabled")
        self.progress.config(value=0, maximum=len(self.files))
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", tk.END)
        self.log_text.config(state="disabled")

        # Read all Tk variable / widget state on the MAIN thread. Tkinter
        # objects must not be touched from a background thread - only plain
        # Python values (str, list) are passed into the worker.
        level = self.level_var.get()
        files = list(self.files)
        output_dir = self.output_dir
        gs_path = self.gs_path

        thread = threading.Thread(
            target=self._compress_all, args=(level, files, output_dir, gs_path), daemon=True
        )
        thread.start()

    def _compress_all(self, level: str, files: list[str], output_dir: str, gs_path: str):
        results: list[JobResult] = []

        for path in files:
            filename = os.path.basename(path)
            try:
                original_size = os.path.getsize(path)
                out_dir = output_dir or os.path.dirname(path)
                stem = Path(filename).stem
                output_path = os.path.join(out_dir, f"{stem}_compressed.pdf")

                if gs_path:
                    compress_with_ghostscript(gs_path, path, output_path, level)
                else:
                    compress_with_pypdf(path, output_path, level)

                new_size = os.path.getsize(output_path)

                # Safety net: if "compression" made the file bigger
                # (can happen on already-optimized PDFs), keep the smaller one.
                if new_size >= original_size:
                    shutil.copyfile(path, output_path)
                    new_size = os.path.getsize(output_path)
                    msg = "already optimized - copied original"
                else:
                    msg = "done"

                results.append(JobResult(filename, True, original_size, new_size, msg))
            except Exception as e:
                results.append(JobResult(filename, False, message=str(e)))
                traceback.print_exc()

            self.root.after(0, self._on_job_done, results[-1])

        self.root.after(0, self._on_all_done, results)

    def _on_job_done(self, result: JobResult):
        self.progress.step(1)
        if result.ok:
            reduction = 0.0
            if result.original_size:
                reduction = 100.0 * (1 - result.new_size / result.original_size)
            self.log(
                f"{result.filename}: {human_size(result.original_size)} -> "
                f"{human_size(result.new_size)}  ({reduction:.1f}% smaller)  [{result.message}]"
            )
        else:
            self.log(f"{result.filename}: FAILED - {result.message}")

    def _on_all_done(self, results: list[JobResult]):
        self.compress_btn.config(state="normal")
        ok_count = sum(1 for r in results if r.ok)
        self.log(f"\nFinished: {ok_count}/{len(results)} file(s) compressed successfully.")


def main():
    root = tk.Tk()
    try:
        style = ttk.Style()
        if "clam" in style.theme_names():
            style.theme_use("clam")
    except Exception:
        pass
    app = PDFCompressorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
