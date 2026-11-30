"""
gui/widgets/toast.py - Thông báo nổi tự ẩn (Toast) ở góc phải trên cho các sự kiện mạng.
"""

from typing import List, Optional

from PyQt6.QtCore import (
    QEvent,
    QObject,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    pyqtSignal,
)
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from gui.icons import get_icon, get_pixmap
from gui.theme import LIGHT_PALETTE, ThemePalette


class ToastWidget(QFrame):
    """Thẻ thông báo nổi với hoạt ảnh fade-in/fade-out (chỉ dùng 1 QGraphicsOpacityEffect)."""

    closed = pyqtSignal(object)

    def __init__(
        self,
        title: str,
        message: str,
        level: str = "info",
        duration_ms: int = 3800,
        palette: ThemePalette = LIGHT_PALETTE,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._title = title
        self._message = message
        self._level = level
        self._duration_ms = duration_ms
        self._palette = palette
        self._closing = False

        self.setFixedWidth(310)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self._build_ui()
        self.apply_theme(palette)

        self._opacity = QGraphicsOpacityEffect(self)
        self._opacity.setOpacity(0.0)
        self.setGraphicsEffect(self._opacity)

        self._anim = QPropertyAnimation(self._opacity, b"opacity", self)
        self._anim.setDuration(190)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.dismiss)

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(14, 10, 10, 10)
        root.setSpacing(10)

        self.lbl_icon = QLabel()
        self.lbl_icon.setFixedSize(20, 20)
        self.lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self.lbl_icon, 0, Qt.AlignmentFlag.AlignTop)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)

        self.lbl_title = QLabel(self._title)
        self.lbl_title.setTextFormat(Qt.TextFormat.PlainText)
        t_font = QFont(self.font())
        t_font.setBold(True)
        t_font.setPixelSize(13)
        self.lbl_title.setFont(t_font)

        self.lbl_msg = QLabel(self._message)
        self.lbl_msg.setTextFormat(Qt.TextFormat.PlainText)
        m_font = QFont(self.font())
        m_font.setPixelSize(12)
        self.lbl_msg.setFont(m_font)
        self.lbl_msg.setWordWrap(True)
        self.lbl_msg.setFixedWidth(224)

        text_col.addWidget(self.lbl_title)
        text_col.addWidget(self.lbl_msg)
        root.addLayout(text_col, 1)

        self.btn_close = QPushButton()
        self.btn_close.setFixedSize(20, 20)
        self.btn_close.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.clicked.connect(self.dismiss)
        root.addWidget(self.btn_close, 0, Qt.AlignmentFlag.AlignTop)

        if self.layout() is not None:
            self.layout().activate()
        self.adjustSize()

    def start(self) -> None:
        self.show()
        self.raise_()
        self._anim.stop()
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()
        if self._duration_ms > 0:
            self._timer.start(self._duration_ms)

    def force_close(self) -> None:
        """Dừng ngay timer và animation trước khi remove/deleteLater (tránh BUG-17)."""
        self._closing = True
        self._timer.stop()
        self._anim.stop()

    def dismiss(self) -> None:
        if self._closing:
            return
        self._closing = True
        self._timer.stop()
        self._anim.stop()
        self._anim.setStartValue(self._opacity.opacity())
        self._anim.setEndValue(0.0)
        self._anim.finished.connect(lambda: self.closed.emit(self))
        self._anim.start()

    def enterEvent(self, event) -> None:
        if not self._closing:
            self._timer.stop()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        if not self._closing and self._duration_ms > 0:
            self._timer.start(1600)
        super().leaveEvent(event)

    def _accent_hex(self) -> str:
        p = self._palette
        if self._level == "success":
            return p.success
        if self._level == "warning":
            return p.warning
        if self._level == "error":
            return p.error
        return p.accent

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        acc = self._accent_hex()
        icon_name = {
            "success": "check",
            "warning": "alert",
            "error": "alert",
            "info": "wifi",
        }.get(self._level, "wifi")

        self.lbl_icon.setPixmap(get_pixmap(icon_name, acc, 17))
        self.lbl_title.setStyleSheet(f"color: {palette.text_primary}; background: transparent;")
        self.lbl_msg.setStyleSheet(f"color: {palette.text_secondary}; background: transparent;")
        self.btn_close.setIcon(get_icon("x", palette.text_muted, 13))
        self.btn_close.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none; border-radius: 5px; }}"
            f"QPushButton:hover {{ background-color: {palette.bg_hover}; }}"
        )
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        p = self._palette
        rect = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)

        path = QPainterPath()
        path.addRoundedRect(rect, 10.0, 10.0)

        painter.setBrush(QColor(p.bg_surface))
        painter.setPen(QPen(QColor(p.border_strong), 1.0))
        painter.drawPath(path)

        # Dải nhấn màu bên trái được cắt gọn theo hình bo góc
        painter.save()
        painter.setClipPath(path)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self._accent_hex()))
        painter.drawRect(QRectF(0.0, 0.0, 4.5, float(self.height())))
        painter.restore()
        painter.end()


class ToastManager(QObject):
    """Quản lý tối đa 3 toast xếp chồng tại góc phải trên của container."""

    def __init__(self, container: QWidget, palette: ThemePalette = LIGHT_PALETTE, top_offset: int = 16):
        super().__init__(container)
        self._container = container
        self._palette = palette
        self._top_offset = top_offset
        self._toasts: List[ToastWidget] = []
        self._max_visible = 3
        container.installEventFilter(self)

    def set_top_offset(self, offset: int) -> None:
        self._top_offset = max(8, int(offset))
        self._reposition()

    def show_toast(self, title: str, message: str, level: str = "info", duration_ms: int = 3800) -> ToastWidget:
        while len(self._toasts) >= self._max_visible:
            oldest = self._toasts[0]
            self._remove_toast(oldest)

        toast = ToastWidget(
            title=title,
            message=message,
            level=level,
            duration_ms=duration_ms,
            palette=self._palette,
            parent=self._container,
        )
        toast.closed.connect(self._remove_toast)
        self._toasts.append(toast)
        self._reposition()
        toast.start()
        return toast

    def _remove_toast(self, toast: ToastWidget) -> None:
        toast.force_close()
        if toast in self._toasts:
            self._toasts.remove(toast)
        toast.hide()
        toast.setParent(None)
        toast.deleteLater()
        self._reposition()

    def _reposition(self) -> None:
        cw = self._container.width()
        margin_right = 16
        y = self._top_offset
        gap = 8
        for toast in self._toasts:
            if toast.layout() is not None:
                toast.layout().activate()
            toast.adjustSize()
            h = max(toast.height(), toast.sizeHint().height())
            x = max(12, cw - toast.width() - margin_right)
            toast.move(x, y)
            toast.raise_()
            y += h + gap

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        for toast in self._toasts:
            toast.apply_theme(palette)

    def eventFilter(self, obj, event) -> bool:
        if obj is self._container and event.type() == QEvent.Type.Resize:
            self._reposition()
        return super().eventFilter(obj, event)
