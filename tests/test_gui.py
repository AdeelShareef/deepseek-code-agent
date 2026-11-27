import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import pytest
pytest.importorskip("PySide6")
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox


def test_gui_mock_run_end_to_end(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    from gui.main_window import MainWindow
    w = MainWindow()
    try:
        w.doc.setText("input/Architecture_Documentation.md")
        w.view.setText("input/Architecture_View.md")
        w.out.setText(str(tmp_path / "out"))
        w.mock.setChecked(True)
        loop = QEventLoop()
        w.open_btn.setEnabled(False)
        QTimer.singleShot(30000, loop.quit)
        w.start()
        w.worker.done.connect(lambda r: QTimer.singleShot(50, loop.quit))
        w.worker.failed.connect(lambda m: QTimer.singleShot(50, loop.quit))
        loop.exec()
        app.processEvents()
        assert w.open_btn.isEnabled(), w.logbox.toPlainText()
        assert (tmp_path / "out" / "fractions_game" / "logic.py").exists()
        assert "finished" in w.logbox.toPlainText()
        assert "Cost: $" in w.cost_label.text() and w.cost_label.text() != "Cost: $0.0000"
    finally:
        w.close()


def test_gui_requires_key(monkeypatch):
    app = QApplication.instance() or QApplication([])
    from gui.main_window import MainWindow
    shown = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: shown.append(a[1]))
    w = MainWindow()
    try:
        w.key.setText("")
        w.mock.setChecked(False)
        w.start()
        assert shown and "API key" in shown[0]
    finally:
        w.close()
