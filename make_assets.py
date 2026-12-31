"""Generate ThumbForge icon, favicons and app background image.

Outputs into .\\assets :
  icon.ico        multi-size application / installer icon
  icon.png        256x256 master
  favicon.ico     16/32/48 browser favicon
  favicon-32.png, favicon-180.png, favicon-512.png
  bg.png          1920x1080 app backdrop (dark forge, red glow)
Mark: red tile, white 16:9 thumbnail frame, bold T, yellow spark.
"""
from __future__ import annotations

import math
import os
import random
import struct
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import QApplication

APP_SIZES = (16, 24, 32, 48, 64, 128, 256)
FAV_SIZES = (16, 32, 48)


def render(size: int, simple: bool = False) -> QImage:
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.TextAntialiasing, True)
    s = size / 256.0

    # Red identity tile.
    tile = QPainterPath()
    tile.addRoundedRect(QRectF(6 * s, 6 * s, 244 * s, 244 * s), 58 * s, 58 * s)
    grad = QLinearGradient(0, 0, 256 * s, 256 * s)
    grad.setColorAt(0.0, QColor("#ff4d6d"))
    grad.setColorAt(0.5, QColor("#d6284a"))
    grad.setColorAt(1.0, QColor("#8f1028"))
    p.fillPath(tile, grad)
    p.setPen(QPen(QColor(255, 255, 255, 60), max(1.0, 4 * s)))
    p.setBrush(Qt.NoBrush)
    p.drawPath(tile)

    # Soft top gloss.
    gloss = QPainterPath()
    gloss.addRoundedRect(QRectF(26 * s, 18 * s, 204 * s, 96 * s), 44 * s, 44 * s)
    gg = QLinearGradient(0, 16 * s, 0, 116 * s)
    gg.setColorAt(0.0, QColor(255, 255, 255, 44))
    gg.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.fillPath(gloss, gg)

    # White 16:9 thumbnail frame.
    frame = QRectF(48 * s, 78 * s, 160 * s, 112 * s)
    p.setPen(QPen(QColor("#ffffff"), max(1.4, 12 * s), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(QColor(255, 255, 255, 26))
    p.drawRoundedRect(frame, 22 * s, 22 * s)

    # Bold T inside the frame, drawn as geometry so it never depends on fonts.
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#ffffff"))
    p.drawRoundedRect(QRectF(86 * s, 104 * s, 84 * s, 24 * s), 6 * s, 6 * s)   # top bar
    p.drawRoundedRect(QRectF(116 * s, 122 * s, 24 * s, 56 * s), 6 * s, 6 * s)   # stem

    # Yellow spark on the top-right corner of the frame.
    if not simple or size >= 32:
        cx, cy = 208 * s, 66 * s
        outer, inner = 34 * s, 13 * s
        pts = []
        for i in range(8):
            ang = math.radians(i * 45.0 - 90.0)
            rad = outer if i % 2 == 0 else inner
            pts.append(QPointF(cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        star = QPolygonF(pts)
        p.setPen(QPen(QColor("#8f1028"), max(0.8, 3 * s)))
        p.setBrush(QColor("#ffe14d"))
        p.drawPolygon(star)
    p.end()
    return img


_FAM = None


def _families() -> set[str]:
    global _FAM
    if _FAM is None:
        from PySide6.QtGui import QFontDatabase
        _FAM = set(QFontDatabase.families())
    return _FAM


def render_bg(width: int = 1920, height: int = 1080) -> QImage:
    img = QImage(width, height, QImage.Format_RGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)

    base = QLinearGradient(0, 0, width, height)
    base.setColorAt(0.0, QColor("#0b0a10"))
    base.setColorAt(0.45, QColor("#15101c"))
    base.setColorAt(1.0, QColor("#0c0a11"))
    p.fillRect(0, 0, width, height, base)

    # Red forge glows.
    glow = QRadialGradient(QPointF(width * 0.88, -height * 0.10), width * 0.55)
    glow.setColorAt(0.0, QColor(226, 58, 92, 128))
    glow.setColorAt(0.45, QColor(214, 40, 74, 48))
    glow.setColorAt(1.0, QColor(214, 40, 74, 0))
    p.fillRect(0, 0, width, height, glow)

    glow2 = QRadialGradient(QPointF(width * 0.06, height * 1.05), width * 0.48)
    glow2.setColorAt(0.0, QColor(214, 40, 74, 58))
    glow2.setColorAt(0.5, QColor(160, 24, 54, 22))
    glow2.setColorAt(1.0, QColor(214, 40, 74, 0))
    p.fillRect(0, 0, width, height, glow2)

    # Subtle diagonal hatch.
    p.save()
    p.translate(width / 2, height / 2)
    p.rotate(-24)
    p.setPen(QPen(QColor(255, 255, 255, 8), 1.2))
    for x in range(-int(width), int(width), 46):
        p.drawLine(int(x), -height, int(x), height)
    p.restore()

    # Sparse embers.
    rng = random.Random(20261231)
    for _ in range(90):
        x = rng.uniform(0, width)
        y = rng.uniform(0, height)
        r = rng.uniform(0.8, 2.8)
        alpha = rng.randint(18, 70)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 90, 110, alpha) if rng.random() < 0.7 else QColor(255, 214, 10, alpha))
        p.drawEllipse(QPointF(x, y), r, r)

    # Vignette.
    vig = QRadialGradient(QPointF(width / 2, height / 2), width * 0.72)
    vig.setColorAt(0.0, QColor(0, 0, 0, 0))
    vig.setColorAt(0.72, QColor(0, 0, 0, 24))
    vig.setColorAt(1.0, QColor(0, 0, 0, 120))
    p.fillRect(0, 0, width, height, vig)
    p.end()
    return img


def png_bytes(img: QImage) -> bytes:
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data())


def write_ico(path: str, sizes: tuple[int, ...], simple: bool = False) -> None:
    blobs = [png_bytes(render(size, simple=simple)) for size in sizes]
    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = b""
    for size, blob in zip(sizes, blobs):
        dim = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(blob), offset)
        offset += len(blob)
    with open(path, "wb") as handle:
        handle.write(header + entries + b"".join(blobs))


def main() -> int:
    _app = QApplication(sys.argv)
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(here, "assets")
    os.makedirs(out_dir, exist_ok=True)

    write_ico(os.path.join(out_dir, "icon.ico"), APP_SIZES)
    write_ico(os.path.join(out_dir, "favicon.ico"), FAV_SIZES, simple=True)
    with open(os.path.join(out_dir, "icon.png"), "wb") as fh:
        fh.write(png_bytes(render(256)))
    for size in (32, 180, 512):
        with open(os.path.join(out_dir, f"favicon-{size}.png"), "wb") as fh:
            fh.write(png_bytes(render(size)))
    with open(os.path.join(out_dir, "bg.png"), "wb") as fh:
        fh.write(png_bytes(render_bg()))
    for name in ("icon.ico", "icon.png", "favicon.ico", "favicon-32.png", "favicon-180.png", "favicon-512.png", "bg.png"):
        path = os.path.join(out_dir, name)
        print("wrote", os.path.relpath(path), os.path.getsize(path), "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
