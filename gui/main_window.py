"""Desktop GUI: dark card layout with API key, input files, output folder, budget meter,
status chip, live colour-coded log.  Works the same on Windows, macOS and Linux."""
import html
import os
import re
import sys
from pathlib import Path

from PySide6.QtCore import QLocale, QObject, QThread, Signal, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QDoubleValidator
from PySide6.QtWidgets import (QApplication, QCheckBox, QFileDialog,
                               QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
                               QProgressBar, QPushButton, QTextEdit, QVBoxLayout, QWidget)

from agent.client import DeepSeekClient, MockClient, DEFAULT_MODEL
from agent.cost import CostTracker
from agent.loop import run_agent
from app_paths import resource_dir

PALETTE = {
    "@BG": "#0E1322", "@CARD": "#161D33", "@BORDER": "#27325A", "@INPUT": "#0C1120",
    "@TEXT": "#E9EDFA", "@MUTED": "#8E9ABB", "@ACCENT": "#5B8CFF", "@ACCENT2": "#7DA3FF",
    "@OK": "#3DD68C", "@WARN": "#F6B93B", "@BAD": "#FF6B6B",
}

QSS = """
QWidget#root { background: @BG; }
QWidget { color: @TEXT; font-family: "Segoe UI", "SF Pro Text", "Helvetica Neue", Arial, sans-serif; font-size: 13px; }
QLabel { background: transparent; }
QLabel#title { font-size: 24px; font-weight: 700; }
QLabel#subtitle { color: @MUTED; font-size: 13px; }
QLabel#cardTitle { font-size: 11px; font-weight: 700; color: @ACCENT2; letter-spacing: 1px; }
QLabel#fieldLabel { color: @MUTED; }
QLabel#cost { font-size: 20px; font-weight: 700; }
QLabel#meta { color: @MUTED; }
QFrame#card { background: @CARD; border: 1px solid @BORDER; border-radius: 12px; }
QLineEdit { background: @INPUT; border: 1px solid @BORDER; border-radius: 8px;
    padding: 6px 10px; min-height: 24px; selection-background-color: @ACCENT; }
QLineEdit:focus { border: 1px solid @ACCENT; }
QPushButton { background: #202A4A; border: 1px solid @BORDER; border-radius: 8px; padding: 8px 16px; font-weight: 600; }
QPushButton:hover { background: #2A3560; }
QPushButton:pressed { background: #1A2340; }
QPushButton:disabled { color: #5B668A; background: #131A2F; border-color: #1E2745; }
QPushButton#primary { background: @ACCENT; border: 1px solid @ACCENT; color: #FFFFFF; font-size: 15px; padding: 11px 28px; }
QPushButton#primary:hover { background: @ACCENT2; }
QPushButton#primary:disabled { background: #2A3A66; border-color: #2A3A66; color: #7F8DB5; }
QPushButton#small { padding: 6px 12px; min-width: 64px; min-height: 24px; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 18px; height: 18px; border-radius: 5px; border: 1px solid @BORDER; background: @INPUT; }
QCheckBox::indicator:checked { background: @ACCENT; border: 1px solid @ACCENT; }
QProgressBar { background: @INPUT; border: 1px solid @BORDER; border-radius: 6px; }
QProgressBar::chunk { background: @OK; border-radius: 5px; }
QProgressBar[level="warn"]::chunk { background: @WARN; }
QProgressBar[level="bad"]::chunk { background: @BAD; }
QProgressBar#busy { border: none; background: transparent; max-height: 4px; min-height: 4px; border-radius: 2px; }
QProgressBar#busy::chunk { background: @ACCENT; border-radius: 2px; }
QLabel#chip { border-radius: 11px; padding: 4px 14px; font-weight: 700; background: #26305A; color: @MUTED; }
QLabel#chip[state="running"] { background: #1D3A78; color: #A9C2FF; }
QLabel#chip[state="done"] { background: #15402F; color: @OK; }
QLabel#chip[state="warn"] { background: #4A3A12; color: @WARN; }
QLabel#chip[state="error"] { background: #4A1D24; color: @BAD; }
QTextEdit#log { background: @INPUT; border: 1px solid @BORDER; border-radius: 8px; padding: 8px;
    font-family: "Menlo", "Consolas", "DejaVu Sans Mono", "Courier New", monospace; font-size: 12px; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #2C3866; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QToolTip { background: @CARD; color: @TEXT; border: 1px solid @BORDER; padding: 4px; }
"""


def stylesheet() -> str:
    out = QSS
    for token in sorted(PALETTE, key=len, reverse=True):      # @ACCENT2 before @ACCENT
        out = out.replace(token, PALETTE[token])
    return out


class Worker(QObject):
    log = Signal(str)
    done = Signal(dict)
    failed = Signal(str)

    def __init__(self, doc, view, out, api_key, limit, mock):
        super().__init__()
        self.doc, self.view, self.out = doc, view, out
        self.api_key, self.limit, self.mock = api_key, limit, mock
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        try:
            client = MockClient() if self.mock else DeepSeekClient(self.api_key, DEFAULT_MODEL)
            result = run_agent(self.doc, self.view, self.out, client, CostTracker(self.limit),
                               log=self.log.emit, should_stop=lambda: self._stop)
            self.done.emit(result)
        except Exception as e:  # show any failure in the window instead of crashing
            self.failed.emit(f"{type(e).__name__}: {e}")


class BudgetEdit(QLineEdit):
    """Numeric budget field (USD). Same value()/setValue()/valueChanged interface as a spin box,
    but it styles identically on every platform."""
    valueChanged = Signal(float)

    def __init__(self, value=0.80, lo=0.05, hi=5.0):
        super().__init__()
        self._lo, self._hi = lo, hi
        validator = QDoubleValidator(lo, hi, 2, self)
        validator.setNotation(QDoubleValidator.StandardNotation)
        validator.setLocale(QLocale.c())
        self.setValidator(validator)
        self.setText(f"{value:.2f}")
        self.setAlignment(Qt.AlignRight)
        self.textChanged.connect(lambda _t: self.valueChanged.emit(self.value()))
        self.editingFinished.connect(lambda: self.setText(f"{self.value():.2f}"))

    def value(self) -> float:
        try:
            x = float(self.text().replace(",", "."))
        except ValueError:
            x = self._lo
        return min(max(x, self._lo), self._hi)

    def setValue(self, v):
        self.setText(f"{float(v):.2f}")


class MainWindow(QWidget):
    TURN_RE = re.compile(r"\[turn (\d+)\].*?cost=\$([0-9.]+)/\$([0-9.]+)")

    def __init__(self):
        super().__init__()
        self.setObjectName("root")
        self.setStyleSheet(stylesheet())
        self.setWindowTitle("Space Fractions Code Agent")
        self.resize(980, 800)
        self.setMinimumSize(900, 720)
        self.thread = None
        self.worker = None
        self.last_out = None

        # ----- inputs
        self.key = QLineEdit(os.getenv("DEEPSEEK_API_KEY", ""))
        self.key.setEchoMode(QLineEdit.Password)
        self.key.setPlaceholderText("sk-...   (kept in memory only, never saved)")
        self.doc, self.view, self.out = QLineEdit(), QLineEdit(), QLineEdit()
        self.limit = BudgetEdit(0.80)
        self.limit.setFixedWidth(96)
        self.limit.setToolTip("The agent stops automatically when the estimated cost reaches this value (USD)")
        self.mock = QCheckBox("Test mode  (free, no API call)")
        self.show_key = QPushButton("Show"); self.show_key.setObjectName("small")
        self.show_key.clicked.connect(self._toggle_key)

        # ----- header
        title = QLabel("Space Fractions Code Agent"); title.setObjectName("title")
        subtitle = QLabel("Turns architecture documents into a working desktop game with deepseek-v4-pro")
        subtitle.setObjectName("subtitle")
        titles = QVBoxLayout(); titles.setSpacing(2); titles.addWidget(title); titles.addWidget(subtitle)
        self.chip = QLabel("Idle"); self.chip.setObjectName("chip"); self.chip.setProperty("state", "idle")
        header = QHBoxLayout(); header.addLayout(titles); header.addStretch(1)
        header.addWidget(self.chip, 0, Qt.AlignTop)

        # ----- configuration card
        grid = QGridLayout(); grid.setHorizontalSpacing(12); grid.setVerticalSpacing(12)
        grid.setColumnStretch(1, 1)
        rows = [("DeepSeek API key", self.key, self.show_key),
                ("Architecture documentation", self.doc, self._browse_btn(self._pick_doc)),
                ("Architecture views", self.view, self._browse_btn(self._pick_view)),
                ("Output directory", self.out, self._browse_btn(self._pick_out))]
        for r, (label, field, button) in enumerate(rows):
            lab = QLabel(label); lab.setObjectName("fieldLabel"); lab.setMinimumWidth(170)
            grid.addWidget(lab, r, 0, Qt.AlignVCenter); grid.addWidget(field, r, 1); grid.addWidget(button, r, 2)
        lab = QLabel("Budget limit"); lab.setObjectName("fieldLabel")
        budget_row = QHBoxLayout(); budget_row.setSpacing(18)
        dollar = QLabel("$"); dollar.setObjectName("fieldLabel")
        budget_row.addWidget(dollar); budget_row.addSpacing(-10); budget_row.addWidget(self.limit)
        budget_row.addWidget(self.mock); budget_row.addStretch(1)
        grid.addWidget(lab, 4, 0, Qt.AlignVCenter); grid.addLayout(budget_row, 4, 1, 1, 2)
        config = self._card("CONFIGURATION", grid)

        # ----- actions
        self.run_btn = QPushButton("\u25B6  Run agent"); self.run_btn.setObjectName("primary")
        self.cancel_btn = QPushButton("Cancel"); self.cancel_btn.setEnabled(False)
        self.open_btn = QPushButton("Open output folder"); self.open_btn.setEnabled(False)
        self.run_btn.setCursor(Qt.PointingHandCursor)
        self.run_btn.clicked.connect(self.start)
        self.cancel_btn.clicked.connect(self.cancel)
        self.open_btn.clicked.connect(self.open_output)
        actions = QHBoxLayout(); actions.setSpacing(10)
        actions.addWidget(self.run_btn); actions.addWidget(self.cancel_btn)
        actions.addWidget(self.open_btn); actions.addStretch(1)
        self.busy = QProgressBar(); self.busy.setObjectName("busy"); self.busy.setRange(0, 1)
        self.busy.setTextVisible(False)

        # ----- status card (cost meter)
        self.cost_label = QLabel("Cost: $0.0000"); self.cost_label.setObjectName("cost")
        self.turn_label = QLabel("Turn 0"); self.turn_label.setObjectName("meta")
        self.limit_label = QLabel(""); self.limit_label.setObjectName("meta")
        top = QHBoxLayout(); top.addWidget(self.cost_label); top.addStretch(1)
        top.addWidget(self.turn_label); top.addSpacing(16); top.addWidget(self.limit_label)
        self.budget_bar = QProgressBar(); self.budget_bar.setRange(0, 1000)
        self.budget_bar.setTextVisible(False); self.budget_bar.setFixedHeight(10)
        self.budget_bar.setProperty("level", "ok")
        status_lay = QVBoxLayout(); status_lay.setSpacing(10)
        status_lay.addLayout(top); status_lay.addWidget(self.budget_bar)
        status = self._card("BUDGET", status_lay)

        # ----- log card
        self.logbox = QTextEdit(); self.logbox.setObjectName("log"); self.logbox.setReadOnly(True)
        self.logbox.setMinimumHeight(190)
        log_lay = QVBoxLayout(); log_lay.addWidget(self.logbox)
        log_card = self._card("LIVE LOG", log_lay)

        root = QVBoxLayout(self); root.setContentsMargins(28, 24, 28, 24); root.setSpacing(16)
        root.addLayout(header); root.addWidget(config); root.addLayout(actions); root.addWidget(self.busy)
        root.addWidget(status); root.addWidget(log_card, 1)
        self._preload_defaults()
        self._refresh_limit_label()
        self.limit.valueChanged.connect(self._refresh_limit_label)

    # ---- building blocks
    def _card(self, title, inner_layout):
        frame = QFrame(); frame.setObjectName("card")
        lay = QVBoxLayout(frame); lay.setContentsMargins(20, 16, 20, 18); lay.setSpacing(12)
        t = QLabel(title); t.setObjectName("cardTitle")
        lay.addWidget(t); lay.addLayout(inner_layout)
        return frame

    def _browse_btn(self, handler):
        b = QPushButton("Browse"); b.setObjectName("small"); b.clicked.connect(handler)
        return b

    def _toggle_key(self):
        hidden = self.key.echoMode() == QLineEdit.Password
        self.key.setEchoMode(QLineEdit.Normal if hidden else QLineEdit.Password)
        self.show_key.setText("Hide" if hidden else "Show")

    def _set_state(self, state, text):
        self.chip.setText(text); self.chip.setProperty("state", state)
        self.chip.style().unpolish(self.chip); self.chip.style().polish(self.chip)

    def _set_level(self, level):
        if self.budget_bar.property("level") != level:
            self.budget_bar.setProperty("level", level)
            self.budget_bar.style().unpolish(self.budget_bar); self.budget_bar.style().polish(self.budget_bar)

    def _refresh_limit_label(self):
        self.limit_label.setText("limit $%.2f" % self.limit.value())

    # ---- helpers
    def _preload_defaults(self):
        base = resource_dir() / "input"
        for edit, name in ((self.doc, "Architecture_Documentation.md"), (self.view, "Architecture_View.md")):
            if (base / name).exists():
                edit.setText(str(base / name))
        self.out.setText(str(Path.home() / "SpaceFractionsOutput"))

    def _pick_file(self, edit):
        p, _ = QFileDialog.getOpenFileName(self, "Select Markdown file", edit.text() or str(Path.home()),
                                           "Markdown (*.md);;All files (*)")
        if p: edit.setText(p)

    def _pick_doc(self): self._pick_file(self.doc)
    def _pick_view(self): self._pick_file(self.view)

    def _pick_out(self):
        p = QFileDialog.getExistingDirectory(self, "Select output directory", self.out.text() or str(Path.home()))
        if p: self.out.setText(p)

    @staticmethod
    def _log_color(line):
        t = line.strip()
        if not t:
            return PALETTE["@TEXT"], False
        if "WARNING" in t or t.startswith("Cancelling"):
            return PALETTE["@WARN"], False
        if t.startswith(("ERROR", "STOPPED")) or "failed" in t.lower() and "tool:" in t:
            return PALETTE["@BAD"], True
        if t.startswith("[turn"):
            return PALETTE["@ACCENT2"], False
        if t.startswith("tool:"):
            return (PALETTE["@OK"] if "OK:" in t or "passed" in t or "Finished" in t else PALETTE["@MUTED"]), False
        if t.startswith(("Step ", "RESULT", "Project folder", "Output folder")):
            return PALETTE["@TEXT"], True
        return PALETTE["@MUTED"], False

    def append(self, text):
        for line in str(text).splitlines() or [""]:
            color, bold = self._log_color(line)
            indent = len(line) - len(line.lstrip(" "))
            body = "&nbsp;" * indent + html.escape(line.lstrip(" ")) if line.strip() else "&nbsp;"
            weight = "font-weight:700;" if bold else ""
            self.logbox.append(f'<span style="color:{color};{weight}">{body}</span>')
        self.logbox.verticalScrollBar().setValue(self.logbox.verticalScrollBar().maximum())
        m = self.TURN_RE.search(str(text))
        if m:
            turn, cost, limit = int(m.group(1)), float(m.group(2)), float(m.group(3))
            self.turn_label.setText(f"Turn {turn}")
            self.cost_label.setText(f"Cost: ${cost:.4f}")
            self.limit_label.setText(f"limit ${limit:.2f}")
            frac = min(cost / limit, 1.0) if limit > 0 else 0
            self.budget_bar.setValue(int(frac * 1000))
            self._set_level("bad" if frac >= 0.9 else "warn" if frac >= 0.7 else "ok")

    def _set_running(self, running):
        self.run_btn.setEnabled(not running); self.cancel_btn.setEnabled(running)
        self.busy.setRange(0, 0 if running else 1)

    # ---- actions
    def start(self):
        if not self.mock.isChecked() and not self.key.text().strip():
            QMessageBox.warning(self, "API key missing", "Enter your DeepSeek API key (or tick Test mode).")
            return
        for label, edit in (("Documentation", self.doc), ("View", self.view)):
            if not Path(edit.text()).is_file():
                QMessageBox.warning(self, "File missing", f"{label} file not found:\n{edit.text()}")
                return
        if not self.out.text().strip():
            QMessageBox.warning(self, "Output missing", "Choose an output directory.")
            return
        self.logbox.clear(); self.open_btn.setEnabled(False)
        self.cost_label.setText("Cost: $0.0000"); self.turn_label.setText("Turn 0")
        self.budget_bar.setValue(0); self._set_level("ok"); self._refresh_limit_label()
        self._set_state("running", "Running"); self._set_running(True)
        self.thread = QThread()
        self.worker = Worker(self.doc.text(), self.view.text(), self.out.text(),
                             self.key.text().strip(), self.limit.value(), self.mock.isChecked())
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.log.connect(self.append)
        self.worker.done.connect(self._on_done)
        self.worker.failed.connect(self._on_failed)
        self.thread.start()

    def cancel(self):
        if self.worker:
            self.worker.stop(); self.append("Cancelling after the current step ...")

    def _finish_thread(self):
        self._set_running(False)
        if self.thread:
            self.thread.quit(); self.thread.wait(5000)

    def _on_done(self, result):
        self.last_out = result.get("output_dir") or self.out.text()
        self.append("Project folder: " + self.last_out)
        self._finish_thread()
        self.append(f"\nRESULT: {result['status']}  |  cost ${result['cost_usd']}")
        if result.get("summary"): self.append(result["summary"])
        status = result["status"]
        label = {"finished": ("done", "Finished"), "budget_exceeded": ("warn", "Budget reached"),
                 "cancelled": ("warn", "Cancelled"), "max_turns": ("warn", "Turn limit")}.get(status, ("warn", status))
        self._set_state(*label)
        self.open_btn.setEnabled(True)

    def _on_failed(self, msg):
        self._finish_thread()
        self._set_state("error", "Error")
        self.append("ERROR: " + msg)
        QMessageBox.critical(self, "Agent error", msg)

    def open_output(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(self.last_out or self.out.text()))

    def closeEvent(self, e):
        if self.worker: self.worker.stop()
        if self.thread and self.thread.isRunning():
            self.thread.quit(); self.thread.wait(3000)
        super().closeEvent(e)


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")          # identical look on Windows / macOS / Linux
    w = MainWindow(); w.show()
    sys.exit(app.exec())
