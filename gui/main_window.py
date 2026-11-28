"""Minimal desktop GUI: API key, input files, output folder, Run / Cancel, live log + cost."""
import os
import sys
from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QApplication, QCheckBox, QDoubleSpinBox, QFileDialog, QFormLayout,
                               QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
                               QProgressBar, QPushButton, QVBoxLayout, QWidget)

from agent.client import DeepSeekClient, MockClient, DEFAULT_MODEL
from agent.cost import CostTracker
from agent.loop import run_agent
from app_paths import resource_dir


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


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DeepSeek Code Agent - Space Fractions generator")
        self.resize(820, 640)
        self.thread = None
        self.worker = None

        self.key = QLineEdit(os.getenv("DEEPSEEK_API_KEY", ""))
        self.key.setEchoMode(QLineEdit.Password)
        self.key.setPlaceholderText("sk-...  (kept in memory only, never saved)")
        self.doc = QLineEdit(); self.view = QLineEdit(); self.out = QLineEdit()
        self.limit = QDoubleSpinBox(); self.limit.setRange(0.05, 5.0); self.limit.setSingleStep(0.05)
        self.limit.setValue(0.80); self.limit.setPrefix("$ ")
        self.mock = QCheckBox("Test mode (no API call, free)")

        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        for e in (self.key, self.doc, self.view, self.out):
            e.setMinimumWidth(420)
        form.addRow("DeepSeek API key:", self.key)
        form.addRow("Architecture_Documentation.md:", self._row(self.doc, self._pick_doc))
        form.addRow("Architecture_View.md:", self._row(self.view, self._pick_view))
        form.addRow("Output directory:", self._row(self.out, self._pick_out))
        form.addRow("Budget limit (USD):", self.limit)
        form.addRow("", self.mock)

        self.run_btn = QPushButton("Run agent")
        self.cancel_btn = QPushButton("Cancel"); self.cancel_btn.setEnabled(False)
        self.open_btn = QPushButton("Open output folder"); self.open_btn.setEnabled(False)
        self.run_btn.clicked.connect(self.start)
        self.cancel_btn.clicked.connect(self.cancel)
        self.open_btn.clicked.connect(self.open_output)
        buttons = QHBoxLayout()
        for b in (self.run_btn, self.cancel_btn, self.open_btn):
            buttons.addWidget(b)

        self.cost_label = QLabel("Cost: $0.0000")
        self.progress = QProgressBar(); self.progress.setRange(0, 1); self.progress.setTextVisible(False)
        self.logbox = QPlainTextEdit(); self.logbox.setReadOnly(True)

        layout = QVBoxLayout(self)
        layout.addLayout(form); layout.addLayout(buttons)
        layout.addWidget(self.progress); layout.addWidget(self.cost_label); layout.addWidget(self.logbox)
        self._preload_defaults()

    # ---- helpers
    def _row(self, edit, handler):
        w = QWidget(); h = QHBoxLayout(w); h.setContentsMargins(0, 0, 0, 0)
        btn = QPushButton("Browse..."); btn.clicked.connect(handler)
        h.addWidget(edit); h.addWidget(btn)
        return w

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

    def append(self, text):
        self.logbox.appendPlainText(text)
        if text.startswith("[turn") and "cost=$" in text:
            self.cost_label.setText("Cost: $" + text.split("cost=$")[1].split("/")[0] +
                                    "  (limit $%.2f)" % self.limit.value())

    def _set_running(self, running):
        self.run_btn.setEnabled(not running); self.cancel_btn.setEnabled(running)
        self.progress.setRange(0, 0 if running else 1)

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
        self.logbox.clear(); self.cost_label.setText("Cost: $0.0000"); self.open_btn.setEnabled(False)
        self._set_running(True)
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
        self.open_btn.setEnabled(True)

    def _on_failed(self, msg):
        self._finish_thread()
        self.append("ERROR: " + msg)
        QMessageBox.critical(self, "Agent error", msg)

    def open_output(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(getattr(self, "last_out", None) or self.out.text()))

    def closeEvent(self, e):
        if self.worker: self.worker.stop()
        if self.thread and self.thread.isRunning():
            self.thread.quit(); self.thread.wait(3000)
        super().closeEvent(e)


def main():
    app = QApplication(sys.argv)
    w = MainWindow(); w.show()
    sys.exit(app.exec())
