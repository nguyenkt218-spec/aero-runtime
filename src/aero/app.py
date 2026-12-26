"""AERO: read-only desktop monitor for CPU, memory, and disk usage."""
from __future__ import annotations

import csv
import platform
import subprocess
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk

import psutil

APP_DIR = Path(__file__).resolve().parents[2]
LOG_DIR = APP_DIR / "logs"
HISTORY_SIZE = 90


class AeroMonitor(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("AERO | Theo dõi tài nguyên")
        self.geometry("920x720")
        self.minsize(760, 620)
        self.configure(bg="#10151d")

        self.history_cpu: list[float] = []
        self.history_mem: list[float] = []
        self.logging = False
        self.csv_file = None
        self.csv_writer = None
        self.log_path: Path | None = None
        self.disk_path = Path.home().anchor or "/"
        self._process_cache: list[str] = []
        self._last_process_scan = 0.0

        self._setup_style()
        self._build_ui()
        psutil.cpu_percent(interval=None)  # prime the non-blocking CPU sampler
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(300, self._refresh)

    def _setup_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#10151d")
        style.configure("Card.TFrame", background="#19222e")
        style.configure("TLabel", background="#10151d", foreground="#edf3fa", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 21, "bold"), foreground="#71d5c1")
        style.configure("Value.TLabel", background="#19222e", font=("Segoe UI", 22, "bold"), foreground="#ffffff")
        style.configure("Caption.TLabel", background="#19222e", foreground="#a9b8c8", font=("Segoe UI", 10))
        style.configure("Status.TLabel", background="#19222e", foreground="#71d5c1", font=("Segoe UI", 10, "bold"))
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=(12, 8))

    def _build_ui(self) -> None:
        outer = ttk.Frame(self, padding=22)
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 18))
        ttk.Label(header, text="AERO", style="Title.TLabel").pack(side="left")
        self.hardware_label = ttk.Label(
            header,
            text=f"{platform.system()} {platform.release()}  •  {platform.processor() or 'CPU'}",
            foreground="#a9b8c8",
        )
        self.hardware_label.pack(side="right", pady=8)

        cards = ttk.Frame(outer)
        cards.pack(fill="x")
        self.values: dict[str, ttk.Label] = {}
        self.statuses: dict[str, ttk.Label] = {}
        for key, title in (("cpu", "CPU"), ("memory", "BỘ NHỚ"), ("disk", "Ổ ĐĨA")):
            card = ttk.Frame(cards, style="Card.TFrame", padding=16)
            card.pack(side="left", fill="both", expand=True, padx=(0, 10) if key != "disk" else (0, 0))
            ttk.Label(card, text=title, style="Caption.TLabel").pack(anchor="w")
            value = ttk.Label(card, text="Đang đọc...", style="Value.TLabel")
            value.pack(anchor="w", pady=(9, 5))
            status = ttk.Label(card, text="", style="Status.TLabel")
            status.pack(anchor="w")
            self.values[key] = value
            self.statuses[key] = status

        graph_card = ttk.Frame(outer, style="Card.TFrame", padding=15)
        graph_card.pack(fill="both", expand=True, pady=(16, 12))
        graph_header = ttk.Frame(graph_card, style="Card.TFrame")
        graph_header.pack(fill="x")
        ttk.Label(graph_header, text="TẢI GẦN ĐÂY", style="Caption.TLabel").pack(side="left")
        ttk.Label(graph_header, text="CPU  •  RAM", style="Caption.TLabel").pack(side="right")
        self.canvas = tk.Canvas(graph_card, height=190, bg="#19222e", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, pady=(10, 0))
        self.canvas.bind("<Configure>", lambda _event: self._draw_graph())

        optimize_card = ttk.Frame(outer, style="Card.TFrame", padding=14)
        optimize_card.pack(fill="x", pady=(0, 12))
        ttk.Label(optimize_card, text="TỐI ƯU TÀI NGUYÊN", style="Caption.TLabel").pack(anchor="w")
        self.recommendation_label = ttk.Label(
            optimize_card,
            text="Đang phân tích mức sử dụng và các tiến trình tiêu thụ RAM...",
            style="Caption.TLabel",
            wraplength=830,
            justify="left",
        )
        self.recommendation_label.pack(anchor="w", pady=(7, 3))
        self.process_label = ttk.Label(optimize_card, text="", style="Caption.TLabel", wraplength=830, justify="left")
        self.process_label.pack(anchor="w", pady=(0, 8))
        actions = ttk.Frame(optimize_card, style="Card.TFrame")
        actions.pack(fill="x")
        ttk.Button(actions, text="Kiểm tra nén RAM", command=self._check_memory_compression).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Bật nén RAM Windows", command=self._enable_memory_compression).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Mở Task Manager", command=self._open_task_manager).pack(side="left")
        self.compression_label = ttk.Label(
            optimize_card,
            text="Windows tự quản lý mức nén RAM; không có thanh chỉnh phần trăm.",
            style="Status.TLabel",
            wraplength=830,
            justify="left",
        )
        self.compression_label.pack(anchor="w", pady=(8, 0))

        footer = ttk.Frame(outer)
        footer.pack(fill="x")
        self.log_button = ttk.Button(footer, text="Bắt đầu ghi CSV", command=self._toggle_logging)
        self.log_button.pack(side="left")
        self.info_label = ttk.Label(footer, text="Cập nhật mỗi giây • Chỉ đọc số liệu hệ thống", foreground="#a9b8c8")
        self.info_label.pack(side="left", padx=14)

    @staticmethod
    def _gb(value: int) -> str:
        return f"{value / (1024 ** 3):.1f} GB"

    def _refresh(self) -> None:
        try:
            cpu = psutil.cpu_percent(interval=None)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage(self.disk_path)
            self.values["cpu"].configure(text=f"{cpu:.0f}%")
            self.values["memory"].configure(text=f"{memory.percent:.0f}%")
            self.values["disk"].configure(text=f"{disk.percent:.0f}%")
            self.statuses["cpu"].configure(text=f"{psutil.cpu_count(logical=True) or '?'} luồng logic")
            self.statuses["memory"].configure(text=f"{self._gb(memory.used)} / {self._gb(memory.total)}")
            self.statuses["disk"].configure(text=f"{self.disk_path}  •  {self._gb(disk.free)} còn trống")

            self.history_cpu.append(cpu)
            self.history_mem.append(memory.percent)
            self.history_cpu = self.history_cpu[-HISTORY_SIZE:]
            self.history_mem = self.history_mem[-HISTORY_SIZE:]
            self._draw_graph()
            if time.monotonic() - self._last_process_scan >= 5:
                self._process_cache = self._top_processes()
                self._last_process_scan = time.monotonic()
            self._set_health(cpu, memory.percent, disk.percent, self._process_cache)
            if self.csv_writer:
                self.csv_writer.writerow([
                    datetime.now().astimezone().isoformat(timespec="seconds"),
                    f"{cpu:.1f}", f"{memory.percent:.1f}", memory.used, memory.total,
                    f"{disk.percent:.1f}", disk.used, disk.total,
                ])
                self.csv_file.flush()
        except (OSError, psutil.Error) as exc:
            self.info_label.configure(text=f"Không đọc được số liệu: {exc}", foreground="#ff9d8f")
        self.after(1000, self._refresh)

    def _top_processes(self) -> list[str]:
        processes: list[tuple[int, str, float]] = []
        for process in psutil.process_iter(["name", "memory_info"]):
            try:
                info = process.info
                memory_info = info.get("memory_info")
                if memory_info and memory_info.rss > 0:
                    processes.append((process.pid, info.get("name") or "(không tên)", memory_info.rss / (1024 ** 3)))
            except (psutil.Error, OSError):
                continue
        processes.sort(key=lambda item: item[2], reverse=True)
        return [f"{name} (PID {pid}): {used:.2f} GB" for pid, name, used in processes[:3]]

    def _set_health(self, cpu: float, memory: float, disk: float, processes: list[str]) -> None:
        hot = [name for name, value, limit in (("CPU", cpu, 85), ("RAM", memory, 85), ("Ổ đĩa", disk, 90)) if value >= limit]
        tips: list[str] = []
        if cpu >= 85:
            tips.append("CPU cao: kiểm tra tác vụ đang chạy trước khi đóng ứng dụng.")
        if memory >= 85:
            tips.append("RAM cao: xem các tiến trình dưới đây và tự chọn ứng dụng để đóng.")
        if disk >= 90:
            tips.append("Ổ đĩa gần đầy: dọn tệp không cần thiết sau khi kiểm tra nội dung.")
        if not tips:
            tips.append("Tải hiện tại trong ngưỡng theo dõi; AERO không tự dừng tiến trình hay xóa tệp.")
        self.recommendation_label.configure(text=" ".join(tips))
        self.process_label.configure(text="Dùng RAM nhiều nhất: " + (" • ".join(processes) if processes else "chưa lấy được danh sách tiến trình"))
        if hot:
            self.info_label.configure(text="Tải cao: " + ", ".join(hot), foreground="#ffc078")
        else:
            self.info_label.configure(text="Cập nhật mỗi giây • Chỉ đọc số liệu hệ thống", foreground="#a9b8c8")

    def _check_memory_compression(self) -> None:
        try:
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", "(Get-MMAgent).MemoryCompression"],
                capture_output=True,
                text=True,
                timeout=8,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if result.returncode != 0:
                detail = result.stderr.strip() or "Windows không cho phép đọc trạng thái trong phiên này."
                self.compression_label.configure(text=f"Không đọc được trạng thái nén RAM: {detail}", foreground="#ffc078")
                return
            enabled = result.stdout.strip().lower() in ("true", "1", "yes")
            state = "đang bật" if enabled else "đang tắt"
            self.compression_label.configure(
                text=f"Nén RAM Windows {state}. Windows tự quyết định khi cần nén; AERO không đặt mức nén thủ công.",
                foreground="#71d5c1" if enabled else "#ffc078",
            )
        except (OSError, subprocess.SubprocessError) as exc:
            self.compression_label.configure(text=f"Không kiểm tra được trạng thái nén RAM: {exc}", foreground="#ffc078")

    def _enable_memory_compression(self) -> None:
        if not messagebox.askyesno(
            "AERO",
            "Yêu cầu Windows bật Memory Compression cho toàn hệ thống? Windows sẽ hiện hộp thoại quyền quản trị."
        ):
            return
        try:
            command = "Start-Process powershell.exe -Verb RunAs -ArgumentList '-NoProfile -Command Enable-MMAgent -MemoryCompression'"
            subprocess.Popen(["powershell.exe", "-NoProfile", "-Command", command])
            self.compression_label.configure(
                text="Đã yêu cầu Windows mở PowerShell quản trị. Chấp nhận hộp thoại UAC để bật nén RAM, rồi bấm Kiểm tra nén RAM.",
                foreground="#ffc078",
            )
        except OSError as exc:
            messagebox.showerror("AERO", f"Không mở được PowerShell quản trị:\n{exc}")

    @staticmethod
    def _open_task_manager() -> None:
        try:
            subprocess.Popen(["taskmgr.exe"])
        except OSError as exc:
            messagebox.showerror("AERO", f"Không mở được Task Manager:\n{exc}")

    def _draw_graph(self) -> None:
        if not hasattr(self, "canvas"):
            return
        canvas = self.canvas
        canvas.delete("all")
        width, height = max(canvas.winfo_width(), 100), max(canvas.winfo_height(), 100)
        left, right, top, bottom = 32, width - 12, 12, height - 22
        for percent in (0, 25, 50, 75, 100):
            y = bottom - (bottom - top) * percent / 100
            canvas.create_line(left, y, right, y, fill="#2a3644")
            canvas.create_text(5, y, text=str(percent), anchor="w", fill="#8191a2", font=("Segoe UI", 8))

        def line(points: list[float], color: str) -> None:
            if len(points) < 2:
                return
            span = right - left
            coords: list[float] = []
            for i, value in enumerate(points):
                x = left + span * i / max(len(points) - 1, 1)
                y = bottom - (bottom - top) * value / 100
                coords.extend((x, y))
            canvas.create_line(*coords, fill=color, width=2, smooth=True)

        line(self.history_cpu, "#71d5c1")
        line(self.history_mem, "#82aaff")

    def _toggle_logging(self) -> None:
        if self.logging:
            self._stop_logging()
            return
        try:
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            self.log_path = LOG_DIR / f"aero_{datetime.now():%Y%m%d_%H%M%S}.csv"
            self.csv_file = self.log_path.open("w", newline="", encoding="utf-8-sig")
            self.csv_writer = csv.writer(self.csv_file)
            self.csv_writer.writerow([
                "timestamp_local", "cpu_percent", "memory_percent", "memory_used_bytes",
                "memory_total_bytes", "disk_percent", "disk_used_bytes", "disk_total_bytes",
            ])
            self.logging = True
            self.log_button.configure(text="Dừng ghi CSV")
            self.info_label.configure(text=f"Đang ghi: {self.log_path}", foreground="#71d5c1")
        except OSError as exc:
            messagebox.showerror("AERO", f"Không tạo được tệp log:\n{exc}")

    def _stop_logging(self) -> None:
        if self.csv_file:
            self.csv_file.close()
        self.csv_file = None
        self.csv_writer = None
        self.logging = False
        self.log_button.configure(text="Bắt đầu ghi CSV")
        self.info_label.configure(text=f"Đã lưu log: {self.log_path}", foreground="#a9b8c8")

    def _on_close(self) -> None:
        if self.logging:
            self._stop_logging()
        self.destroy()


if __name__ == "__main__":
    AeroMonitor().mainloop()


