"""
gui/widgets/composer.py - Khung nhập tin nhắn đa dòng tự giãn, nút đính kèm, Emoji Picker & Gửi.
"""

from typing import Optional

from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

import config
from gui.icons import get_icon
from gui.theme import LIGHT_PALETTE, ThemePalette

_COMMON_EMOJIS = (
    "😀", "😄", "😁", "😂", "😊", "😍", "🥳", "😎",
    "🤔", "😅", "😭", "😮", "👍", "👎", "👏", "🙌",
    "🙏", "🤝", "❤️", "🔥", "✨", "🎉", "💯", "✅",
    "❌", "⚡", "📌", "📎", "📁", "💻", "🌐", "📡",
    "🚀", "⏱️", "🔒", "🛠️", "📄", "🖼️", "📦", "☕",
)


class AutoResizeTextEdit(QPlainTextEdit):
    """Ô nhập đa dòng: Enter gửi tin, Shift+Enter xuống dòng, tự giãn 1 đến 5 dòng."""

    send_requested = pyqtSignal()
    focus_changed = pyqtSignal(bool)
    text_too_long = pyqtSignal(int, int)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._min_h = 34
        self._max_h = 112
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.document().setDocumentMargin(4)
        self.textChanged.connect(self._adjust_height)
        self._adjust_height()

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
                self.send_requested.emit()
                event.accept()
                return
        super().keyPressEvent(event)

    def insertFromMimeData(self, source) -> None:
        if source is None or not source.hasText():
            return
        pasted = source.text()
        cur_len = len(self.toPlainText()) - len(self.textCursor().selectedText())
        total_len = cur_len + len(pasted)
        if total_len > config.MAX_MESSAGE_CHARS:
            self.text_too_long.emit(total_len, config.MAX_MESSAGE_CHARS)
            return
        self.insertPlainText(pasted)

    def focusInEvent(self, event) -> None:
        super().focusInEvent(event)
        self.focus_changed.emit(True)

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        self.focus_changed.emit(False)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._adjust_height()

    def _adjust_height(self) -> None:
        lines = max(1.0, float(self.document().size().height()))
        line_spacing = max(14, self.fontMetrics().lineSpacing())
        target = int(lines * line_spacing + 16)
        clamped = max(self._min_h, min(self._max_h, target))
        if self.height() != clamped:
            self.setFixedHeight(clamped)


class EmojiPickerPopup(QFrame):
    """Bảng chọn Emoji gọn nhẹ thuần PyQt6."""

    emoji_selected = pyqtSignal(str)

    def __init__(self, palette: ThemePalette = LIGHT_PALETTE, parent: Optional[QWidget] = None):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self._palette = palette
        self._buttons = []
        self.setObjectName("EmojiPopup")
        self._build_ui()
        self.apply_theme(palette)

    def _build_ui(self) -> None:
        grid = QGridLayout(self)
        grid.setContentsMargins(8, 8, 8, 8)
        grid.setSpacing(3)

        font = QFont(self.font())
        font.setPixelSize(17)

        for idx, emo in enumerate(_COMMON_EMOJIS):
            btn = QPushButton(emo)
            btn.setFont(font)
            btn.setFixedSize(32, 32)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _checked=False, ch=emo: self._pick(ch))
            self._buttons.append(btn)
            grid.addWidget(btn, idx // 8, idx % 8)

    def _pick(self, ch: str) -> None:
        self.emoji_selected.emit(ch)
        self.hide()

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.setStyleSheet(
            f"#EmojiPopup {{"
            f"  background-color: {palette.bg_surface};"
            f"  border: 1px solid {palette.border_strong};"
            f"  border-radius: 12px;"
            f"}}"
        )
        btn_qss = (
            f"QPushButton {{ background: transparent; border: none; border-radius: 7px; }}"
            f"QPushButton:hover {{ background-color: {palette.bg_surface_alt}; }}"
        )
        for btn in self._buttons:
            btn.setStyleSheet(btn_qss)


class MessageComposer(QFrame):
    """Thanh soạn thảo tin nhắn hiện đại kèm đính kèm file, bảng emoji và nút gửi gradient."""

    message_submitted = pyqtSignal(str)
    message_too_long = pyqtSignal(int, int)
    attach_clicked = pyqtSignal()

    def __init__(self, palette: ThemePalette = LIGHT_PALETTE, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._palette = palette
        self._enabled = False
        self._focused = False

        self.setObjectName("ComposerContainer")
        self._build_ui()
        self.apply_theme(palette)
        self.set_enabled_state(False)

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 8, 14, 12)
        outer.setSpacing(0)

        self.pill = QFrame()
        self.pill.setObjectName("ComposerPill")
        pill_layout = QHBoxLayout(self.pill)
        pill_layout.setContentsMargins(8, 5, 8, 5)
        pill_layout.setSpacing(6)

        self.btn_attach = QPushButton()
        self.btn_attach.setFixedSize(34, 34)
        self.btn_attach.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_attach.setToolTip("Đính kèm & Gửi File (hoặc kéo thả file vào khung chat)")
        self.btn_attach.clicked.connect(self.attach_clicked.emit)

        self.btn_emoji = QPushButton()
        self.btn_emoji.setFixedSize(34, 34)
        self.btn_emoji.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_emoji.setToolTip("Chèn biểu tượng cảm xúc")
        self.btn_emoji.clicked.connect(self._toggle_emoji_popup)

        self.text_input = AutoResizeTextEdit()
        self.text_input.setPlaceholderText("Nhập tin nhắn hoặc /help... (Enter để gửi, Shift+Enter xuống dòng)")
        self.text_input.send_requested.connect(self._emit_message)
        self.text_input.focus_changed.connect(self._on_focus_changed)
        self.text_input.text_too_long.connect(self.message_too_long.emit)

        self.btn_send = QPushButton()
        self.btn_send.setFixedSize(36, 36)
        self.btn_send.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_send.setToolTip("Gửi tin nhắn (Enter)")
        self.btn_send.clicked.connect(self._emit_message)

        pill_layout.addWidget(self.btn_attach, 0, Qt.AlignmentFlag.AlignBottom)
        pill_layout.addWidget(self.btn_emoji, 0, Qt.AlignmentFlag.AlignBottom)
        pill_layout.addWidget(self.text_input, 1, Qt.AlignmentFlag.AlignVCenter)
        pill_layout.addWidget(self.btn_send, 0, Qt.AlignmentFlag.AlignBottom)

        outer.addWidget(self.pill)

        self.emoji_popup = EmojiPickerPopup(self._palette, self)
        self.emoji_popup.emoji_selected.connect(self._insert_emoji)

    def _toggle_emoji_popup(self) -> None:
        if not self._enabled:
            return
        if self.emoji_popup.isVisible():
            self.emoji_popup.hide()
            return
        self.emoji_popup.adjustSize()
        popup_w = self.emoji_popup.width()
        popup_h = self.emoji_popup.height()

        btn_top_left = self.btn_emoji.mapToGlobal(QPoint(0, 0))
        btn_bottom_left = self.btn_emoji.mapToGlobal(QPoint(0, self.btn_emoji.height()))
        x = btn_top_left.x()
        y = btn_top_left.y() - popup_h - 8

        screen = QApplication.screenAt(btn_top_left) or QApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            if y < avail.top() + 8:
                y = btn_bottom_left.y() + 8
            max_x = max(avail.left() + 4, avail.right() - popup_w - 4)
            max_y = max(avail.top() + 4, avail.bottom() - popup_h - 4)
            x = max(avail.left() + 4, min(x, max_x))
            y = max(avail.top() + 4, min(y, max_y))

        self.emoji_popup.move(QPoint(x, y))
        self.emoji_popup.show()

    def _insert_emoji(self, emoji_str: str) -> None:
        self.text_input.insertPlainText(emoji_str)
        self.text_input.setFocus()

    def _emit_message(self) -> None:
        if not self._enabled:
            return
        content = self.text_input.toPlainText().strip()
        if not content:
            return
        if len(content) > config.MAX_MESSAGE_CHARS:
            self.message_too_long.emit(len(content), config.MAX_MESSAGE_CHARS)
            return
        self.message_submitted.emit(content)

    def _on_focus_changed(self, focused: bool) -> None:
        self._focused = focused
        self._sync_pill_style()

    def set_enabled_state(self, enabled: bool, placeholder: Optional[str] = None) -> None:
        self._enabled = enabled
        self.text_input.setEnabled(enabled)
        self.btn_attach.setEnabled(enabled)
        self.btn_emoji.setEnabled(enabled)
        self.btn_send.setEnabled(enabled)

        if placeholder is not None:
            self.text_input.setPlaceholderText(placeholder)
        elif enabled:
            self.text_input.setPlaceholderText("Nhập tin nhắn hoặc /help... (Enter để gửi, Shift+Enter xuống dòng)")
        else:
            self.text_input.setPlaceholderText("Chọn một peer đang online để bắt đầu nhắn tin...")

        self._sync_pill_style()

    def focus_input(self) -> None:
        self.text_input.setFocus()

    def text(self) -> str:
        return self.text_input.toPlainText()

    def set_text(self, value: str) -> None:
        val = value or ""
        if len(val) > config.MAX_MESSAGE_CHARS:
            self.message_too_long.emit(len(val), config.MAX_MESSAGE_CHARS)
            return
        self.text_input.setPlainText(val)

    def clear(self) -> None:
        self.text_input.clear()

    def _sync_pill_style(self) -> None:
        p = self._palette
        border_col = p.accent_bright if (self._focused and self._enabled) else p.border_strong if self._enabled else p.border
        bg_col = p.bg_surface if self._enabled else p.bg_app
        self.pill.setStyleSheet(
            f"#ComposerPill {{"
            f"  background-color: {bg_col};"
            f"  border: 1.5px solid {border_col};"
            f"  border-radius: 20px;"
            f"}}"
        )
        self.text_input.setStyleSheet(
            f"QPlainTextEdit {{ background: transparent; border: none; color: {p.text_primary}; font-size: 13px; }}"
            f"QPlainTextEdit:disabled {{ color: {p.text_muted}; }}"
        )

        icon_col = p.text_secondary if self._enabled else p.text_muted
        self.btn_attach.setIcon(get_icon("paperclip", icon_col, 18))
        self.btn_emoji.setIcon(get_icon("smile", icon_col, 18))
        tool_qss = (
            f"QPushButton {{ background: transparent; border: none; border-radius: 17px; }}"
            f"QPushButton:hover:enabled {{ background-color: {p.bg_surface_alt}; }}"
        )
        self.btn_attach.setStyleSheet(tool_qss)
        self.btn_emoji.setStyleSheet(tool_qss)

        if self._enabled:
            self.btn_send.setIcon(get_icon("send", "#FFFFFF", 16))
            self.btn_send.setStyleSheet(
                f"QPushButton {{"
                f"  background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {p.bubble_out_start}, stop:1 {p.bubble_out_end});"
                f"  border: none;"
                f"  border-radius: 18px;"
                f"}}"
                f"QPushButton:hover {{ background: {p.accent_bright}; }}"
            )
        else:
            self.btn_send.setIcon(get_icon("send", p.text_muted, 16))
            self.btn_send.setStyleSheet(
                f"QPushButton {{ background-color: {p.border}; border: none; border-radius: 18px; }}"
            )

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.setStyleSheet(f"#ComposerContainer {{ background-color: {palette.bg_chat_canvas}; }}")
        self.emoji_popup.apply_theme(palette)
        self._sync_pill_style()
