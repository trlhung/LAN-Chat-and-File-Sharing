"""
scripts/generate_icon.py - Sinh file assets/app_icon.ico đa độ phân giải (16..256px)
đồng bộ với logo gradient chat bubble của ứng dụng, chỉ dùng PyQt6 + struct thuần.
"""

import os
import struct
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, Qt
from PyQt6.QtGui import QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QPen
from PyQt6.QtSvg import QSvgRenderer

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_ICO = os.path.join(PROJECT_ROOT, "assets", "app_icon.ico")

_MSG_CIRCLE_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
    'fill="none" stroke="#FFFFFF" stroke-width="2.2" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7'
    ' 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8'
    ' 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/>'
    "</svg>"
)


def _render_png_frame(size: int) -> bytes:
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)

    painter = QPainter(img)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    s = float(size)
    pad = max(1.0, s * 0.05)

    grad = QLinearGradient(pad, s - pad, s - pad, pad)
    grad.setColorAt(0.0, QColor("#00171F"))
    grad.setColorAt(0.32, QColor("#003459"))
    grad.setColorAt(0.68, QColor("#007EA7"))
    grad.setColorAt(0.94, QColor("#00A8E8"))
    grad.setColorAt(1.0, QColor("#B8F0FF"))

    border_w = max(1.0, s * 0.03)
    painter.setBrush(grad)
    painter.setPen(QPen(QColor("#E6F9FF"), border_w))
    painter.drawEllipse(QRectF(pad, pad, s - 2 * pad, s - 2 * pad))

    renderer = QSvgRenderer(QByteArray(_MSG_CIRCLE_SVG.encode("utf-8")))
    icon_box = s * 0.52
    offset = (s - icon_box) / 2.0
    renderer.render(painter, QRectF(offset, offset, icon_box, icon_box))
    painter.end()

    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data())


def build_ico(output_path: str = OUTPUT_ICO) -> str:
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    _ = app
    sizes = [16, 24, 32, 48, 64, 128, 256]
    frames = [(sz, _render_png_frame(sz)) for sz in sizes]

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    header = struct.pack("<HHH", 0, 1, len(frames))
    offset = 6 + 16 * len(frames)
    entries = []
    payloads = []

    for sz, png_bytes in frames:
        w_byte = 0 if sz >= 256 else sz
        h_byte = 0 if sz >= 256 else sz
        entries.append(
            struct.pack(
                "<BBBBHHII",
                w_byte,
                h_byte,
                0,
                0,
                1,
                32,
                len(png_bytes),
                offset,
            )
        )
        payloads.append(png_bytes)
        offset += len(png_bytes)

    with open(output_path, "wb") as f:
        f.write(header)
        for entry in entries:
            f.write(entry)
        for data in payloads:
            f.write(data)

    return output_path


if __name__ == "__main__":
    path = build_ico()
    print(f"Generated icon: {path}")
