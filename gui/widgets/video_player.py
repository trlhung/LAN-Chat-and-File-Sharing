"""
gui/widgets/video_player.py - Trình phát video nội tuyến cho thẻ FileBubbleWidget.
"""

import os
from typing import Optional

from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from gui.icons import get_icon
from gui.theme import LIGHT_PALETTE, ThemePalette

try:
    from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
    from PyQt6.QtMultimediaWidgets import QVideoWidget
    _MULTIMEDIA_AVAILABLE = True
except Exception:
    QAudioOutput = None
    QMediaPlayer = None
    QVideoWidget = None
    _MULTIMEDIA_AVAILABLE = False

VIDEO_EXTENSIONS = (".mp4", ".mov", ".webm", ".mkv")


def is_multimedia_available() -> bool:
    """Kiểm tra QtMultimedia có sẵn sàng trong môi trường hiện tại hay không."""
    return _MULTIMEDIA_AVAILABLE


def is_playable_video(path_or_name: str) -> bool:
    """Kiểm tra tên file/đường dẫn có phải định dạng video hỗ trợ hay không."""
    if not path_or_name:
        return False
    _, ext = os.path.splitext(path_or_name.strip().lower())
    return ext in VIDEO_EXTENSIONS


def format_duration_ms(ms: int) -> str:
    """Định dạng thời lượng mili-giây sang MM:SS hoặc H:MM:SS."""
    total_sec = max(0, int(ms) // 1000)
    hours, rem = divmod(total_sec, 3600)
    minutes, seconds = divmod(rem, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"


class InlineVideoPlayerWidget(QFrame):
    """Trình phát video nhỏ gọn nhúng trong FileBubbleWidget."""

    closed = pyqtSignal()
    _current_playing: Optional["InlineVideoPlayerWidget"] = None

    def __init__(
        self,
        palette: ThemePalette = LIGHT_PALETTE,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._palette = palette
        self._duration_ms = 0
        self._position_ms = 0
        self._is_seeking = False
        self._released = False

        self.setObjectName("InlineVideoPlayer")
        self._build_ui()
        self._init_player()
        self.apply_theme(palette)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.video_container = QFrame()
        self.video_container.setObjectName("VideoSurfaceFrame")
        self.video_container.setStyleSheet(
            "#VideoSurfaceFrame { background-color: #000000; border-radius: 8px; }"
        )
        vc_layout = QVBoxLayout(self.video_container)
        vc_layout.setContentsMargins(0, 0, 0, 0)
        vc_layout.setSpacing(0)

        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumHeight(180)
        self.video_widget.setMaximumHeight(200)
        vc_layout.addWidget(self.video_widget)
        layout.addWidget(self.video_container)

        self.lbl_error = QLabel()
        self.lbl_error.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_error.setWordWrap(True)
        self.lbl_error.setVisible(False)
        err_font = QFont(self.font())
        err_font.setPixelSize(11)
        self.lbl_error.setFont(err_font)
        layout.addWidget(self.lbl_error)

        controls_row = QHBoxLayout()
        controls_row.setContentsMargins(0, 0, 0, 0)
        controls_row.setSpacing(6)

        self.btn_play_pause = QPushButton()
        self.btn_play_pause.setFixedSize(28, 28)
        self.btn_play_pause.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_play_pause.setToolTip("Phát / Tạm dừng")
        self.btn_play_pause.clicked.connect(self.toggle_play_pause)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 0)
        self.slider.setCursor(Qt.CursorShape.PointingHandCursor)
        self.slider.sliderPressed.connect(self._on_slider_pressed)
        self.slider.sliderMoved.connect(self._on_slider_moved)
        self.slider.sliderReleased.connect(self._on_slider_released)

        self.lbl_time = QLabel("00:00 / 00:00")
        self.lbl_time.setTextFormat(Qt.TextFormat.PlainText)
        t_font = QFont(self.font())
        t_font.setPixelSize(11)
        self.lbl_time.setFont(t_font)

        self.btn_mute = QPushButton()
        self.btn_mute.setFixedSize(26, 26)
        self.btn_mute.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_mute.setToolTip("Tắt / Bật tiếng")
        self.btn_mute.clicked.connect(self.toggle_mute)

        self.btn_close = QPushButton()
        self.btn_close.setFixedSize(26, 26)
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setToolTip("Đóng trình phát")
        self.btn_close.clicked.connect(self._on_close_clicked)

        controls_row.addWidget(self.btn_play_pause)
        controls_row.addWidget(self.slider, 1)
        controls_row.addWidget(self.lbl_time)
        controls_row.addWidget(self.btn_mute)
        controls_row.addWidget(self.btn_close)
        layout.addLayout(controls_row)

    def _init_player(self) -> None:
        self._player = QMediaPlayer(self)
        self._audio_output = QAudioOutput(self)
        self._player.setAudioOutput(self._audio_output)
        self._player.setVideoOutput(self.video_widget)

        self._player.playbackStateChanged.connect(self._on_playback_state_changed)
        self._player.positionChanged.connect(self._on_position_changed)
        self._player.durationChanged.connect(self._on_duration_changed)
        self._player.errorOccurred.connect(self._on_media_error)

    def load_and_play(self, file_path: str) -> None:
        """Nạp file video cục bộ và bắt đầu phát (tự tạm dừng video khác nếu đang chạy)."""
        if self._released:
            return
        prev = InlineVideoPlayerWidget._current_playing
        if prev is not None and prev is not self:
            prev._pause_quietly()
        self.lbl_error.setVisible(False)
        self.lbl_error.setText("")
        self._player.setSource(QUrl.fromLocalFile(os.path.abspath(file_path)))
        InlineVideoPlayerWidget._current_playing = self
        self._player.play()

    def _pause_quietly(self) -> None:
        if not self._released:
            try:
                self._player.pause()
            except Exception:
                pass

    def toggle_play_pause(self) -> None:
        if self._released:
            return
        if self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self._player.pause()
            return

        if self._duration_ms > 0 and self._player.position() >= self._duration_ms:
            self._player.setPosition(0)
        prev = InlineVideoPlayerWidget._current_playing
        if prev is not None and prev is not self:
            prev._pause_quietly()
        InlineVideoPlayerWidget._current_playing = self
        self._player.play()

    def toggle_mute(self) -> None:
        if self._released:
            return
        self._audio_output.setMuted(not self._audio_output.isMuted())
        self._sync_control_icons()

    def stop_and_release(self) -> None:
        """Dừng phát và giải phóng nguồn media để không khóa file trên Windows."""
        if self._released:
            return
        self._released = True
        if InlineVideoPlayerWidget._current_playing is self:
            InlineVideoPlayerWidget._current_playing = None
        try:
            self._player.stop()
        except Exception:
            pass
        try:
            self._player.setSource(QUrl())
        except Exception:
            pass
        try:
            self._player.setVideoOutput(None)
        except Exception:
            pass

    def _on_close_clicked(self) -> None:
        self.stop_and_release()
        self.closed.emit()

    def _on_playback_state_changed(self, state) -> None:
        if state == QMediaPlayer.PlaybackState.PlayingState:
            InlineVideoPlayerWidget._current_playing = self
        elif InlineVideoPlayerWidget._current_playing is self and state == QMediaPlayer.PlaybackState.StoppedState:
            InlineVideoPlayerWidget._current_playing = None
        self._sync_control_icons()

    def _on_position_changed(self, pos_ms: int) -> None:
        self._position_ms = max(0, int(pos_ms))
        if not self._is_seeking:
            self.slider.setValue(self._position_ms)
        self._sync_time_label()

    def _on_duration_changed(self, dur_ms: int) -> None:
        self._duration_ms = max(0, int(dur_ms))
        self.slider.setRange(0, self._duration_ms)
        self._sync_time_label()

    def _on_slider_pressed(self) -> None:
        self._is_seeking = True

    def _on_slider_moved(self, value: int) -> None:
        self._position_ms = max(0, int(value))
        self._sync_time_label()

    def _on_slider_released(self) -> None:
        self._is_seeking = False
        if not self._released:
            self._player.setPosition(self.slider.value())

    def _on_media_error(self, _err, _err_str: str = "") -> None:
        self.lbl_error.setText("Không thể phát video trong app — hãy dùng nút 'Mở file'.")
        self.lbl_error.setVisible(True)

    def _sync_time_label(self) -> None:
        self.lbl_time.setText(
            f"{format_duration_ms(self._position_ms)} / {format_duration_ms(self._duration_ms)}"
        )

    def _sync_control_icons(self) -> None:
        p = self._palette
        is_playing = (
            not self._released
            and self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
        )
        play_icon = "pause" if is_playing else "play"
        mute_icon = "volume_x" if self._audio_output.isMuted() else "volume"
        self.btn_play_pause.setIcon(get_icon(play_icon, p.accent, 13))
        self.btn_mute.setIcon(get_icon(mute_icon, p.text_secondary, 13))
        self.btn_close.setIcon(get_icon("x", p.text_secondary, 13))

    def apply_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        p = palette
        self.lbl_time.setStyleSheet(f"color: {p.text_muted}; background: transparent;")
        self.lbl_error.setStyleSheet(f"color: {p.error}; background: transparent;")
        ctrl_style = (
            f"QPushButton {{"
            f"  background-color: {p.bg_surface};"
            f"  border: 1px solid {p.border};"
            f"  border-radius: 7px;"
            f"  padding: 2px;"
            f"}}"
            f"QPushButton:hover {{"
            f"  background-color: {p.bg_hover};"
            f"  border-color: {p.border_strong};"
            f"}}"
        )
        self.btn_play_pause.setStyleSheet(ctrl_style)
        self.btn_mute.setStyleSheet(ctrl_style)
        self.btn_close.setStyleSheet(ctrl_style)
        self.slider.setStyleSheet(
            f"QSlider::groove:horizontal {{"
            f"  height: 4px; background: {p.border_strong}; border-radius: 2px;"
            f"}}"
            f"QSlider::sub-page:horizontal {{"
            f"  background: {p.accent}; border-radius: 2px;"
            f"}}"
            f"QSlider::handle:horizontal {{"
            f"  background: {p.accent}; width: 10px; height: 10px; margin: -3px 0; border-radius: 5px;"
            f"}}"
        )
        self._sync_control_icons()
