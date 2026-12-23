"""Live AS7343 testing interface.

This is the second-stage interface for the spectrophotometer. It does not
take an Excel file as the unknown-sample input. It talks directly to the
Arduino, collects dark, water-blank and sample readings, calculates the
five model absorbances, and displays separate juice-type and concentration
predictions.

Run:
    python as7343_live_prediction_interface.py

The four baseline workbooks must be in the same folder as this file unless
the user selects another folder from the interface.
"""

from __future__ import annotations

import math
import time
from datetime import datetime, timezone
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import numpy as np
import pandas as pd

try:
    import serial
    from serial.tools import list_ports
except ImportError as exc:
    raise SystemExit(
        "Install the required packages first:\n"
        "python -m pip install pyserial pandas openpyxl scikit-learn matplotlib"
    ) from exc

from as7343_modeling import (
    FEATURES,
    JUICES,
    aggregate_specimens,
    fit_full_models,
    load_workbooks,
    predict_unknown,
)


CHANNELS = ["F1", "F2", "FZ", "F3", "F4", "FY", "F5", "FXL", "F6", "F7", "F8", "NIR", "VIS"]
MODEL_FEATURE_MAP = {
    "F4": "absorbance_F4",
    "FY": "absorbance_FY",
    "FXL": "absorbance_FXL",
    "F6": "absorbance_F6",
    "VIS": "absorbance_VIS",
}
BASELINE_FILES = [
    "12-12-apple.xlsx",
    "12-12-orange.xlsx",
    "12-12-pineapple.xlsx",
    "12-12-blackcurrant.xlsx",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def mean_readings(readings: list[dict[str, float]]) -> dict[str, float]:
    return {channel: float(np.mean([row[channel] for row in readings])) for channel in CHANNELS}


class LivePredictionInterface:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("AS7343 Live Juice Classification and Concentration")
        self.root.geometry("1100x760")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.base_dir = Path(__file__).resolve().parent
        self.training_dir = self.base_dir
        self.device: serial.Serial | None = None
        self.dark_reference: dict[str, float] | None = None
        self.water_blank: dict[str, float] | None = None
        self.models: dict | None = None
        self.training_specimens: pd.DataFrame | None = None
        self.last_result: dict | None = None

        self.port_var = tk.StringVar()
        self.sample_name_var = tk.StringVar(value="unknown_sample")
        self.regressor_var = tk.StringVar(value="Random forest regressor")
        self.status_var = tk.StringVar(value="Models not loaded. Select the baseline folder and train.")
        self.calibration_var = tk.StringVar(value="Dark reference: missing    Water blank: missing")
        self.type_result_var = tk.StringVar(value="Juice type: —")
        self.concentration_result_var = tk.StringVar(value="Concentration: —")
        self.confidence_var = tk.StringVar(value="Classifier confidence: —")

        self.build_ui()
        self.refresh_ports()

    def build_ui(self) -> None:
        connection = ttk.LabelFrame(self.root, text="Arduino connection")
        connection.pack(fill="x", padx=10, pady=8)
        ttk.Label(connection, text="Serial port:").grid(row=0, column=0, padx=5, pady=6)
        self.port_combo = ttk.Combobox(connection, textvariable=self.port_var, width=12, state="readonly")
        self.port_combo.grid(row=0, column=1, padx=5)
        ttk.Button(connection, text="Refresh ports", command=self.refresh_ports).grid(row=0, column=2, padx=5)
        self.connect_button = ttk.Button(connection, text="Connect", command=self.toggle_connection)
        self.connect_button.grid(row=0, column=3, padx=5)
        ttk.Button(connection, text="Choose baseline folder", command=self.choose_training_folder).grid(row=0, column=4, padx=5)
        ttk.Button(connection, text="Train / reload models", command=self.train_from_baseline).grid(row=0, column=5, padx=5)

        training = ttk.LabelFrame(self.root, text="Model settings")
        training.pack(fill="x", padx=10, pady=5)
        ttk.Label(training, text="Classification model: Random forest (fixed)").grid(
            row=0, column=0, columnspan=2, padx=5, pady=6, sticky="w"
        )
        ttk.Label(training, text="Concentration model:").grid(row=0, column=2, padx=5)
        ttk.Combobox(
            training,
            textvariable=self.regressor_var,
            values=["Linear regression", "Random forest regressor"],
            state="readonly",
            width=25,
        ).grid(row=0, column=3, padx=5)
        ttk.Label(training, textvariable=self.status_var).grid(row=1, column=0, columnspan=5, sticky="w", padx=5, pady=5)

        calibration = ttk.LabelFrame(self.root, text="Calibration and measurement")
        calibration.pack(fill="x", padx=10, pady=5)
        ttk.Label(calibration, text="Sample label:").grid(row=0, column=0, padx=5, pady=6)
        ttk.Entry(calibration, textvariable=self.sample_name_var, width=22).grid(row=0, column=1, padx=5)
        ttk.Button(calibration, text="Set dark reference (3 readings)", command=self.set_dark).grid(row=0, column=2, padx=5)
        ttk.Button(calibration, text="Set water blank (3 readings)", command=self.set_blank).grid(row=0, column=3, padx=5)
        ttk.Button(calibration, text="Measure and classify (3 readings)", command=self.measure_and_classify).grid(row=0, column=4, padx=5)
        ttk.Label(calibration, textvariable=self.calibration_var).grid(row=1, column=0, columnspan=6, sticky="w", padx=5, pady=5)

        result_frame = ttk.LabelFrame(self.root, text="Live result")
        result_frame.pack(fill="x", padx=10, pady=8)
        ttk.Label(result_frame, textvariable=self.type_result_var, font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=10, pady=5)
        ttk.Label(result_frame, textvariable=self.concentration_result_var, font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=10, pady=5)
        ttk.Label(result_frame, textvariable=self.confidence_var).pack(anchor="w", padx=10, pady=5)

        table_frame = ttk.LabelFrame(self.root, text="Latest calculated features")
        table_frame.pack(fill="both", expand=True, padx=10, pady=5)
        columns = ("channel", "raw", "dark", "blank", "transmission", "absorbance")
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings", height=13)
        headings = {
            "channel": "Channel", "raw": "Sample count", "dark": "Dark count",
            "blank": "Blank count", "transmission": "Transmission", "absorbance": "Absorbance",
        }
        for column in columns:
            self.table.heading(column, text=headings[column])
            self.table.column(column, width=150 if column == "channel" else 140, anchor="center")
        self.table.pack(fill="both", expand=True, padx=5, pady=5)

    def refresh_ports(self) -> None:
        ports = [port.device for port in list_ports.comports()]
        self.port_combo["values"] = ports
        if ports and self.port_var.get() not in ports:
            self.port_var.set(ports[0])

    def choose_training_folder(self) -> None:
        chosen = filedialog.askdirectory(initialdir=str(self.training_dir), title="Select folder containing the four baseline Excel files")
        if chosen:
            self.training_dir = Path(chosen)
            self.status_var.set(f"Baseline folder selected: {self.training_dir}")

    def toggle_connection(self) -> None:
        if self.device is not None and self.device.is_open:
            self.device.close()
            self.device = None
            self.connect_button.configure(text="Connect")
            self.status_var.set("Arduino disconnected.")
            return
        port = self.port_var.get().strip()
        if not port:
            messagebox.showerror("Connection", "Select the Arduino COM port first.")
            return
        try:
            self.device = serial.Serial(port, 115200, timeout=0.4)
            time.sleep(2.0)
            self.device.reset_input_buffer()
            self.device.write(b"PING\n")
            self.device.flush()
            reply = self.read_until_reply(timeout=5)
            if reply not in {"PONG", "READY"} and not reply.startswith("READY,"):
                raise RuntimeError(f"Unexpected Arduino reply: {reply}")
            self.connect_button.configure(text="Disconnect")
            self.status_var.set(f"Connected to {port}.")
        except Exception as exc:
            if self.device is not None:
                self.device.close()
            self.device = None
            messagebox.showerror("Connection failed", str(exc))

    def read_until_reply(self, timeout: float = 5) -> str:
        if self.device is None:
            raise RuntimeError("Arduino is not connected.")
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            line = self.device.readline().decode("utf-8", errors="replace").strip()
            if not line:
                continue
            if line.startswith("DATA,") or line.startswith("ERROR,") or line == "PONG" or line.startswith("READY"):
                return line
        raise TimeoutError("No response from the Arduino.")

    def request_reading(self, dark: bool) -> dict[str, float]:
        if self.device is None or not self.device.is_open:
            raise RuntimeError("Connect the Arduino first.")
        command = "DARK" if dark else "MEASURE"
        self.device.write((command + "\n").encode("ascii"))
        self.device.flush()
        deadline = time.monotonic() + 6
        while time.monotonic() < deadline:
            line = self.device.readline().decode("utf-8", errors="replace").strip()
            if not line:
                continue
            if line.startswith("ERROR,"):
                raise RuntimeError(line)
            if not line.startswith("DATA,"):
                continue
            parts = line.split(",")
            if len(parts) < 3 + len(CHANNELS):
                raise RuntimeError("The Arduino returned an incomplete DATA line.")
            mode = parts[1]
            expected_mode = "DARK" if dark else "LIGHT"
            if mode != expected_mode:
                continue
            return {channel: float(value) for channel, value in zip(CHANNELS, parts[3:3 + len(CHANNELS)])}
        raise TimeoutError(f"Timed out waiting for {command} reading.")

    def take_average(self, dark: bool, repeats: int = 3) -> dict[str, float]:
        return mean_readings([self.request_reading(dark) for _ in range(repeats)])

    def set_dark(self) -> None:
        try:
            messagebox.showinfo("Dark reference", "Cover the optical path and switch off room light entering the sensor, then click OK.")
            self.dark_reference = self.take_average(dark=True)
            self.update_calibration_label()
            self.status_var.set("Dark reference saved from three readings.")
        except Exception as exc:
            messagebox.showerror("Dark reference failed", str(exc))

    def set_blank(self) -> None:
        if self.dark_reference is None:
            messagebox.showwarning("Water blank", "Set the dark reference first.")
            return
        try:
            messagebox.showinfo("Water blank", "Insert the water-filled cuvette in the same orientation used for samples, then click OK.")
            self.water_blank = self.take_average(dark=False)
            self.update_calibration_label()
            self.status_var.set("Water blank saved from three readings.")
        except Exception as exc:
            messagebox.showerror("Water blank failed", str(exc))

    def update_calibration_label(self) -> None:
        dark = "ready" if self.dark_reference is not None else "missing"
        blank = "ready" if self.water_blank is not None else "missing"
        self.calibration_var.set(f"Dark reference: {dark}    Water blank: {blank}")

    def calculate_features(self, sample: dict[str, float]) -> tuple[dict[str, float], list[dict[str, object]]]:
        if self.dark_reference is None or self.water_blank is None:
            raise RuntimeError("Set both the dark reference and water blank first.")
        features: dict[str, float] = {}
        table_rows: list[dict[str, object]] = []
        for channel in CHANNELS:
            sample_net = sample[channel] - self.dark_reference[channel]
            blank_net = self.water_blank[channel] - self.dark_reference[channel]
            transmission = sample_net / blank_net if blank_net > 0 else float("nan")
            absorbance = -math.log10(transmission) if transmission > 0 else float("nan")
            feature_name = MODEL_FEATURE_MAP.get(channel)
            if feature_name is not None:
                features[feature_name] = absorbance
            table_rows.append({
                "channel": channel,
                "raw": sample[channel],
                "dark": self.dark_reference[channel],
                "blank": self.water_blank[channel],
                "transmission": transmission,
                "absorbance": absorbance,
            })
        missing = [feature for feature in FEATURES if not math.isfinite(features.get(feature, float("nan")))]
        if missing:
            raise RuntimeError("The following model absorbances are invalid: " + ", ".join(missing))
        return features, table_rows

    def train_from_baseline(self) -> None:
        try:
            paths = [self.training_dir / filename for filename in BASELINE_FILES]
            missing = [str(path) for path in paths if not path.exists()]
            if missing:
                raise FileNotFoundError("Missing baseline workbooks:\n" + "\n".join(missing))
            rows = load_workbooks(paths, baseline_only=True)
            specimens, _ = aggregate_specimens(rows)
            specimens = specimens.dropna(subset=FEATURES + ["concentration_pct"]).copy()
            if set(specimens["juice_type"]) != set(JUICES):
                raise ValueError("The baseline files do not contain all four required juice types.")
            self.models = fit_full_models(specimens)
            self.training_specimens = specimens
            self.status_var.set(
                f"Models trained on {len(specimens)} baseline specimens. "
                "Random forest classification is fixed; random forest regression is selected by default."
            )
        except Exception as exc:
            messagebox.showerror("Model training failed", str(exc))

    def measure_and_classify(self) -> None:
        if self.models is None:
            messagebox.showwarning("Models not loaded", "Click Train / reload models first.")
            return
        try:
            messagebox.showinfo("Unknown sample", "Insert the unknown juice cuvette in the same orientation as the water blank, then click OK.")
            sample = self.take_average(dark=False)
            features, table_rows = self.calculate_features(sample)
            X = pd.DataFrame([features], columns=FEATURES)
            classifier_name = "Random forest classifier"
            classifier = self.models["models"]["classification"][classifier_name]
            regressor = self.models["models"]["concentration"][self.regressor_var.get()]
            predicted_type = str(classifier.predict(X)[0])
            predicted_concentration = float(np.asarray(regressor.predict(X)).reshape(-1)[0])
            confidence = None
            if hasattr(classifier, "predict_proba"):
                confidence = float(np.max(classifier.predict_proba(X)[0]))

            self.type_result_var.set(f"Juice type: {predicted_type}")
            self.concentration_result_var.set(f"Concentration: {predicted_concentration:.1f} % v/v")
            self.confidence_var.set(
                f"Classifier confidence: {confidence:.1%}" if confidence is not None else "Classifier confidence: unavailable"
            )
            self.populate_table(table_rows)
            self.last_result = {
                "timestamp_utc": utc_now(),
                "sample_label": self.sample_name_var.get().strip(),
                "predicted_juice_type": predicted_type,
                "predicted_concentration_pct_vv": predicted_concentration,
                "classifier_model": classifier_name,
                "concentration_model": self.regressor_var.get(),
                "classifier_confidence": confidence,
                **features,
            }
            self.status_var.set("Live prediction complete. Treat this as an exploratory result until independently validated.")
        except Exception as exc:
            messagebox.showerror("Measurement failed", str(exc))

    def populate_table(self, rows: list[dict[str, object]]) -> None:
        for item in self.table.get_children():
            self.table.delete(item)
        for row in rows:
            def fmt(value: object) -> str:
                return "—" if value is None or not isinstance(value, (int, float)) or not math.isfinite(float(value)) else f"{float(value):.4f}"
            self.table.insert("", "end", values=(
                row["channel"], fmt(row["raw"]), fmt(row["dark"]), fmt(row["blank"]),
                fmt(row["transmission"]), fmt(row["absorbance"]),
            ))

    def close(self) -> None:
        if self.device is not None and self.device.is_open:
            self.device.close()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    LivePredictionInterface(root)
    root.mainloop()


if __name__ == "__main__":
    main()
