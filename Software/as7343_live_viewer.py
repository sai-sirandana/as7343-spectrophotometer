"""AS7343 live viewer and Excel workbook logger.

Run with: python as7343_live_viewer.py

The app talks to as7343_serial_acquisition.ino, records raw counts, stores dark
and water-blank references, and calculates per-channel transmission/absorbance.
"""

from __future__ import annotations

import math
import statistics
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Optional
from uuid import uuid4

import tkinter as tk
from tkinter import messagebox, ttk

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

try:
    import serial
    from serial.tools import list_ports
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill
except ImportError as exc:
    raise SystemExit(
        "A required package is missing. In Command Prompt run:\n"
        "python -m pip install pyserial matplotlib openpyxl"
    ) from exc


# Keep this order synchronized with printMeasurement() in the Arduino sketch.
CHANNELS = [
    ("F1", "405 nm"), ("F2", "425 nm"), ("FZ", "450 nm"),
    ("F3", "475 nm"), ("F4", "515 nm"), ("FY", "555 nm"),
    ("F5", "550 nm"), ("FXL", "600 nm"), ("F6", "640 nm"),
    ("F7", "690 nm"), ("F8", "745 nm"), ("NIR", "855 nm"),
    ("VIS", "broad"),
]
CHANNEL_NAMES = [name for name, _ in CHANNELS]
PLOT_CHANNELS = ["F1", "F2", "FZ", "F3", "F4", "F5", "FY", "FXL", "F6", "F7", "F8", "NIR", "VIS"]
CHANNEL_MAP = dict(CHANNELS)
DEFAULT_SAMPLES = ["apple", "orange", "pineapple", "blackcurrant"]
DEFAULT_WORKBOOK = "AS7343_Juice_Experiment.xlsx"

MEASUREMENT_HEADERS = [
    "pc_timestamp", "group_id", "record_type", "reading_index", "group_size",
    "sample_name", "juice_type", "concentration_pct_vv", "prep_id",
    "storage_time_h", "storage_temp_c", "arduino_ms",
] + [f"raw_{c}" for c in CHANNEL_NAMES] \
  + [f"dark_{c}" for c in CHANNEL_NAMES] \
  + [f"blank_{c}" for c in CHANNEL_NAMES] \
  + [f"delta_counts_vs_blank_{c}" for c in CHANNEL_NAMES] \
  + [f"transmission_{c}" for c in CHANNEL_NAMES] \
  + [f"absorbance_{c}" for c in CHANNEL_NAMES]


class ExperimentWorkbook:
    """Creates or appends to a tidy workbook beside this Python file."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.book = load_workbook(path) if path.exists() else Workbook()
        if "Sheet" in self.book.sheetnames and len(self.book.sheetnames) == 1:
            self.book.remove(self.book["Sheet"])
        self._ensure_sheet("Measurements", MEASUREMENT_HEADERS)
        self._ensure_sheet("Calibrations", ["calibration_id", "pc_timestamp", "calibration_type", "reading_count"] + CHANNEL_NAMES)
        self._ensure_sheet("Sample List", ["sample_name", "juice_type"])
        sample_sheet = self.book["Sample List"]
        if sample_sheet.max_row < 2:
            for name in DEFAULT_SAMPLES:
                sample_sheet.append([name, name])
        for sheet in self.book.worksheets:
            sheet.freeze_panes = "A2"
            sheet.sheet_view.showGridLines = False
            for cell in sheet[1]:
                cell.font = Font(name="Aptos", bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="233B50")
                cell.alignment = Alignment(vertical="center", wrap_text=True)
                sheet.column_dimensions[cell.column_letter].width = min(max(len(str(cell.value or "")) + 2, 13), 25)
            sheet.row_dimensions[1].height = 30
        self.book.calculation.fullCalcOnLoad = True
        self.book.calculation.forceFullCalc = True
        self.book.calculation.calcMode = "auto"
        self.save()

    @staticmethod
    def _col_letter(n: int) -> str:
        chars = ""
        while n:
            n, remainder = divmod(n - 1, 26)
            chars = chr(65 + remainder) + chars
        return chars

    def _ensure_sheet(self, name: str, headers: list[str]) -> None:
        if name not in self.book.sheetnames:
            sheet = self.book.create_sheet(name)
            sheet.append(headers)
        else:
            sheet = self.book[name]
            if sheet.max_row == 1 and sheet.max_column == 1 and sheet["A1"].value is None:
                sheet.append(headers)
            elif sheet.max_row == 0:
                sheet.append(headers)
            else:
                existing = {cell.value for cell in sheet[1] if cell.value}
                for header in headers:
                    if header not in existing:
                        sheet.cell(row=1, column=sheet.max_column + 1, value=header)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            for sheet in self.book.worksheets:
                sheet.auto_filter.ref = f"A1:{self._col_letter(sheet.max_column)}{max(sheet.max_row, 1)}"
            self.book.save(self.path)
        except PermissionError as exc:
            raise PermissionError(
                f"Windows cannot write to this workbook:\n{self.path}\n\n"
                "Close it in Excel, then try again. The workbook must stay closed while readings are being saved."
            ) from exc

    def sample_names(self) -> list[str]:
        return [str(row[0]) for row in self.book["Sample List"].iter_rows(min_row=2, values_only=True) if row[0]]

    def sample_juice_type(self, name: str) -> Optional[str]:
        key = name.strip().casefold()
        for sample_name, juice_type in self.book["Sample List"].iter_rows(min_row=2, values_only=True):
            if sample_name and str(sample_name).casefold() == key:
                return str(juice_type) if juice_type else None
        return None

    def saved_sample_groups(self) -> list[dict]:
        sheet = self.book["Measurements"]
        headers = {cell.value: cell.column - 1 for cell in sheet[1] if cell.value}
        required = {"group_id", "record_type", "pc_timestamp", "sample_name", "juice_type", "concentration_pct_vv", "prep_id"}
        if not required.issubset(headers):
            return []
        groups: dict[str, dict] = {}
        for row in sheet.iter_rows(min_row=2, values_only=True):
            def value(key):
                index = headers.get(key)
                return row[index] if index is not None and index < len(row) else None
            if value("record_type") != "sample":
                continue
            gid = str(value("group_id") or "")
            if not gid:
                continue
            group = groups.setdefault(gid, {
                "group_id": gid, "timestamp": value("pc_timestamp"),
                "name": value("sample_name") or "sample", "juice": value("juice_type") or "",
                "concentration": value("concentration_pct_vv"), "prep": value("prep_id") or "",
                "rows": [],
            })
            group["rows"].append(row)
        result = []
        for group in groups.values():
            vectors = []
            for row in group["rows"]:
                vectors.append([
                    row[headers[f"absorbance_{channel}"]]
                    if f"absorbance_{channel}" in headers and headers[f"absorbance_{channel}"] < len(row)
                    else None for channel in CHANNEL_NAMES
                ])
            means, sds = [], []
            for column in zip(*vectors):
                finite = [float(v) for v in column if isinstance(v, (int, float)) and math.isfinite(v)]
                means.append(statistics.mean(finite) if finite else float("nan"))
                sds.append(statistics.stdev(finite) if len(finite) > 1 else 0.0)
            conc = f"{group['concentration']:g}%" if isinstance(group["concentration"], (int, float)) else ""
            stamp = str(group["timestamp"] or "")[:16].replace("T", " ")
            group["label"] = f"{stamp} | {group['name']} | {group['juice']} {conc} | {group['prep']} (n={len(vectors)})"
            group["legend_label"] = f"{group['name']} · {conc} · {group['prep']} · {stamp[-5:]}"
            group["means"], group["sds"] = means, sds
            result.append(group)
        return list(reversed(result))

    def add_sample(self, name: str, juice_type: str) -> None:
        key = name.strip().casefold()
        sheet = self.book["Sample List"]
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if row[0] and str(row[0]).casefold() == key:
                return
        sheet.append([name.strip(), juice_type.strip()])
        try:
            self.save()
        except Exception:
            sheet.delete_rows(sheet.max_row)
            raise

    def add_calibration(self, kind: str, values: dict[str, float], count: int) -> None:
        sheet = self.book["Calibrations"]
        sheet.append([
            uuid4().hex[:10], datetime.now().astimezone().isoformat(timespec="seconds"), kind, count,
            *[values.get(channel) for channel in CHANNEL_NAMES],
        ])
        try:
            self.save()
        except Exception:
            sheet.delete_rows(sheet.max_row)
            raise

    def load_latest_calibrations(self) -> tuple[Optional[dict[str, float]], Optional[dict[str, float]]]:
        dark = blank = None
        for row in self.book["Calibrations"].iter_rows(min_row=2, values_only=True):
            if not row or len(row) < 4 + len(CHANNEL_NAMES):
                continue
            kind = row[2]
            values = {channel: float(value) for channel, value in zip(CHANNEL_NAMES, row[4:]) if value is not None}
            if len(values) != len(CHANNEL_NAMES):
                continue
            if kind == "dark_reference":
                dark = values
            elif kind == "water_blank":
                blank = values
        return dark, blank

    def append_reading(
        self, reading: dict, *, group_id: str, record_type: str, reading_index: int,
        group_size: int, sample_name: str = "", juice_type: str = "",
        concentration: object = None, prep_id: str = "", storage_hours: object = None,
        storage_temp: object = None, dark: Optional[dict[str, float]] = None,
        blank: Optional[dict[str, float]] = None,
    ) -> dict[str, float]:
        transmissions: dict[str, float] = {}
        absorbances: dict[str, float] = {}
        deltas: dict[str, float] = {}
        for channel in CHANNEL_NAMES:
            if dark is None or blank is None:
                deltas[channel] = float("nan")
                transmissions[channel] = float("nan")
                absorbances[channel] = float("nan")
                continue
            net_sample = float(reading[channel]) - dark[channel]
            net_blank = blank[channel] - dark[channel]
            deltas[channel] = net_sample - net_blank
            if net_blank <= 0 or net_sample <= 0:
                transmissions[channel] = float("nan")
                absorbances[channel] = float("nan")
                continue
            transmission = net_sample / net_blank
            transmissions[channel] = transmission
            absorbances[channel] = -math.log10(transmission)

        # Build by column name so older workbooks can gain the new derived columns safely.
        values = dict(zip(MEASUREMENT_HEADERS[:12], [
            datetime.now().astimezone().isoformat(timespec="milliseconds"), group_id, record_type,
            reading_index, group_size, sample_name, juice_type, concentration, prep_id,
            storage_hours, storage_temp, reading["arduino_ms"],
        ]))
        for channel in CHANNEL_NAMES:
            values[f"raw_{channel}"] = reading.get(channel)
            values[f"dark_{channel}"] = dark.get(channel) if dark else None
            values[f"blank_{channel}"] = blank.get(channel) if blank else None
            values[f"delta_counts_vs_blank_{channel}"] = deltas[channel] if math.isfinite(deltas[channel]) else None
            values[f"transmission_{channel}"] = transmissions[channel] if math.isfinite(transmissions[channel]) else None
            values[f"absorbance_{channel}"] = absorbances[channel] if math.isfinite(absorbances[channel]) else None
        sheet = self.book["Measurements"]
        headers = [cell.value for cell in sheet[1]]
        row = [values.get(header) for header in headers]
        sheet.append(row)
        try:
            self.save()
        except Exception:
            sheet.delete_rows(sheet.max_row)
            raise
        return absorbances


class LiveViewer:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("AS7343 Juice Measurements")
        self.root.geometry("1180x830")
        self.root.minsize(980, 700)
        self.device: Optional[serial.Serial] = None
        self.busy = False
        self.dark_reference: Optional[dict[str, float]] = None
        self.water_blank: Optional[dict[str, float]] = None
        self.store: Optional[ExperimentWorkbook] = None
        self.workbook_name = tk.StringVar(value=DEFAULT_WORKBOOK)
        self.port = tk.StringVar(value="")
        self.sample_name = tk.StringVar(value="")
        self.juice_type = tk.StringVar(value="apple")
        self.concentration = tk.StringVar(value="")
        self.prep_id = tk.StringVar(value="rep1")
        self.storage_hours = tk.StringVar(value="")
        self.storage_temp = tk.StringVar(value="")
        self.plot_mode = tk.StringVar(value="absorbance")
        self.status = tk.StringVar(value="Disconnected")
        self.calibration_status = tk.StringVar(value="Dark reference: missing | Water blank: missing")

        self._build_ui()
        self.refresh_ports()
        self.workbook_path_label.configure(text="Connect to Arduino to enable workbook")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _build_ui(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(3, weight=0)
        conn = ttk.LabelFrame(self.root, text="Arduino connection", padding=8)
        conn.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 4))
        ttk.Label(conn, text="Serial port:").grid(row=0, column=0, padx=(0, 5))
        self.port_box = ttk.Combobox(conn, textvariable=self.port, width=12, state="readonly")
        self.port_box.grid(row=0, column=1, padx=4)
        ttk.Button(conn, text="Refresh ports", command=self.refresh_ports).grid(row=0, column=2, padx=4)
        self.connect_button = ttk.Button(conn, text="Connect", command=self.toggle_connection)
        self.connect_button.grid(row=0, column=3, padx=4)
        ttk.Label(conn, textvariable=self.status, font=("Segoe UI", 10, "bold")).grid(row=0, column=4, padx=12)

        book = ttk.LabelFrame(self.root, text="Excel workbook", padding=8)
        book.grid(row=1, column=0, sticky="ew", padx=10, pady=4)
        ttk.Label(book, text="Workbook name:").grid(row=0, column=0, sticky="w")
        ttk.Entry(book, textvariable=self.workbook_name, width=34).grid(row=0, column=1, padx=4)
        self.workbook_button = ttk.Button(book, text="Open / create workbook", command=self.use_workbook, state="disabled")
        self.workbook_button.grid(row=0, column=2, padx=4)
        self.workbook_path_label = ttk.Label(book, text="", foreground="#444444")
        self.workbook_path_label.grid(row=0, column=3, padx=8, sticky="w")
        ttk.Label(book, text="Close the workbook in Excel while collecting data.", foreground="#765400").grid(
            row=1, column=1, columnspan=3, sticky="w", pady=(4, 0)
        )

        meta = ttk.LabelFrame(self.root, text="Sample details", padding=8)
        meta.grid(row=2, column=0, sticky="ew", padx=10, pady=4)
        ttk.Label(meta, text="Sample name / ID:").grid(row=0, column=0, sticky="w")
        self.sample_box = ttk.Combobox(meta, textvariable=self.sample_name, width=18)
        self.sample_box.grid(row=0, column=1, padx=4)
        self.sample_box.bind("<<ComboboxSelected>>", self.on_sample_selected)
        self.add_sample_button = ttk.Button(meta, text="Add to sample list", command=self.add_sample_name, state="disabled")
        self.add_sample_button.grid(row=0, column=2, padx=4)
        ttk.Label(meta, text="Juice type:").grid(row=0, column=3, padx=(12, 0), sticky="w")
        self.juice_box = ttk.Combobox(meta, textvariable=self.juice_type, width=14, values=DEFAULT_SAMPLES)
        self.juice_box.grid(row=0, column=4, padx=4)
        ttk.Label(meta, text="Concentration % v/v:").grid(row=0, column=5, padx=(12, 0), sticky="w")
        ttk.Entry(meta, textvariable=self.concentration, width=8).grid(row=0, column=6, padx=4)
        ttk.Label(meta, text="Prep ID:").grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Entry(meta, textvariable=self.prep_id, width=12).grid(row=1, column=1, sticky="w", padx=4, pady=(6, 0))
        ttk.Label(meta, text="Storage time (h, optional):").grid(row=1, column=2, padx=(12, 0), sticky="w", pady=(6, 0))
        ttk.Entry(meta, textvariable=self.storage_hours, width=8).grid(row=1, column=3, sticky="w", padx=4, pady=(6, 0))
        ttk.Label(meta, text="Storage temperature (°C, optional):").grid(row=1, column=4, padx=(12, 0), sticky="w", pady=(6, 0))
        ttk.Entry(meta, textvariable=self.storage_temp, width=8).grid(row=1, column=5, sticky="w", padx=4, pady=(6, 0))
        ttk.Label(meta, text="‘Add to sample list’ saves the current name and juice type for reuse in this workbook.",
                  foreground="#555555").grid(row=2, column=0, columnspan=7, sticky="w", padx=2, pady=(5, 0))

        actions = ttk.Frame(self.root, padding=(10, 4))
        actions.grid(row=3, column=0, sticky="new")
        self.dark_once_button = ttk.Button(actions, text="Set dark reference once", command=lambda: self.capture_dark(1))
        self.dark_once_button.grid(row=0, column=0, padx=3, pady=3)
        self.dark_button = ttk.Button(actions, text="Set dark reference × 3", command=lambda: self.capture_dark(3))
        self.dark_button.grid(row=0, column=1, padx=3, pady=3)
        self.blank_once_button = ttk.Button(actions, text="Set water blank once", command=lambda: self.capture_blank(1))
        self.blank_once_button.grid(row=0, column=2, padx=3, pady=3)
        self.blank_button = ttk.Button(actions, text="Set water blank × 3", command=lambda: self.capture_blank(3))
        self.blank_button.grid(row=0, column=3, padx=3, pady=3)
        self.one_button = ttk.Button(actions, text="Read sample once", command=lambda: self.capture_sample(1))
        self.one_button.grid(row=0, column=4, padx=(12, 3), pady=3)
        self.three_button = ttk.Button(actions, text="Read sample × 3", command=lambda: self.capture_sample(3))
        self.three_button.grid(row=0, column=5, padx=3, pady=3)
        ttk.Label(actions, text="Plot:").grid(row=0, column=6, padx=(16, 3))
        self.plot_box = ttk.Combobox(actions, textvariable=self.plot_mode, state="readonly", width=14,
                                     values=["absorbance", "raw counts"])
        self.plot_box.grid(row=0, column=7, padx=3)
        self.plot_box.bind("<<ComboboxSelected>>", lambda _event: self.redraw_last())
        self.compare_button = ttk.Button(actions, text="Overlay saved spectra…", command=self.open_overlay_picker, state="disabled")
        self.compare_button.grid(row=1, column=0, sticky="w", padx=3, pady=3)
        ttk.Label(actions, textvariable=self.calibration_status).grid(row=1, column=1, columnspan=8, sticky="w", padx=6, pady=(4, 0))

        panel = ttk.Panedwindow(self.root, orient=tk.VERTICAL)
        panel.grid(row=4, column=0, sticky="nsew", padx=10, pady=4)
        self.root.rowconfigure(4, weight=1)
        plot_frame = ttk.Frame(panel, padding=3)
        table_frame = ttk.Frame(panel, padding=3)
        panel.add(plot_frame, weight=3)
        panel.add(table_frame, weight=2)
        plot_frame.rowconfigure(0, weight=1)
        plot_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(1, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.figure = Figure(figsize=(10, 4), dpi=100)
        self.axis = self.figure.add_subplot(111)
        self.axis.set_title("Capture a sample to display its readings")
        self.canvas = FigureCanvasTkAgg(self.figure, master=plot_frame)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        ttk.Label(table_frame, text="Latest channel values. Absorbance uses the saved dark reference and water blank.").grid(
            row=0, column=0, sticky="w", pady=(2, 5)
        )
        cols = ("channel", "wavelength", "raw", "transmission", "absorbance", "mean_sd")
        self.table = ttk.Treeview(table_frame, columns=cols, show="headings", height=13)
        for col, title, width in [
            ("channel", "Channel", 100), ("wavelength", "Peak / type", 110),
            ("raw", "Latest raw count", 130), ("transmission", "Transmission", 130),
            ("absorbance", "Absorbance", 120), ("mean_sd", "Raw mean ± SD", 150),
        ]:
            self.table.heading(col, text=title)
            self.table.column(col, width=width, anchor="center")
        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.grid(row=1, column=0, sticky="nsew")
        scroll.grid(row=1, column=1, sticky="ns")

    def workbook_path(self) -> Path:
        name = self.workbook_name.get().strip()
        if not name:
            raise ValueError("Enter a workbook name.")
        if Path(name).name != name or "/" in name or "\\" in name:
            raise ValueError("Enter just a workbook file name, not a folder path.")
        if not name.lower().endswith(".xlsx"):
            name += ".xlsx"
        return Path(__file__).resolve().parent / name

    def use_workbook(self) -> None:
        if self.device is None or not self.device.is_open:
            messagebox.showwarning("Arduino not connected", "Connect to the Arduino before opening or creating the workbook.")
            return
        try:
            path = self.workbook_path()
            self.store = ExperimentWorkbook(path)
            self.dark_reference, self.water_blank = self.store.load_latest_calibrations()
            self.sample_box["values"] = self.store.sample_names()
            self.workbook_path_label.configure(text=f"Workbook ready: {path.name}")
            self.update_calibration_status()
            self.compare_button.configure(state="normal")
        except Exception as exc:
            messagebox.showerror("Workbook error", str(exc))

    def add_sample_name(self) -> None:
        if not self.store:
            messagebox.showwarning("Workbook required", "Open or create a workbook first.")
            return
        name = self.sample_name.get().strip()
        kind = self.juice_type.get().strip()
        if not name or not kind:
            messagebox.showwarning("Sample details needed", "Enter both a sample name and juice type before adding it.")
            return
        try:
            self.store.add_sample(name, kind)
            self.sample_box["values"] = self.store.sample_names()
            self.status.set(f"Added sample name: {name}")
        except Exception as exc:
            messagebox.showerror("Could not add sample", str(exc))

    def on_sample_selected(self, _event=None) -> None:
        if self.store:
            kind = self.store.sample_juice_type(self.sample_name.get())
            if kind:
                self.juice_type.set(kind)

    def refresh_ports(self) -> None:
        ports = [p.device for p in list_ports.comports()]
        self.port_box["values"] = ports
        if ports and self.port.get() not in ports:
            self.port.set(ports[0])
        elif not ports:
            self.port.set("")
            self.status.set("No serial ports found")

    def toggle_connection(self) -> None:
        if self.device is not None and self.device.is_open:
            self.device.close()
            self.device = None
            self.connect_button.configure(text="Connect")
            self.workbook_button.configure(state="disabled")
            self.add_sample_button.configure(state="disabled")
            self.compare_button.configure(state="disabled")
            self.workbook_path_label.configure(text="Connect to Arduino to enable workbook")
            self.status.set("Disconnected")
            return
        if not self.port.get():
            messagebox.showwarning("Choose a port", "Refresh ports, then select the Arduino COM port.")
            return
        self.run_async(self.connect_worker, self.port.get())

    def connect_worker(self, port: str) -> None:
        self.ui(self.status.set, f"Connecting to {port}…")
        dev = serial.Serial(port, 115200, timeout=0.4, write_timeout=2)
        time.sleep(2)
        dev.reset_input_buffer()
        dev.write(b"PING\n")
        dev.flush()
        deadline = time.monotonic() + 6
        ready = False
        while time.monotonic() < deadline:
            line = dev.readline().decode("utf-8", errors="replace").strip()
            if line.startswith("READY,") or line == "PONG":
                ready = True
                break
        if not ready:
            dev.close()
            raise TimeoutError("No Arduino READY/PONG reply. Check COM port, 115200 baud, and uploaded sketch.")
        self.device = dev
        self.ui(self.connect_button.configure, {"text": "Disconnect"})
        self.ui(self.workbook_button.configure, {"state": "normal"})
        self.ui(self.add_sample_button.configure, {"state": "normal"})
        self.ui(self.status.set, f"Connected to {port}")
        self.ui(self.use_workbook)

    def run_async(self, fn, *args) -> None:
        if self.busy:
            return
        self.busy = True
        self.set_buttons(False)

        def worker() -> None:
            try:
                fn(*args)
            except Exception as exc:
                self.ui(messagebox.showerror, "Reader error", str(exc))
                self.ui(self.status.set, "Operation failed")
            finally:
                self.busy = False
                self.ui(self.set_buttons, True)

        threading.Thread(target=worker, daemon=True).start()

    def set_buttons(self, active: bool) -> None:
        state = "normal" if active else "disabled"
        connected = self.device is not None and self.device.is_open
        for button in (self.connect_button,):
            button.configure(state=state)
        for button in (self.dark_once_button, self.dark_button, self.blank_once_button,
                       self.blank_button, self.one_button, self.three_button):
            button.configure(state=state if connected else "disabled")
        for button in (self.workbook_button, self.add_sample_button):
            button.configure(state=state if connected else "disabled")
        self.compare_button.configure(state=state if connected and self.store else "disabled")

    def open_overlay_picker(self) -> None:
        if not self.store:
            messagebox.showwarning("Workbook required", "Connect to the Arduino and open a workbook first.")
            return
        groups = self.store.saved_sample_groups()
        if not groups:
            messagebox.showinfo("No saved samples", "Take and save sample readings first. Saved sample groups will appear here for comparison.")
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Choose spectra to overlay")
        dialog.geometry("700x500")
        dialog.transient(self.root)
        dialog.grab_set()
        ttk.Label(dialog, text="Tick up to 8 saved sample groups to compare their mean absorbance spectra.",
                  wraplength=660).pack(anchor="w", padx=12, pady=(12, 6))
        container = ttk.Frame(dialog)
        container.pack(fill="both", expand=True, padx=12, pady=4)
        canvas = tk.Canvas(container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        list_frame = ttk.Frame(canvas)
        list_frame.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=list_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        selections = []
        for index, group in enumerate(groups):
            variable = tk.BooleanVar(value=False)
            selections.append((variable, group))
            tk.Checkbutton(list_frame, text=group["label"], variable=variable, wraplength=640,
                           justify="left", anchor="w").grid(row=index, column=0, sticky="w", padx=4, pady=2)
        controls = ttk.Frame(dialog)
        controls.pack(fill="x", padx=12, pady=(4, 12))
        ttk.Button(controls, text="Select latest 8", command=lambda: [v.set(i < 8) for i, (v, _g) in enumerate(selections)]).pack(side="left", padx=3)
        ttk.Button(controls, text="Clear", command=lambda: [v.set(False) for v, _g in selections]).pack(side="left", padx=3)

        def plot_selected() -> None:
            selected = [group for variable, group in selections if variable.get()]
            if not selected:
                messagebox.showwarning("Select spectra", "Tick at least one saved sample group.", parent=dialog)
                return
            if len(selected) > 8:
                messagebox.showwarning("Too many spectra", "Select at most 8 groups so the graph and legend stay readable.", parent=dialog)
                return
            self.plot_overlays(selected)
            dialog.destroy()

        ttk.Button(controls, text="Plot selected spectra", command=plot_selected).pack(side="right", padx=3)

    def plot_overlays(self, groups: list[dict]) -> None:
        x = list(range(len(PLOT_CHANNELS)))
        self.axis.clear()
        for group in groups:
            means = [group["means"][CHANNEL_NAMES.index(channel)] for channel in PLOT_CHANNELS]
            sds = [group["sds"][CHANNEL_NAMES.index(channel)] for channel in PLOT_CHANNELS]
            line, = self.axis.plot(x[:-1], means[:-1], marker="o", markersize=4, linewidth=1.6,
                                   label=group["legend_label"])
            self.axis.errorbar(x[:-1], means[:-1], yerr=sds[:-1], fmt="none", ecolor=line.get_color(), capsize=2, alpha=0.75)
            self.axis.errorbar([x[-1]], [means[-1]], yerr=[sds[-1]], fmt="s", color=line.get_color(),
                               capsize=2, markersize=5, label="_nolegend_")
        self.axis.set_title("Selected sample spectra — dark- and water-blank corrected")
        self.axis.set_ylabel("Absorbance (AU)")
        self.axis.set_xlabel("AS7343 channels (VIS is broad-band, not a wavelength band)")
        self.axis.set_xticks(x, [f"{c}\n{CHANNEL_MAP[c]}" for c in PLOT_CHANNELS])
        self.axis.grid(True, axis="y", alpha=0.25)
        self.axis.axhline(0, color="#777777", linewidth=0.8, alpha=0.6)
        self.axis.tick_params(axis="x", labelsize=8)
        self.axis.legend(loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=8, frameon=False)
        self.figure.tight_layout(rect=(0, 0, 0.78, 1))
        self.canvas.draw_idle()

    def read_one(self, dark: bool) -> dict:
        if self.device is None or not self.device.is_open:
            raise RuntimeError("Connect to the Arduino first.")
        mode = "DARK" if dark else "LIGHT"
        self.device.write(("DARK\n" if dark else "MEASURE\n").encode("ascii"))
        self.device.flush()
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            line = self.device.readline().decode("utf-8", errors="replace").strip()
            if not line:
                continue
            if line.startswith("ERROR,"):
                raise RuntimeError("Arduino reported " + line)
            if not line.startswith("DATA,"):
                continue
            parts = line.split(",")
            if len(parts) != 3 + len(CHANNELS):
                raise ValueError(f"Expected {len(CHANNELS)} channel values, received {len(parts) - 3}.")
            if parts[1] != mode:
                continue
            return {"mode": mode, "arduino_ms": int(parts[2]),
                    **{name: float(value) for name, value in zip(CHANNEL_NAMES, parts[3:])}}
        raise TimeoutError("No measurement arrived within 8 seconds.")

    def capture_dark(self, count: int = 3) -> None:
        if not self.ready_for_reading():
            return
        amount = "one dark reading" if count == 1 else "three dark readings"
        if not messagebox.askyesno("Dark reference", f"Cover the optical chamber so no light reaches the sensor. The LED will be off. Take {amount} now?"):
            return
        self.run_async(self.calibration_worker, "dark_reference", True, count)

    def capture_blank(self, count: int = 3) -> None:
        if not self.ready_for_reading():
            return
        if self.dark_reference is None:
            messagebox.showwarning("Dark reference needed", "Capture a dark reference before setting the water blank.")
            return
        amount = "one blank reading" if count == 1 else "three blank readings"
        if not messagebox.askyesno("Water blank", f"Insert a cuvette filled with the same water used to dilute the juices, close the lid, and capture {amount}?"):
            return
        self.run_async(self.calibration_worker, "water_blank", False, count)

    def ready_for_reading(self) -> bool:
        if not self.store:
            messagebox.showwarning("Workbook needed", "Open or create the workbook first.")
            return False
        if self.device is None or not self.device.is_open:
            messagebox.showwarning("Arduino not connected", "Connect to the Arduino first.")
            return False
        return True

    def calibration_worker(self, kind: str, dark: bool, count: int) -> None:
        group_id = datetime.now().strftime("%Y%m%d_%H%M%S_") + uuid4().hex[:6]
        readings = [self.read_one(dark) for _ in range(count)]
        means = self.mean_readings(readings)
        self.store.add_calibration(kind, means, len(readings))
        if kind == "dark_reference":
            self.dark_reference = means
            record_type, name, juice = "dark_reference", "Dark reference", ""
        else:
            self.water_blank = means
            record_type, name, juice = "water_blank", "Water blank", "water"
        for idx, reading in enumerate(readings, 1):
            self.store.append_reading(reading, group_id=group_id, record_type=record_type,
                                      reading_index=idx, group_size=count, sample_name=name,
                                      juice_type=juice, dark=self.dark_reference,
                                      blank=self.water_blank if kind == "water_blank" else None)
        self.ui(self.update_calibration_status)
        self.ui(self.show_readings, readings, kind, name, "", None, None)
        self.ui(self.status.set, f"Saved {kind.replace('_', ' ')} to workbook")

    def capture_sample(self, count: int) -> None:
        if not self.ready_for_reading():
            return
        if self.dark_reference is None or self.water_blank is None:
            messagebox.showwarning("Calibration incomplete", "Set the dark reference and water blank before measuring juice.")
            return
        name = self.sample_name.get().strip()
        juice = self.juice_type.get().strip()
        if not name or not juice:
            messagebox.showwarning("Sample details needed", "Enter a sample name and juice type.")
            return
        try:
            concentration = self.optional_number(self.concentration.get(), "Concentration", 0, 100)
            storage_hours = self.optional_number(self.storage_hours.get(), "Storage time", 0, None)
            storage_temp = self.optional_number(self.storage_temp.get(), "Storage temperature", -50, 100)
        except ValueError as exc:
            messagebox.showwarning("Check sample details", str(exc))
            return
        if concentration is None:
            messagebox.showwarning("Concentration needed", "Enter concentration in % v/v, including 0 for water.")
            return
        self.run_async(self.sample_worker, count, name, juice, concentration,
                       self.prep_id.get().strip(), storage_hours, storage_temp)

    @staticmethod
    def optional_number(raw: str, label: str, minimum: Optional[float], maximum: Optional[float]) -> Optional[float]:
        raw = raw.strip()
        if not raw:
            return None
        try:
            value = float(raw)
        except ValueError as exc:
            raise ValueError(f"{label} must be a number or blank.") from exc
        if (minimum is not None and value < minimum) or (maximum is not None and value > maximum):
            raise ValueError(f"{label} must be between {minimum} and {maximum}.")
        return value

    def sample_worker(self, count: int, name: str, juice: str, concentration: float,
                      prep_id: str, storage_hours: Optional[float], storage_temp: Optional[float]) -> None:
        group_id = datetime.now().strftime("%Y%m%d_%H%M%S_") + uuid4().hex[:6]
        readings = []
        absorbances = []
        for idx in range(1, count + 1):
            reading = self.read_one(False)
            readings.append(reading)
            absorbances.append(self.store.append_reading(
                reading, group_id=group_id, record_type="sample", reading_index=idx,
                group_size=count, sample_name=name, juice_type=juice,
                concentration=concentration, prep_id=prep_id,
                storage_hours=storage_hours, storage_temp=storage_temp,
                dark=self.dark_reference, blank=self.water_blank,
            ))
            self.ui(self.status.set, f"Reading {idx}/{count} saved to workbook")
        self.ui(self.show_readings, readings, "sample", name, juice, concentration, absorbances)
        self.ui(self.status.set, f"Complete: {count} sample reading(s) saved")

    @staticmethod
    def mean_readings(readings: list[dict]) -> dict[str, float]:
        return {c: statistics.mean(float(r[c]) for r in readings) for c in CHANNEL_NAMES}

    def show_readings(self, readings: list[dict], kind: str, name: str, juice: str,
                      concentration: Optional[float], absorbance_rows: Optional[list[dict]]) -> None:
        self.last_batch = (readings, kind, name, juice, concentration, absorbance_rows)
        latest = readings[-1]
        means = self.mean_readings(readings)
        sds = {c: statistics.stdev([float(r[c]) for r in readings]) if len(readings) > 1 else 0.0 for c in CHANNEL_NAMES}
        if absorbance_rows and all(row is not None for row in absorbance_rows):
            displayed = absorbance_rows
        elif kind == "sample" and self.dark_reference is not None and self.water_blank is not None:
            displayed = [self.calculate_absorbance(r) for r in readings]
        else:
            displayed = []

        mode = self.plot_mode.get()
        use_absorbance = mode == "absorbance" and bool(displayed)
        xchannels = PLOT_CHANNELS
        x = list(range(len(xchannels)))
        self.axis.clear()
        for idx, reading in enumerate(readings):
            if use_absorbance:
                vals = [displayed[idx].get(c, float("nan")) for c in xchannels]
                label = f"Reading {idx + 1}"
            else:
                vals = [reading[c] for c in xchannels]
                label = f"Raw reading {idx + 1}"
            self.axis.scatter(x, vals, alpha=0.48, s=26, label=label)
        if len(readings) > 1:
            if use_absorbance:
                avg = [statistics.mean([row.get(c, float("nan")) for row in displayed]) for c in xchannels]
                err = [self.sample_sd([row.get(c, float("nan")) for row in displayed]) for c in xchannels]
            else:
                avg = [means[c] for c in xchannels]
                err = [sds[c] for c in xchannels]
            self.axis.errorbar(x, avg, yerr=err, marker="o", linewidth=1.7, capsize=3,
                               color="#233B50", label="Mean ± SD")
        title = "Absorbance" if use_absorbance else "Raw channel counts"
        if name:
            title += f" — {name}"
        if concentration is not None:
            title += f" ({concentration:g}% v/v)"
        self.axis.set_title(title)
        self.axis.set_ylabel("Absorbance (AU)" if use_absorbance else "Raw sensor count")
        self.axis.set_xlabel("AS7343 channels (VIS is broad-band, not a wavelength band)")
        self.axis.set_xticks(x, [f"{c}\n{CHANNEL_MAP[c]}" for c in xchannels])
        self.axis.tick_params(axis="x", labelsize=8)
        self.axis.grid(True, axis="y", alpha=0.25)
        self.axis.legend(loc="best", fontsize=8)
        self.figure.tight_layout()
        self.canvas.draw_idle()

        for item in self.table.get_children():
            self.table.delete(item)
        for channel, wave in CHANNELS:
            trans = self.calculate_transmission(latest, channel)
            absorb = self.calculate_absorbance(latest).get(channel) if self.dark_reference and self.water_blank else None
            if len(readings) > 1:
                mean_sd = f"{means[channel]:.2f} ± {sds[channel]:.2f}"
            else:
                mean_sd = "—"
            self.table.insert("", "end", values=(
                channel, wave, f"{latest[channel]:.0f}",
                f"{trans:.4f}" if trans is not None else "—",
                f"{absorb:.4f}" if absorb is not None else "—", mean_sd,
            ))
        self.table.yview_moveto(0)

    @staticmethod
    def sample_sd(values: list[float]) -> float:
        finite = [v for v in values if math.isfinite(v)]
        return statistics.stdev(finite) if len(finite) > 1 else 0.0

    def calculate_transmission(self, reading: dict, channel: str) -> Optional[float]:
        if self.dark_reference is None or self.water_blank is None:
            return None
        net_sample = float(reading[channel]) - self.dark_reference[channel]
        net_blank = self.water_blank[channel] - self.dark_reference[channel]
        if net_sample <= 0 or net_blank <= 0:
            return None
        return net_sample / net_blank

    def calculate_absorbance(self, reading: dict) -> dict[str, float]:
        result: dict[str, float] = {}
        for channel in CHANNEL_NAMES:
            trans = self.calculate_transmission(reading, channel)
            result[channel] = -math.log10(trans) if trans is not None and trans > 0 else float("nan")
        return result

    def redraw_last(self) -> None:
        # The latest batch is redrawn after changing the plot selector.
        if hasattr(self, "last_batch"):
            self.show_readings(*self.last_batch)

    def update_calibration_status(self) -> None:
        dark = "ready" if self.dark_reference is not None else "missing"
        blank = "ready" if self.water_blank is not None else "missing"
        self.calibration_status.set(f"Dark reference: {dark}    Water blank: {blank}")

    def ui(self, fn, *args) -> None:
        self.root.after(0, fn, *args)

    def close(self) -> None:
        if self.device is not None and self.device.is_open:
            self.device.close()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    app = LiveViewer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
