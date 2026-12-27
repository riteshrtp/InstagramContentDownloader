"""A small Tkinter window for the data export. Work runs off the UI thread."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from .cli import from_zip


def run() -> None:
    root = tk.Tk()
    root.title("Insta Archive")
    source, target = tk.StringVar(), tk.StringVar(value=str(Path.home() / "InstagramArchive"))
    status = tk.StringVar(value="Choose your Instagram export ZIP.")
    results: queue.Queue[str] = queue.Queue()

    def row(number, label, variable, pick):
        ttk.Label(root, text=label).grid(row=number, column=0, padx=8, pady=6, sticky="w")
        ttk.Entry(root, textvariable=variable, width=48).grid(row=number, column=1)
        ttk.Button(root, text="Browse", command=lambda: variable.set(pick() or variable.get())).grid(row=number, column=2, padx=8)

    row(0, "Export ZIP", source, lambda: filedialog.askopenfilename(filetypes=[("ZIP", "*.zip")]))
    row(1, "Save to", target, filedialog.askdirectory)

    def work(zip_path: str, out_path: str):
        try:
            r = from_zip(Path(zip_path), Path(out_path), log=lambda _: None)
            results.put(f"Done: {r.saved} saved, {r.skipped} already there, {r.failed} failed.")
        except Exception as exc:  # report anything to the window
            results.put(f"Failed: {exc}")

    def start():
        if not source.get() or not target.get():
            status.set("Choose both a ZIP file and a folder.")
            return
        button.state(["disabled"])
        status.set("Working…")
        threading.Thread(target=work, args=(source.get(), target.get()), daemon=True).start()
        poll()

    def poll():
        try:
            status.set(results.get_nowait())
            button.state(["!disabled"])
        except queue.Empty:
            root.after(100, poll)

    button = ttk.Button(root, text="Build archive", command=start)
    button.grid(row=2, column=1, pady=8)
    ttk.Label(root, textvariable=status).grid(row=3, column=0, columnspan=3, padx=8, pady=8)
    root.mainloop()
