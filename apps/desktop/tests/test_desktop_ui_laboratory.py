from PySide6.QtCore import Qt
from gsmr_analyzer.sources.base import Mode


def test_inspect_fixture(window, qtbot):
    panel = window.open_lab("etcs")
    assert panel.combo.count() > 100
    assert window.open_lab("etcs") is panel
    for i in (0, panel.combo.count() - 1):
        panel.combo.setCurrentIndex(i)
        leaf = next(t for t in panel.items.values() if not t.childCount() and t.data(0, Qt.UserRole)[1] > t.data(0, Qt.UserRole)[0])
        a, b = leaf.data(0, Qt.UserRole)
        panel.tree.setCurrentItem(leaf)
        assert panel.bits.textCursor().selectedText() == panel.bits.toPlainText()[a:b]
        other = next(t for t in panel.items.values() if not t.childCount() and
                     t.data(0, Qt.UserRole)[0] > b and t.data(0, Qt.UserRole)[1] > t.data(0, Qt.UserRole)[0])
        cursor = panel.bits.textCursor()
        cursor.setPosition(other.data(0, Qt.UserRole)[0])
        panel.bits.setTextCursor(cursor)
        assert panel.tree.currentItem() is other
    window.set_language("he")
    assert "בדיקה" in panel.summary.text()
    panel.close()
    qtbot.waitUntil(lambda: "etcs" not in window.lab_windows)


def test_rf_tool_is_separate(window, qtbot):
    before = window.session.mode
    window.select_workspace(Mode.LIVE_RF)
    panel = window.lab_windows["rf"]
    assert panel.isVisible() and window.session.mode == before
    panel.close()
    qtbot.waitUntil(lambda: "rf" not in window.lab_windows)
