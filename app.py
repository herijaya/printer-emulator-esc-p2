#!/usr/bin/env python3
"""Desktop controller and print preview for the local ESC/P2 emulator."""

from __future__ import annotations

import fcntl
import os
from pathlib import Path
import socket
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox, ttk

from PIL import Image


SERVICE = "escp-image-printer.service"
HOST = "127.0.0.1"
PORT = 9101
OUTPUT_DIR = Path.home() / "ESC-P-Prints"
LOCK_PATH = Path.home() / ".cache" / "esc-p2-emulator-gui.lock"
REFRESH_MS = 1500


def run_command(*command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
    )


def service_action(action: str) -> tuple[bool, str]:
    result = run_command("systemctl", "--user", action, SERVICE)
    detail = (result.stderr or result.stdout).strip()
    return result.returncode == 0, detail


def service_is_active() -> bool:
    return run_command("systemctl", "--user", "is-active", "--quiet", SERVICE).returncode == 0


def port_is_open() -> bool:
    try:
        with socket.create_connection((HOST, PORT), timeout=0.15):
            return True
    except OSError:
        return False


def list_prints() -> list[Path]:
    if not OUTPUT_DIR.exists():
        return []
    return sorted(
        (path for path in OUTPUT_DIR.glob("*.png") if path.is_file()),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )


class EmulatorApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("ESC/P2 Printer Emulator")
        self.geometry("1050x700")
        self.minsize(800, 520)
        self.protocol("WM_DELETE_WINDOW", self.close_app)

        self.files: list[Path] = []
        self.selected_path: Path | None = None
        self.preview_source: Image.Image | None = None
        self.preview_photo: tk.PhotoImage | None = None
        self.last_signature: tuple[tuple[str, int, int], ...] = ()
        self.closing = False

        self.status_text = tk.StringVar(value="Memulai emulator…")
        self.detail_text = tk.StringVar(value=f"Output: {OUTPUT_DIR}")
        self._build_ui()
        self.after(100, self.start_on_launch)
        self.after(REFRESH_MS, self.periodic_refresh)

    def _build_ui(self) -> None:
        toolbar = ttk.Frame(self, padding=10)
        toolbar.pack(fill="x")

        self.status_dot = tk.Canvas(toolbar, width=18, height=18, highlightthickness=0)
        self.status_dot.pack(side="left", padx=(0, 6))
        self.dot = self.status_dot.create_oval(3, 3, 15, 15, fill="#9ca3af", outline="")
        ttk.Label(toolbar, textvariable=self.status_text, font=("TkDefaultFont", 11, "bold")).pack(side="left")

        self.stop_button = ttk.Button(toolbar, text="Stop", command=self.stop_service)
        self.stop_button.pack(side="right", padx=(6, 0))
        self.start_button = ttk.Button(toolbar, text="Start", command=self.start_service)
        self.start_button.pack(side="right")

        ttk.Separator(self).pack(fill="x")

        content = ttk.Panedwindow(self, orient="horizontal")
        content.pack(fill="both", expand=True, padx=10, pady=10)

        history_frame = ttk.Frame(content, width=330)
        preview_frame = ttk.Frame(content)
        content.add(history_frame, weight=1)
        content.add(preview_frame, weight=3)

        ttk.Label(history_frame, text="Riwayat cetak", font=("TkDefaultFont", 11, "bold")).pack(anchor="w", pady=(0, 6))
        list_container = ttk.Frame(history_frame)
        list_container.pack(fill="both", expand=True)
        self.history = tk.Listbox(list_container, activestyle="dotbox", exportselection=False)
        scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=self.history.yview)
        self.history.configure(yscrollcommand=scrollbar.set)
        self.history.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.history.bind("<<ListboxSelect>>", self.on_select)

        history_actions = ttk.Frame(history_frame)
        history_actions.pack(fill="x", pady=(8, 0))
        ttk.Button(history_actions, text="Buka", command=self.open_selected).pack(side="left")
        ttk.Button(history_actions, text="Hapus", command=self.delete_selected).pack(side="left", padx=6)
        ttk.Button(history_actions, text="Buka folder", command=self.open_folder).pack(side="right")

        ttk.Label(preview_frame, text="Preview", font=("TkDefaultFont", 11, "bold")).pack(anchor="w", pady=(0, 6))
        self.preview = tk.Canvas(preview_frame, background="#404040", highlightthickness=0)
        self.preview.pack(fill="both", expand=True)
        self.preview.bind("<Configure>", lambda _event: self.render_preview())
        self.preview.create_text(
            400,
            250,
            text="Belum ada hasil cetak",
            fill="white",
            font=("TkDefaultFont", 13),
            tags="placeholder",
        )

        footer = ttk.Label(self, textvariable=self.detail_text, padding=(10, 4))
        footer.pack(fill="x")

    def start_on_launch(self) -> None:
        self.start_service(show_error=True)
        self.refresh_files(force=True, select_latest=True)

    def start_service(self, show_error: bool = True) -> None:
        ok, detail = service_action("start")
        self.refresh_status()
        if not ok and show_error:
            messagebox.showerror("Gagal menjalankan emulator", detail or f"Tidak dapat menjalankan {SERVICE}.")

    def stop_service(self, show_error: bool = True) -> None:
        ok, detail = service_action("stop")
        self.refresh_status()
        if not ok and show_error:
            messagebox.showerror("Gagal menghentikan emulator", detail or f"Tidak dapat menghentikan {SERVICE}.")

    def refresh_status(self) -> None:
        active = service_is_active()
        listening = port_is_open() if active else False
        if active and listening:
            self.status_text.set(f"Aktif — {HOST}:{PORT}")
            self.status_dot.itemconfigure(self.dot, fill="#22c55e")
            self.start_button.state(["disabled"])
            self.stop_button.state(["!disabled"])
        elif active:
            self.status_text.set("Service aktif, port belum siap")
            self.status_dot.itemconfigure(self.dot, fill="#f59e0b")
            self.start_button.state(["disabled"])
            self.stop_button.state(["!disabled"])
        else:
            self.status_text.set("Tidak aktif")
            self.status_dot.itemconfigure(self.dot, fill="#9ca3af")
            self.start_button.state(["!disabled"])
            self.stop_button.state(["disabled"])

    def periodic_refresh(self) -> None:
        if self.closing:
            return
        self.refresh_status()
        self.refresh_files()
        self.after(REFRESH_MS, self.periodic_refresh)

    def refresh_files(self, force: bool = False, select_latest: bool = False) -> None:
        files = list_prints()
        signature = tuple((str(path), path.stat().st_mtime_ns, path.stat().st_size) for path in files)
        if not force and signature == self.last_signature:
            return

        previous = self.selected_path
        is_new_print = bool(self.last_signature and signature and signature[0] != self.last_signature[0])
        self.last_signature = signature
        self.files = files
        self.history.delete(0, "end")
        for path in files:
            modified = path.stat().st_mtime
            stamp = __import__("datetime").datetime.fromtimestamp(modified).strftime("%d-%m-%Y %H:%M:%S")
            self.history.insert("end", f"{stamp}  {path.name}")

        target: Path | None = None
        if files and (select_latest or is_new_print):
            target = files[0]
        elif previous in files:
            target = previous
        elif files:
            target = files[0]

        if target is not None:
            index = files.index(target)
            self.history.selection_set(index)
            self.history.see(index)
            self.load_preview(target)
        else:
            self.selected_path = None
            self.preview_source = None
            self.render_preview()

    def on_select(self, _event: tk.Event[tk.Misc]) -> None:
        selection = self.history.curselection()
        if selection:
            self.load_preview(self.files[selection[0]])

    def load_preview(self, path: Path) -> None:
        try:
            with Image.open(path) as image:
                self.preview_source = image.convert("RGB")
            self.selected_path = path
            width, height = self.preview_source.size
            self.detail_text.set(f"{path.name} — {width} × {height} px — {path.stat().st_size / 1024:.1f} KiB")
            self.render_preview()
        except (OSError, FileNotFoundError) as error:
            self.detail_text.set(f"Gagal membuka {path.name}: {error}")

    def render_preview(self) -> None:
        self.preview.delete("all")
        if self.preview_source is None:
            self.preview.create_text(
                max(self.preview.winfo_width() // 2, 1),
                max(self.preview.winfo_height() // 2, 1),
                text="Belum ada hasil cetak",
                fill="white",
                font=("TkDefaultFont", 13),
            )
            return

        available_width = max(self.preview.winfo_width() - 30, 1)
        available_height = max(self.preview.winfo_height() - 30, 1)
        image = self.preview_source.copy()
        image.thumbnail((available_width, available_height), Image.Resampling.LANCZOS)
        ppm_data = f"P6\n{image.width} {image.height}\n255\n".encode("ascii") + image.tobytes()
        self.preview_photo = tk.PhotoImage(data=ppm_data, format="PPM")
        self.preview.create_image(
            self.preview.winfo_width() // 2,
            self.preview.winfo_height() // 2,
            image=self.preview_photo,
            anchor="center",
        )

    def open_selected(self) -> None:
        if self.selected_path and self.selected_path.exists():
            subprocess.Popen(["xdg-open", str(self.selected_path)], start_new_session=True)

    def open_folder(self) -> None:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        subprocess.Popen(["xdg-open", str(OUTPUT_DIR)], start_new_session=True)

    def delete_selected(self) -> None:
        path = self.selected_path
        if path is None or not path.exists():
            return
        if not messagebox.askyesno("Hapus hasil cetak", f"Pindahkan {path.name} ke Trash?"):
            return
        result = run_command("gio", "trash", str(path))
        if result.returncode != 0:
            messagebox.showerror("Gagal menghapus", (result.stderr or result.stdout).strip())
            return
        self.selected_path = None
        self.preview_source = None
        self.refresh_files(force=True, select_latest=True)

    def close_app(self) -> None:
        if self.closing:
            return
        self.closing = True
        ok, detail = service_action("stop")
        if not ok:
            self.closing = False
            if not messagebox.askyesno(
                "Service belum berhenti",
                f"{detail or 'Emulator tidak dapat dihentikan.'}\n\nTetap tutup aplikasi?",
            ):
                return
        self.destroy()


def acquire_lock() -> object:
    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    lock_file = LOCK_PATH.open("w")
    try:
        fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        root = tk.Tk()
        root.withdraw()
        messagebox.showinfo("ESC/P2 Printer Emulator", "Aplikasi sudah berjalan.")
        root.destroy()
        raise SystemExit(0)
    lock_file.write(str(os.getpid()))
    lock_file.flush()
    return lock_file


def main() -> int:
    lock_file = acquire_lock()
    try:
        app = EmulatorApp()
        app.mainloop()
    finally:
        lock_file.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
