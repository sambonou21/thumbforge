"""ThumbForge — générateur local de miniatures YouTube 1280x720.

PySide6 + QPainter, aucun service en ligne, aucune dépendance externe au runtime.
"""
from __future__ import annotations

import copy
import datetime
import os
import sys
import time
import uuid

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QColor, QFont, QIcon, QImage, QPainter, QPen, QPixmap,
)
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QColorDialog, QComboBox, QDialog, QFileDialog,
    QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMainWindow, QMessageBox, QPushButton, QScrollArea,
    QSizePolicy, QSpinBox, QToolButton, QVBoxLayout, QWidget,
)

import config
import doc as docmod
from doc import CANVAS_H, CANVAS_W, TEMPLATE_LABELS, TEMPLATE_ORDER, TEMPLATES

APP_NAME = "ThumbForge"
APP_VERSION = "1.0.0"
APP_TAGLINE = "Miniatures YouTube 1280×720 — 100 % local"
MIN_WINDOW_W = 1100
MIN_WINDOW_H = 640


def asset_path(name: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "assets", name)


CHROME_W = 16   # window frame borders (Windows 10/11)
CHROME_H = 39   # title bar + borders


def compute_window_size(avail_w: int, avail_h: int,
                        chrome_w: int = CHROME_W, chrome_h: int = CHROME_H) -> tuple[int, int]:
    """Initial client size: the whole window frame fits the available screen, never overflows."""
    w = min(1360, max(MIN_WINDOW_W, avail_w - 24 - chrome_w))
    h = min(800, max(MIN_WINDOW_H, avail_h - 24 - chrome_h))
    w = min(w, max(480, avail_w - chrome_w))
    h = min(h, max(360, avail_h - chrome_h))
    return w, h


STYLE = """
* { outline: none; }
QMainWindow, QDialog { background-color: #0e0c12; }
QWidget { color: #f2ecf0; font-family: 'Segoe UI'; font-size: 12px; }
QFrame#panel { background-color: rgba(16, 13, 21, 0.86); border: 1px solid rgba(226, 58, 92, 0.26); border-radius: 14px; }
QFrame#header { background-color: rgba(16, 13, 21, 0.88); border: 1px solid rgba(226, 58, 92, 0.30); border-radius: 14px; }
QLabel#appTitle { font-size: 19px; font-weight: 800; color: #ffffff; letter-spacing: -0.3px; }
QLabel#appTag { font-size: 11px; color: #b9a8b6; }
QLabel#section { font-size: 10px; font-weight: 800; color: #e2708a; letter-spacing: 1.4px; }
QLabel#status { color: #b9a8b6; font-size: 11px; }
QLabel#fieldLabel { color: #d9c9d5; font-size: 11px; }
QPushButton { background-color: rgba(255, 255, 255, 0.06); border: 1px solid rgba(255, 255, 255, 0.14); color: #f5eff3; border-radius: 9px; padding: 6px 11px; font-size: 12px; font-weight: 600; }
QPushButton:hover { border-color: #e23a5c; background-color: rgba(226, 58, 92, 0.20); }
QPushButton:pressed { background-color: rgba(226, 58, 92, 0.34); }
QPushButton:disabled { color: #7c6f7a; border-color: rgba(255, 255, 255, 0.06); }
QPushButton[kind="primary"] { background-color: #d6284a; border: 1px solid #ff6b86; color: #ffffff; font-weight: 800; }
QPushButton[kind="primary"]:hover { background-color: #e83c5e; }
QPushButton[kind="danger"] { border-color: rgba(226, 58, 92, 0.45); color: #ff8fa3; }
QPushButton[kind="small"] { padding: 4px 7px; font-size: 11px; }
QToolButton#tile { background-color: rgba(255, 255, 255, 0.045); border: 1px solid rgba(255, 255, 255, 0.10); border-radius: 10px; color: #eadfe6; font-size: 11px; font-weight: 600; padding: 4px 2px 5px 2px; }
QToolButton#tile:hover { border-color: #e23a5c; background-color: rgba(226, 58, 92, 0.16); }
QToolButton#tile:checked { border-color: #ff6b86; background-color: rgba(226, 58, 92, 0.26); color: #ffffff; }
QToolButton#faceTile { background-color: rgba(255, 255, 255, 0.045); border: 1px solid rgba(255, 255, 255, 0.10); border-radius: 10px; color: #eadfe6; font-size: 10px; padding: 4px; }
QToolButton#faceTile:hover { border-color: #e23a5c; }
QLineEdit, QSpinBox, QComboBox { background-color: rgba(10, 8, 14, 0.90); border: 1px solid rgba(255, 255, 255, 0.14); border-radius: 7px; padding: 4px 7px; color: #f5eff3; min-height: 22px; selection-background-color: #d6284a; }
QLineEdit:focus, QSpinBox:focus, QComboBox:focus { border-color: #e23a5c; }
QComboBox QAbstractItemView { background-color: #1a1520; color: #f5eff3; border: 1px solid #e23a5c; selection-background-color: #d6284a; }
QCheckBox { color: #d9c9d5; font-size: 11px; spacing: 6px; }
QListWidget { background-color: rgba(10, 8, 14, 0.72); border: 1px solid rgba(255, 255, 255, 0.10); border-radius: 9px; padding: 3px; }
QListWidget::item { padding: 5px 6px; border-radius: 6px; }
QListWidget::item:selected { background-color: rgba(226, 58, 92, 0.34); color: #ffffff; }
QListWidget::item:hover { background-color: rgba(226, 58, 92, 0.16); }
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QWidget#propsBody { background: transparent; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: rgba(226, 58, 92, 0.55); border-radius: 4px; min-height: 26px; }
QScrollBar::handle:vertical:hover { background: #e23a5c; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal { height: 0; }
"""


def _clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()


class Backdrop(QWidget):
    """Root widget: paints assets/bg.png cover-scaled behind all panels."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._src = QPixmap(asset_path("bg.png"))
        self._scaled: QPixmap | None = None
        self._scaled_for = QSize()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        r = self.rect()
        if not self._src.isNull():
            if self._scaled is None or self._scaled_for != r.size():
                self._scaled = self._src.scaled(r.size(), Qt.KeepAspectRatioByExpanding,
                                                Qt.SmoothTransformation)
                self._scaled_for = r.size()
            x = (r.width() - self._scaled.width()) // 2
            y = (r.height() - self._scaled.height()) // 2
            p.drawPixmap(x, y, self._scaled)
        else:
            p.fillRect(r, QColor("#0e0c12"))
        p.fillRect(r, QColor(8, 7, 12, 58))
        p.end()


class CanvasView(QWidget):
    """16:9 preview, click-to-select and drag-to-move layers."""

    layerSelected = Signal(int)
    layerMoved = Signal()

    def __init__(self, main_window, parent=None):
        super().__init__(parent)
        self.main = main_window
        self._pix: QPixmap | None = None
        self._drag_idx = -1
        self._drag_dx = 0.0
        self._drag_dy = 0.0
        self.setMouseTracking(True)
        self.setMinimumSize(320, 220)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def refresh(self) -> None:
        self._pix = QPixmap.fromImage(docmod.render_doc(self.main.doc))
        self.update()

    def canvas_rect(self) -> QRect:
        avail = self.rect().adjusted(12, 12, -12, -12)
        if avail.width() < 10 or avail.height() < 10:
            return QRect(0, 0, 1, 1)
        w = avail.width()
        h = int(round(w * CANVAS_H / float(CANVAS_W)))
        if h > avail.height():
            h = avail.height()
            w = int(round(h * CANVAS_W / float(CANVAS_H)))
        x = avail.left() + (avail.width() - w) // 2
        y = avail.top() + (avail.height() - h) // 2
        return QRect(x, y, w, h)

    def to_canvas(self, pos: QPoint) -> QPointF:
        cr = self.canvas_rect()
        if cr.width() <= 0 or cr.height() <= 0:
            return QPointF(0, 0)
        cx = (pos.x() - cr.left()) * CANVAS_W / float(cr.width())
        cy = (pos.y() - cr.top()) * CANVAS_H / float(cr.height())
        return QPointF(cx, cy)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        panel = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(10, 8, 14, 150))
        p.drawRoundedRect(panel, 14, 14)
        cr = self.canvas_rect()
        if self._pix is not None and not self._pix.isNull():
            p.drawPixmap(cr, self._pix, self._pix.rect())
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(226, 58, 92, 110), 1))
        p.drawRect(cr.adjusted(0, 0, -1, -1))

        sel = self.main.selected
        layers = self.main.doc.get("layers", [])
        if 0 <= sel < len(layers):
            scale = cr.width() / float(CANVAS_W)
            b = docmod.layer_bounds(layers[sel], pad=12)
            wr = QRectF(cr.left() + b.left() * scale, cr.top() + b.top() * scale,
                        b.width() * scale, b.height() * scale)
            pen = QPen(QColor("#ff6b86"), 2, Qt.DashLine)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(wr, 6, 6)
        p.end()

    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.LeftButton:
            return
        pt = self.to_canvas(event.position().toPoint())
        idx = docmod.hit_test(self.main.doc, pt.x(), pt.y())
        if idx != self.main.selected:
            self.layerSelected.emit(idx)
        if idx >= 0:
            layer = self.main.doc["layers"][idx]
            self._drag_idx = idx
            self._drag_dx = float(layer.get("x", 640)) - pt.x()
            self._drag_dy = float(layer.get("y", 360)) - pt.y()
            self.setCursor(Qt.ClosedHandCursor)
        self.update()

    def mouseMoveEvent(self, event) -> None:
        pos = event.position().toPoint()
        if self._drag_idx >= 0:
            layers = self.main.doc.get("layers", [])
            if 0 <= self._drag_idx < len(layers):
                layer = layers[self._drag_idx]
                pt = self.to_canvas(pos)
                layer["x"] = int(round(pt.x() + self._drag_dx))
                layer["y"] = int(round(pt.y() + self._drag_dy))
                self.main.on_layer_dragged()
            return
        over = docmod.hit_test(self.main.doc, *self._pt_xy(pos)) >= 0
        self.setCursor(Qt.OpenHandCursor if over else Qt.ArrowCursor)

    def _pt_xy(self, pos: QPoint) -> tuple[float, float]:
        pt = self.to_canvas(pos)
        return pt.x(), pt.y()

    def mouseReleaseEvent(self, event) -> None:
        if self._drag_idx >= 0:
            self._drag_idx = -1
            self.setCursor(Qt.OpenHandCursor)
            self.main.on_layer_dragged(final=True)


class FaceBankDialog(QDialog):
    """Local face bank: import photos, optional plain-background cutout, pick one."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Banque de visages")
        self.setMinimumSize(640, 480)
        self.resize(700, 520)
        self.chosen_path = ""

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 14)
        lay.setSpacing(10)

        head = QLabel("Banque de visages — stockée localement dans %APPDATA%\\ThumbForge\\faces")
        head.setObjectName("fieldLabel")
        lay.addWidget(head)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setContentsMargins(4, 4, 4, 4)
        self.grid.setSpacing(10)
        self.grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.scroll.setWidget(self.grid_host)
        lay.addWidget(self.scroll, 1)

        self.empty_lbl = QLabel("Aucun visage pour l'instant. Importe une photo (PNG, JPG, WebP) — le fond uni peut être détouré automatiquement.")
        self.empty_lbl.setWordWrap(True)
        self.empty_lbl.setObjectName("status")
        lay.addWidget(self.empty_lbl)

        row = QHBoxLayout()
        row.setSpacing(8)
        self.cut_check = QCheckBox("Détourer le fond uni à l'import")
        row.addWidget(self.cut_check)
        row.addStretch(1)
        imp = QPushButton("Importer une photo…")
        imp.setProperty("kind", "primary")
        imp.clicked.connect(self.import_photo)
        row.addWidget(imp)
        close = QPushButton("Fermer")
        close.clicked.connect(self.reject)
        row.addWidget(close)
        lay.addLayout(row)
        self.reload()

    def _face_files(self) -> list[str]:
        folder = config.faces_dir()
        files = []
        for name in sorted(os.listdir(folder), key=str.lower):
            if name.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                files.append(os.path.join(folder, name))
        # Hide the un-cut original when a _cut version exists for the same stem.
        stems_cut = {os.path.splitext(os.path.basename(f))[0][:-4].lower()
                     for f in files if os.path.basename(f).lower().endswith("_cut.png")}
        out = []
        for f in files:
            base = os.path.splitext(os.path.basename(f))[0].lower()
            if base in stems_cut and not base.endswith("_cut"):
                continue
            out.append(f)
        return out

    def reload(self) -> None:
        _clear_layout(self.grid)
        files = self._face_files()
        self.empty_lbl.setVisible(not files)
        cols = 4
        for i, path in enumerate(files):
            btn = QToolButton()
            btn.setObjectName("faceTile")
            btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            btn.setIconSize(QSize(110, 110))
            btn.setFixedSize(126, 146)
            pix = QPixmap(path)
            if not pix.isNull():
                thumb = pix.scaled(110, 110, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                canvas = QPixmap(110, 110)
                canvas.fill(Qt.transparent)
                tp = QPainter(canvas)
                tp.drawPixmap((110 - thumb.width()) // 2, (110 - thumb.height()) // 2, thumb)
                tp.end()
                btn.setIcon(QIcon(canvas))
            name = os.path.splitext(os.path.basename(path))[0]
            btn.setText(name if len(name) <= 15 else name[:13] + "…")
            btn.setToolTip(path)
            btn.clicked.connect(lambda _=False, p=path: self._choose(p))
            self.grid.addWidget(btn, i // cols, i % cols)

    def _choose(self, path: str) -> None:
        self.chosen_path = path
        self.accept()

    def import_photo(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Importer une photo", os.path.expanduser("~"),
            "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:
            return
        ext = os.path.splitext(path)[1].lower() or ".png"
        prefix = "face_" + uuid.uuid4().hex[:8]
        dst = os.path.join(config.faces_dir(), prefix + ext)
        try:
            with open(path, "rb") as src_fh, open(dst, "wb") as dst_fh:
                dst_fh.write(src_fh.read())
        except OSError as exc:
            QMessageBox.warning(self, APP_NAME, "Impossible d'importer l'image :\n" + str(exc))
            return
        if self.cut_check.isChecked():
            cut_path = os.path.join(config.faces_dir(), prefix + "_cut.png")
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                QApplication.processEvents()
                ok = docmod.cutout_plain_background(dst, cut_path)
            finally:
                QApplication.restoreOverrideCursor()
            if not ok:
                QMessageBox.warning(self, APP_NAME, "Le détourage a échoué, l'image originale est conservée.")
        self.reload()


class ABDialog(QDialog):
    """A/B comparison: capture current thumbnail into slot A or B, compare, export."""

    def __init__(self, main_window, parent=None):
        super().__init__(parent)
        self.main = main_window
        self.setWindowTitle("Comparaison A/B")
        self.setMinimumSize(880, 470)
        self.resize(940, 486)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 14)
        lay.setSpacing(12)
        head = QLabel("Compare deux variantes de la même miniature, puis exporte la gagnante.")
        head.setObjectName("fieldLabel")
        head.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        lay.addWidget(head)

        slots = QHBoxLayout()
        slots.setSpacing(14)
        self.previews: dict[str, QLabel] = {}
        self.info: dict[str, QLabel] = {}
        for key, title in (("a", "Variante A"), ("b", "Variante B")):
            card = QFrame()
            card.setObjectName("panel")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(12, 10, 12, 12)
            cl.setSpacing(8)
            t = QLabel(title)
            t.setObjectName("appTitle")
            t.setStyleSheet("font-size: 15px;")
            cl.addWidget(t)
            prev = QLabel("—")
            prev.setAlignment(Qt.AlignCenter)
            prev.setFixedSize(418, 235)
            prev.setStyleSheet("background-color: rgba(8,7,12,0.75); border: 1px solid rgba(255,255,255,0.10); border-radius: 10px; color: #8d7f8b;")
            cl.addWidget(prev)
            self.previews[key] = prev
            info = QLabel("Aucune capture")
            info.setObjectName("status")
            cl.addWidget(info)
            self.info[key] = info

            row = QHBoxLayout()
            row.setSpacing(6)
            cap = QPushButton("Capturer la miniature actuelle")
            cap.setProperty("kind", "small")
            cap.clicked.connect(lambda _=False, k=key: self.capture(k))
            row.addWidget(cap)
            load = QPushButton("Charger")
            load.setProperty("kind", "small")
            load.clicked.connect(lambda _=False, k=key: self.load_slot(k))
            row.addWidget(load)
            exp = QPushButton("Exporter PNG")
            exp.setProperty("kind", "small")
            exp.clicked.connect(lambda _=False, k=key: self.export_slot(k))
            row.addWidget(exp)
            cl.addLayout(row)
            slots.addWidget(card, 1)
        lay.addLayout(slots)
        lay.addStretch(1)

        foot = QHBoxLayout()
        both = QPushButton("Exporter A et B")
        both.setProperty("kind", "primary")
        both.clicked.connect(self.export_both)
        foot.addWidget(both)
        foot.addStretch(1)
        close = QPushButton("Fermer")
        close.clicked.connect(self.accept)
        foot.addWidget(close)
        lay.addLayout(foot)
        self.refresh()

    def capture(self, key: str) -> None:
        snap = copy.deepcopy(self.main.doc)
        if key == "a":
            self.main.slot_a = snap
        else:
            self.main.slot_b = snap
        self.main.modified = True
        self.refresh()

    def load_slot(self, key: str) -> None:
        snap = self.main.slot_a if key == "a" else self.main.slot_b
        if not snap:
            return
        self.main.doc = copy.deepcopy(snap)
        self.main.selected = -1
        self.main.modified = True
        self.main.refresh_all()
        self.accept()

    def export_slot(self, key: str) -> None:
        snap = self.main.slot_a if key == "a" else self.main.slot_b
        if snap:
            self.main.export_doc_to(snap, "png", suggested=f"miniature_{key.upper()}.png")

    def export_both(self) -> None:
        if not self.main.slot_a and not self.main.slot_b:
            return
        self.main.export_both_slots()

    def refresh(self) -> None:
        for key, snap in (("a", self.main.slot_a), ("b", self.main.slot_b)):
            prev = self.previews[key]
            if not snap:
                prev.setPixmap(QPixmap())
                prev.setText("—")
                self.info[key].setText("Aucune capture")
                continue
            pix = docmod.render_pixmap(snap).scaled(414, 231, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            prev.setPixmap(pix)
            layers = len(snap.get("layers", []))
            self.info[key].setText(f"Template {docmod.template_label(snap.get('template', ''))} · {layers} calques")


class SettingsDialog(QDialog):
    def __init__(self, main_window, parent=None):
        super().__init__(parent)
        self.main = main_window
        self.setWindowTitle("Paramètres — ThumbForge")
        self.setMinimumWidth(520)
        self.cfg = copy.deepcopy(main_window.cfg)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 18, 18, 16)
        lay.setSpacing(12)

        head = QLabel(f"ThumbForge {APP_VERSION} — {APP_TAGLINE}")
        head.setObjectName("appTitle")
        head.setStyleSheet("font-size: 15px;")
        lay.addWidget(head)

        out_lbl = QLabel("Dossier d'export par défaut")
        out_lbl.setObjectName("section")
        lay.addWidget(out_lbl)
        row = QHBoxLayout()
        self.out_edit = QLineEdit(str(self.cfg.get("output_dir", "")))
        row.addWidget(self.out_edit, 1)
        browse = QPushButton("Parcourir…")
        browse.clicked.connect(self.pick_dir)
        row.addWidget(browse)
        lay.addLayout(row)

        qrow = QHBoxLayout()
        qlbl = QLabel("Qualité JPEG")
        qlbl.setObjectName("fieldLabel")
        qrow.addWidget(qlbl)
        self.q_spin = QSpinBox()
        self.q_spin.setRange(60, 100)
        self.q_spin.setValue(int(self.cfg.get("jpg_quality", 92)))
        self.q_spin.setFixedWidth(80)
        qrow.addWidget(self.q_spin)
        qrow.addStretch(1)
        open_out = QPushButton("Ouvrir le dossier d'export")
        open_out.setProperty("kind", "small")
        open_out.clicked.connect(lambda: self._open_dir(self.main.cfg.get("output_dir", "")))
        qrow.addWidget(open_out)
        open_faces = QPushButton("Ouvrir la banque de visages")
        open_faces.setProperty("kind", "small")
        open_faces.clicked.connect(lambda: self._open_dir(config.faces_dir()))
        qrow.addWidget(open_faces)
        lay.addLayout(qrow)

        hist_lbl = QLabel("HISTORIQUE DES EXPORTS")
        hist_lbl.setObjectName("section")
        lay.addWidget(hist_lbl)
        self.hist = QListWidget()
        self.hist.setMinimumHeight(180)
        for entry in self.main.cfg.get("history", [])[:40]:
            stamp = entry.get("finished_at", 0)
            try:
                date_txt = datetime.datetime.fromtimestamp(float(stamp)).strftime("%d/%m/%Y %H:%M")
            except (TypeError, ValueError, OSError):
                date_txt = "—"
            self.hist.addItem(f"{date_txt}  ·  {entry.get('kind', 'PNG')}  ·  {os.path.basename(str(entry.get('path', '')))}")
            self.hist.item(self.hist.count() - 1).setToolTip(str(entry.get("path", "")))
        if not self.hist.count():
            self.hist.addItem("Aucun export pour l'instant.")
        lay.addWidget(self.hist)

        foot = QHBoxLayout()
        foot.addStretch(1)
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(self.reject)
        foot.addWidget(cancel)
        save = QPushButton("Enregistrer")
        save.setProperty("kind", "primary")
        save.clicked.connect(self.accept)
        foot.addWidget(save)
        lay.addLayout(foot)

    def _open_dir(self, path: str) -> None:
        try:
            os.makedirs(path, exist_ok=True)
            os.startfile(path)  # type: ignore[attr-defined]
        except OSError:
            pass

    def pick_dir(self) -> None:
        start = self.out_edit.text().strip() or os.path.expanduser("~")
        chosen = QFileDialog.getExistingDirectory(self, "Dossier d'export par défaut", start)
        if chosen:
            self.out_edit.setText(chosen)

    def result_values(self) -> dict:
        out = dict(self.cfg)
        out["output_dir"] = self.out_edit.text().strip() or config.default_output_dir()
        out["jpg_quality"] = int(self.q_spin.value())
        return out


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.cfg = config.load()
        self.doc = docmod.new_doc("gaming")
        self.selected = -1
        self.project_path = ""
        self.modified = False
        self.slot_a: dict | None = None
        self.slot_b: dict | None = None
        self._loading = False
        self._x_spin: QSpinBox | None = None
        self._y_spin: QSpinBox | None = None
        self._w_spin: QSpinBox | None = None
        self._h_spin: QSpinBox | None = None
        self._template_buttons: dict[str, QToolButton] = {}

        self.setWindowTitle(f"{APP_NAME} {APP_VERSION} — Miniatures YouTube 1280×720")
        self.setWindowIcon(QIcon(asset_path("icon.png")))
        self.setMinimumSize(MIN_WINDOW_W, MIN_WINDOW_H)

        self._build_ui()
        self._apply_initial_geometry()
        self.refresh_all()

    # ------------------------------------------------------------------ UI
    def _apply_initial_geometry(self) -> None:
        app = QApplication.instance()
        screen = app.primaryScreen() if app else None
        if screen is not None:
            avail = screen.availableGeometry()
            self.setMinimumSize(min(MIN_WINDOW_W, max(480, avail.width() - CHROME_W)),
                                min(MIN_WINDOW_H, max(360, avail.height() - CHROME_H)))
            w, h = compute_window_size(avail.width(), avail.height())
            self.resize(w, h)
            self.move(avail.left() + max(0, (avail.width() - (w + CHROME_W)) // 2),
                      avail.top() + max(0, (avail.height() - (h + CHROME_H)) // 2))
        else:
            self.resize(1326, 665)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not getattr(self, "_fitted", False):
            self._fitted = True
            self._ensure_frame_fits()

    def _ensure_frame_fits(self) -> None:
        """Safety net: after the frame exists, shrink/move if it would overflow the screen."""
        app = QApplication.instance()
        screen = app.primaryScreen() if app else None
        if screen is None:
            return
        avail = screen.availableGeometry()
        fg = self.frameGeometry()
        ex_w = max(0, fg.width() - self.width())
        ex_h = max(0, fg.height() - self.height())
        max_w = avail.width() - ex_w
        max_h = avail.height() - ex_h
        nw = min(self.width(), max_w)
        nh = min(self.height(), max_h)
        if nw != self.width() or nh != self.height():
            self.resize(nw, nh)
        fg = self.frameGeometry()
        x = avail.left() + max(0, (avail.width() - fg.width()) // 2)
        y = avail.top() + max(0, (avail.height() - fg.height()) // 2)
        self.move(x, y)

    def _build_ui(self) -> None:
        root = Backdrop()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(12, 10, 12, 6)
        outer.setSpacing(9)

        # ---- Header -----------------------------------------------------
        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(58)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(12, 6, 10, 6)
        hl.setSpacing(8)

        logo = QLabel()
        logo_pix = QPixmap(asset_path("icon.png"))
        if not logo_pix.isNull():
            logo.setPixmap(logo_pix.scaled(38, 38, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        hl.addWidget(logo)
        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        title = QLabel("ThumbForge")
        title.setObjectName("appTitle")
        tag = QLabel(APP_TAGLINE)
        tag.setObjectName("appTag")
        title_col.addWidget(title)
        title_col.addWidget(tag)
        hl.addLayout(title_col)
        hl.addStretch(1)

        def hbtn(text: str, slot, kind: str = "") -> QPushButton:
            b = QPushButton(text)
            if kind:
                b.setProperty("kind", kind)
            b.setFixedHeight(32)
            b.clicked.connect(slot)
            hl.addWidget(b)
            return b

        hbtn("Nouveau", self.action_reset_template)
        hbtn("Ouvrir", self.action_open_project)
        hbtn("Enregistrer", self.action_save_project)
        hbtn("Exporter PNG", lambda: self.export_doc_to(self.doc, "png"), "primary")
        hbtn("JPG", lambda: self.export_doc_to(self.doc, "jpg"))
        hbtn("Copier", self.action_copy)
        hbtn("A/B", self.open_ab_dialog)
        hbtn("Paramètres", self.open_settings)
        outer.addWidget(header)

        # ---- Body -------------------------------------------------------
        body = QHBoxLayout()
        body.setSpacing(10)
        outer.addLayout(body, 1)

        # Left: templates
        left = QFrame()
        left.setObjectName("panel")
        left.setFixedWidth(236)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(10, 10, 8, 10)
        ll.setSpacing(8)
        t_lbl = QLabel("TEMPLATES")
        t_lbl.setObjectName("section")
        ll.addWidget(t_lbl)
        t_scroll = QScrollArea()
        t_scroll.setWidgetResizable(True)
        t_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        t_host = QWidget()
        t_grid = QGridLayout(t_host)
        t_grid.setContentsMargins(0, 0, 4, 0)
        t_grid.setSpacing(8)
        t_grid.setAlignment(Qt.AlignTop)
        for i, key in enumerate(TEMPLATE_ORDER):
            preview = docmod.render_pixmap(docmod.new_doc(key)).scaled(
                192, 108, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            btn = QToolButton()
            btn.setObjectName("tile")
            btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            btn.setIcon(QIcon(preview))
            btn.setIconSize(QSize(96, 54))
            btn.setText(TEMPLATE_LABELS.get(key, key))
            btn.setFixedSize(100, 84)
            btn.setCheckable(True)
            btn.clicked.connect(lambda _=False, k=key: self.load_template(k))
            self._template_buttons[key] = btn
            t_grid.addWidget(btn, i // 2, i % 2)
        t_scroll.setWidget(t_host)
        ll.addWidget(t_scroll, 1)
        body.addWidget(left)

        # Center: canvas
        center = QFrame()
        center.setObjectName("panel")
        cl = QVBoxLayout(center)
        cl.setContentsMargins(4, 4, 4, 4)
        self.canvas = CanvasView(self)
        self.canvas.layerSelected.connect(self.select_layer)
        self.canvas.layerMoved.connect(self.on_layer_dragged)
        cl.addWidget(self.canvas)
        body.addWidget(center, 1)

        # Right: layers + properties
        right = QFrame()
        right.setObjectName("panel")
        right.setFixedWidth(300)
        rl = QVBoxLayout(right)
        rl.setContentsMargins(10, 10, 8, 8)
        rl.setSpacing(7)

        l_lbl = QLabel("CALQUES")
        l_lbl.setObjectName("section")
        rl.addWidget(l_lbl)
        self.layer_list = QListWidget()
        self.layer_list.setFixedHeight(142)
        self.layer_list.currentRowChanged.connect(self._on_list_row)
        self.layer_list.itemChanged.connect(self._on_list_check)
        rl.addWidget(self.layer_list)

        add_grid = QGridLayout()
        add_grid.setSpacing(6)
        for i, (text, slot) in enumerate((
            ("+ Texte", self.add_text_layer), ("+ Image", self.add_image_layer),
            ("+ Visage", self.add_face_layer), ("+ Forme", self.add_shape_layer),
        )):
            b = QPushButton(text)
            b.setFixedHeight(27)
            b.clicked.connect(slot)
            add_grid.addWidget(b, i // 2, i % 2)
        rl.addLayout(add_grid)

        ops = QHBoxLayout()
        ops.setSpacing(5)
        for text, slot, kind in (
            ("Dupliquer", self.duplicate_layer, "small"),
            ("Supprimer", self.delete_layer, "small"),
            ("↑", lambda: self.move_layer(-1), "small"),
            ("↓", lambda: self.move_layer(1), "small"),
        ):
            b = QPushButton(text)
            b.setProperty("kind", kind)
            b.clicked.connect(slot)
            ops.addWidget(b)
        rl.addLayout(ops)

        p_lbl = QLabel("PROPRIÉTÉS")
        p_lbl.setObjectName("section")
        rl.addWidget(p_lbl)
        self.props_scroll = QScrollArea()
        self.props_scroll.setWidgetResizable(True)
        self.props_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.props_body = QWidget()
        self.props_body.setObjectName("propsBody")
        self.props_layout = QVBoxLayout(self.props_body)
        self.props_layout.setContentsMargins(0, 0, 4, 6)
        self.props_layout.setSpacing(6)
        self.props_scroll.setWidget(self.props_body)
        rl.addWidget(self.props_scroll, 1)
        body.addWidget(right)

        # ---- Footer -----------------------------------------------------
        foot = QHBoxLayout()
        foot.setContentsMargins(4, 0, 4, 0)
        self.status_left = QLabel("")
        self.status_left.setObjectName("status")
        self.status_right = QLabel("")
        self.status_right.setObjectName("status")
        self.status_right.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        foot.addWidget(self.status_left)
        foot.addStretch(1)
        foot.addWidget(self.status_right)
        outer.addLayout(foot)

    # ------------------------------------------------------------- refresh
    def refresh_all(self) -> None:
        self._refresh_template_checks()
        self._refresh_layers()
        self._refresh_props()
        self.canvas.refresh()
        self._update_status()
        self._update_title()

    def _refresh_template_checks(self) -> None:
        key = self.doc.get("template", "")
        for k, btn in self._template_buttons.items():
            btn.setChecked(k == key)

    def _update_title(self) -> None:
        star = " *" if self.modified else ""
        self.setWindowTitle(f"{APP_NAME} {APP_VERSION} — Miniatures YouTube 1280×720{star}")

    def _update_status(self) -> None:
        tpl = docmod.template_label(self.doc.get("template", ""))
        n = len(self.doc.get("layers", []))
        a = "A ✓" if self.slot_a else "A —"
        b = "B ✓" if self.slot_b else "B —"
        self.status_left.setText(f"Template : {tpl}   ·   Canvas 1280 × 720 (16:9)   ·   {n} calques   ·   A/B : {a}  {b}")
        out = self.cfg.get("output_dir", "")
        self.status_right.setText(f"Sortie : {out}")

    def refresh_canvas_only(self) -> None:
        self.canvas.refresh()
        self._update_status()

    # --------------------------------------------------------------- layers
    @staticmethod
    def _layer_label(layer: dict) -> str:
        name = str(layer.get("name", "Calque"))
        if layer.get("type") == "text":
            txt = str(layer.get("text", "")).strip()
            if txt:
                return f"{name} — {txt[:22]}{'…' if len(txt) > 22 else ''}"
        return name

    def _refresh_layers(self) -> None:
        self._loading = True
        self.layer_list.clear()
        for layer in self.doc.get("layers", []):
            item = QListWidgetItem(self._layer_label(layer))
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsSelectable | Qt.ItemIsEnabled)
            item.setCheckState(Qt.Checked if layer.get("visible", True) else Qt.Unchecked)
            self.layer_list.addItem(item)
        if 0 <= self.selected < self.layer_list.count():
            self.layer_list.setCurrentRow(self.selected)
        self._loading = False

    def _refresh_layer_item(self, idx: int) -> None:
        if not (0 <= idx < self.layer_list.count()):
            return
        layers = self.doc.get("layers", [])
        if not (0 <= idx < len(layers)):
            return
        self._loading = True
        item = self.layer_list.item(idx)
        item.setText(self._layer_label(layers[idx]))
        item.setCheckState(Qt.Checked if layers[idx].get("visible", True) else Qt.Unchecked)
        self._loading = False

    def _on_list_row(self, row: int) -> None:
        if self._loading:
            return
        if row != self.selected:
            self.selected = row if row >= 0 else -1
            self._refresh_props()
            self.canvas.update()
            self._update_status()

    def _on_list_check(self, item: QListWidgetItem) -> None:
        if self._loading:
            return
        row = self.layer_list.row(item)
        layers = self.doc.get("layers", [])
        if 0 <= row < len(layers):
            layers[row]["visible"] = item.checkState() == Qt.Checked
            self.modified = True
            self.canvas.refresh()
            self._update_title()

    def select_layer(self, idx: int) -> None:
        if idx < -1 or idx >= len(self.doc.get("layers", [])):
            idx = -1
        self.selected = idx
        self._loading = True
        if idx >= 0:
            self.layer_list.setCurrentRow(idx)
        else:
            self.layer_list.clearSelection()
            self.layer_list.setCurrentRow(-1)
        self._loading = False
        self._refresh_props()
        self.canvas.update()
        self._update_status()

    def _selected_layer(self) -> dict | None:
        layers = self.doc.get("layers", [])
        if 0 <= self.selected < len(layers):
            return layers[self.selected]
        return None

    def _push_new_layer(self, layer: dict) -> None:
        self.doc.setdefault("layers", []).append(layer)
        self.selected = len(self.doc["layers"]) - 1
        self.modified = True
        self._refresh_layers()
        self._refresh_props()
        self.refresh_canvas_only()
        self._update_title()
        self._refresh_layer_item(self.selected)

    def add_text_layer(self) -> None:
        self._push_new_layer(docmod.new_text_layer(640, 360, "TEXTE ICI"))

    def add_shape_layer(self) -> None:
        self._push_new_layer(docmod.new_shape_layer(640, 360))

    def add_image_layer(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Ajouter une image", os.path.expanduser("~"),
            "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:
            return
        layer = docmod.new_image_layer(path, 640, 360, max_side=520)
        if layer is None:
            QMessageBox.warning(self, APP_NAME, "Image illisible :\n" + path)
            return
        self._push_new_layer(layer)

    def add_face_layer(self) -> None:
        dlg = FaceBankDialog(self)
        if dlg.exec() != QDialog.Accepted or not dlg.chosen_path:
            return
        layer = docmod.new_image_layer(dlg.chosen_path, 640, 360, max_side=480)
        if layer is None:
            QMessageBox.warning(self, APP_NAME, "Image illisible :\n" + dlg.chosen_path)
            return
        layer["type"] = "face"
        layer["name"] = "Visage"
        layer["path"] = dlg.chosen_path
        self._push_new_layer(layer)

    def duplicate_layer(self) -> None:
        layer = self._selected_layer()
        if layer is None:
            return
        clone = copy.deepcopy(layer)
        clone["name"] = str(clone.get("name", "Calque")) + " copie"
        clone["x"] = int(clone.get("x", 640)) + 24
        clone["y"] = int(clone.get("y", 360)) + 24
        self.doc["layers"].insert(self.selected + 1, clone)
        self.selected += 1
        self.modified = True
        self._refresh_layers()
        self._refresh_props()
        self.refresh_canvas_only()
        self._update_title()

    def delete_layer(self) -> None:
        layer = self._selected_layer()
        if layer is None:
            return
        self.doc["layers"].pop(self.selected)
        self.selected = min(self.selected, len(self.doc["layers"]) - 1)
        self.modified = True
        self._refresh_layers()
        self._refresh_props()
        self.refresh_canvas_only()
        self._update_title()

    def move_layer(self, delta: int) -> None:
        layers = self.doc.get("layers", [])
        if not (0 <= self.selected < len(layers)):
            return
        target = self.selected + delta
        if not (0 <= target < len(layers)):
            return
        layers[self.selected], layers[target] = layers[target], layers[self.selected]
        self.selected = target
        self.modified = True
        self._refresh_layers()
        self.refresh_canvas_only()
        self._update_title()

    # ----------------------------------------------------------- properties
    def _refresh_props(self) -> None:
        self._x_spin = None
        self._y_spin = None
        self._w_spin = None
        self._h_spin = None
        _clear_layout(self.props_layout)
        layer = self._selected_layer()
        if layer is None:
            hint = QLabel("Sélectionne un calque dans la liste ou clique directement sur la miniature pour le modifier.")
            hint.setWordWrap(True)
            hint.setObjectName("status")
            self.props_layout.addWidget(hint)
            self.props_layout.addStretch(1)
            return

        kind = layer.get("type")

        def row(label: str, widget: QWidget) -> None:
            r = QHBoxLayout()
            r.setSpacing(6)
            lbl = QLabel(label)
            lbl.setObjectName("fieldLabel")
            lbl.setFixedWidth(84)
            r.addWidget(lbl)
            r.addWidget(widget, 1)
            self.props_layout.addLayout(r)

        def spin(lo: int, hi: int, value, setter, step: int = 1) -> QSpinBox:
            sp = QSpinBox()
            sp.setRange(lo, hi)
            sp.setSingleStep(step)
            sp.setValue(int(round(float(value))))
            sp.valueChanged.connect(setter)
            return sp

        def color_button(current: str, setter) -> QPushButton:
            btn = QPushButton(current.upper())
            btn.setFixedHeight(26)
            btn.setStyleSheet(
                f"QPushButton {{ background-color: {current}; border: 1px solid rgba(255,255,255,0.35);"
                f" color: {'#111111' if _is_light(current) else '#ffffff'}; font-weight: 700; font-size: 11px; }}")
            def pick() -> None:
                chosen = QColorDialog.getColor(QColor(current), self, "Choisir une couleur")
                if chosen.isValid():
                    setter(chosen.name())
            btn.clicked.connect(pick)
            return btn

        # Common rows
        self._x_spin = spin(-800, 2000, layer.get("x", 640), lambda v: self._set_prop(layer, "x", v))
        self._y_spin = spin(-800, 2000, layer.get("y", 360), lambda v: self._set_prop(layer, "y", v))
        row("X (centre)", self._x_spin)
        row("Y (centre)", self._y_spin)
        row("Rotation", spin(-180, 180, layer.get("rotation", 0), lambda v: self._set_prop(layer, "rotation", v)))
        row("Opacité %", spin(0, 100, layer.get("opacity", 100), lambda v: self._set_prop(layer, "opacity", v)))

        if kind == "text":
            edit = QLineEdit(str(layer.get("text", "")))
            edit.setPlaceholderText("Ton texte…")
            edit.textEdited.connect(lambda v: self._set_prop(layer, "text", v, refresh_props=False))
            row("Texte", edit)

            combo = QComboBox()
            fonts = docmod.available_fonts()
            current_font = str(layer.get("font", "Segoe UI Black"))
            if current_font not in fonts:
                fonts = [current_font] + fonts
            combo.addItems(fonts)
            combo.setCurrentText(current_font)
            combo.currentTextChanged.connect(lambda v: self._set_prop(layer, "font", v))
            row("Police", combo)

            row("Taille", spin(14, 280, layer.get("size", 96), lambda v: self._set_prop(layer, "size", v)))
            row("Couleur", color_button(str(layer.get("color", "#ffffff")),
                                       lambda c: self._set_prop(layer, "color", c, refresh_props=True)))
            row("Contour", color_button(str(layer.get("stroke", "#000000")),
                                        lambda c: self._set_prop(layer, "stroke", c, refresh_props=True)))
            row("Épaisseur", spin(0, 30, layer.get("stroke_w", 0), lambda v: self._set_prop(layer, "stroke_w", v)))
            shadow = QCheckBox("Ombre portée")
            shadow.setChecked(bool(layer.get("shadow", True)))
            shadow.toggled.connect(lambda v: self._set_prop(layer, "shadow", v))
            self.props_layout.addWidget(shadow)

        elif kind == "shape":
            form = QComboBox()
            labels = [("round", "Arrondi"), ("rect", "Rectangle"), ("ellipse", "Ellipse")]
            for key, label in labels:
                form.addItem(label, key)
            cur = str(layer.get("shape", "round"))
            idx = next((i for i, (k, _) in enumerate(labels) if k == cur), 0)
            form.setCurrentIndex(idx)
            form.currentIndexChanged.connect(
                lambda i: self._set_prop(layer, "shape", form.itemData(i)))
            row("Forme", form)
            row("Largeur", spin(10, 3000, layer.get("w", 200), lambda v: self._set_prop(layer, "w", v), 10))
            row("Hauteur", spin(10, 3000, layer.get("h", 100), lambda v: self._set_prop(layer, "h", v), 10))
            row("Rayon", spin(0, 400, layer.get("radius", 24), lambda v: self._set_prop(layer, "radius", v)))
            row("Couleur", color_button(str(layer.get("color", "#d6284a")),
                                        lambda c: self._set_prop(layer, "color", c, refresh_props=True)))

        elif kind in ("image", "face"):
            state = {"lock": True, "w": int(layer.get("w", 300)), "h": int(layer.get("h", 300))}

            def set_w(v: int) -> None:
                v = max(10, v)
                layer["w"] = v
                if state["lock"] and state["w"] > 0:
                    h = int(round(v * state["h"] / float(state["w"])))
                    layer["h"] = max(10, h)
                    if self._h_spin is not None:
                        self._h_spin.blockSignals(True)
                        self._h_spin.setValue(layer["h"])
                        self._h_spin.blockSignals(False)
                self._after_prop_change(layer, refresh_props=False)

            def set_h(v: int) -> None:
                v = max(10, v)
                layer["h"] = v
                if state["lock"] and state["h"] > 0:
                    w = int(round(v * state["w"] / float(state["h"])))
                    layer["w"] = max(10, w)
                    if self._w_spin is not None:
                        self._w_spin.blockSignals(True)
                        self._w_spin.setValue(layer["w"])
                        self._w_spin.blockSignals(False)
                self._after_prop_change(layer, refresh_props=False)

            self._w_spin = spin(10, 2400, layer.get("w", 300), set_w, 10)
            self._h_spin = spin(10, 2400, layer.get("h", 300), set_h, 10)
            row("Largeur", self._w_spin)
            row("Hauteur", self._h_spin)
            lock = QCheckBox("Conserver les proportions")
            lock.setChecked(True)
            lock.toggled.connect(lambda v: state.__setitem__("lock", bool(v)))
            # Keep the original aspect as the reference for ratio locking.
            if lock.isChecked():
                state["w"] = max(1, int(layer.get("w", 300)))
                state["h"] = max(1, int(layer.get("h", 300)))
            self.props_layout.addWidget(lock)

            replace = QPushButton("Remplacer l'image…")
            replace.clicked.connect(lambda: self._replace_image(layer))
            self.props_layout.addWidget(replace)
            if kind == "image":
                cut = QPushButton("Détourer le fond uni")
                cut.clicked.connect(lambda: self._cutout_layer(layer))
                self.props_layout.addWidget(cut)
            path_lbl = QLabel(os.path.basename(str(layer.get("path", ""))))
            path_lbl.setObjectName("status")
            path_lbl.setWordWrap(True)
            self.props_layout.addWidget(path_lbl)

        self.props_layout.addStretch(1)

    def _replace_image(self, layer: dict) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Remplacer l'image", os.path.expanduser("~"),
            "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:
            return
        img = QImage(path)
        if img.isNull():
            return
        w = max(10, int(layer.get("w", 300)))
        h = max(10, int(round(w * img.height() / max(1, img.width()))))
        layer["path"] = path
        layer["w"] = w
        layer["h"] = h
        self.modified = True
        self._refresh_props()
        self.refresh_canvas_only()
        self._update_title()

    def _cutout_layer(self, layer: dict) -> None:
        src = str(layer.get("path", ""))
        if not src or not os.path.isfile(src):
            return
        out_dir = os.path.join(config.config_dir(), "cut")
        os.makedirs(out_dir, exist_ok=True)
        stem = os.path.splitext(os.path.basename(src))[0]
        dst = os.path.join(out_dir, stem + "_cut.png")
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            QApplication.processEvents()
            ok = docmod.cutout_plain_background(src, dst)
        finally:
            QApplication.restoreOverrideCursor()
        if not ok:
            QMessageBox.warning(self, APP_NAME, "Le détourage a échoué sur cette image.")
            return
        img = QImage(dst)
        if not img.isNull():
            old_w = max(1, int(layer.get("w", 300)))
            old_h = max(1, int(layer.get("h", 300)))
            layer["path"] = dst
            layer["w"] = old_w
            layer["h"] = old_h
        self.modified = True
        self._refresh_props()
        self.refresh_canvas_only()
        self._update_title()

    def _set_prop(self, layer: dict, key: str, value, refresh_props: bool = True) -> None:
        layer[key] = value
        self._after_prop_change(layer, refresh_props=refresh_props)

    def _after_prop_change(self, layer: dict, refresh_props: bool = False) -> None:
        self.modified = True
        self.canvas.refresh()
        self._update_status()
        self._update_title()
        if 0 <= self.selected < self.layer_list.count():
            self._refresh_layer_item(self.selected)
        if refresh_props:
            self._refresh_props()

    def on_layer_dragged(self, final: bool = False) -> None:
        layer = self._selected_layer()
        if layer is not None:
            for sp, key in ((self._x_spin, "x"), (self._y_spin, "y")):
                if sp is not None:
                    sp.blockSignals(True)
                    sp.setValue(int(round(float(layer.get(key, 0)))))
                    sp.blockSignals(False)
        self.modified = True
        self.canvas.refresh()
        self._update_status()
        self._update_title()

    @staticmethod
    def _sync_scroll():
        pass

    # -------------------------------------------------------------- actions
    def _confirm_discard(self) -> bool:
        if not self.modified:
            return True
        res = QMessageBox.question(
            self, APP_NAME,
            "La miniature actuelle n'est pas enregistrée. Continuer quand même ?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        return res == QMessageBox.Yes

    def load_template(self, key: str) -> None:
        if key not in TEMPLATES:
            return
        if key == self.doc.get("template") and not self.modified:
            self._refresh_template_checks()
            return
        if not self._confirm_discard():
            self._refresh_template_checks()
            return
        self.doc = docmod.new_doc(key)
        self.selected = -1
        self.project_path = ""
        self.modified = False
        self.refresh_all()

    def action_reset_template(self) -> None:
        key = self.doc.get("template") or "gaming"
        if key not in TEMPLATES:
            key = "gaming"
        if not self._confirm_discard():
            return
        self.doc = docmod.new_doc(key)
        self.selected = -1
        self.modified = False
        self.refresh_all()

    def action_open_project(self) -> None:
        if not self._confirm_discard():
            return
        start = os.path.dirname(self.project_path) if self.project_path else self.cfg.get("output_dir", "")
        path, _ = QFileDialog.getOpenFileName(self, "Ouvrir un projet ThumbForge", start, "Projet ThumbForge (*.tfj)")
        if not path:
            return
        try:
            payload = docmod.load_project(path)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, APP_NAME, "Impossible d'ouvrir le projet :\n" + str(exc))
            return
        self.slot_a = payload.pop("slot_a", None)
        self.slot_b = payload.pop("slot_b", None)
        self.doc = payload
        self.project_path = path
        self.selected = -1
        self.modified = False
        self.cfg["last_project"] = path
        config.save(self.cfg)
        self.refresh_all()

    def action_save_project(self) -> None:
        path = self.project_path
        if not path:
            out_dir = self.cfg.get("output_dir", "")
            os.makedirs(out_dir, exist_ok=True)
            default_name = docmod.template_label(self.doc.get("template", "")).lower() or "miniature"
            path, _ = QFileDialog.getSaveFileName(
                self, "Enregistrer le projet", os.path.join(out_dir, f"{default_name}.tfj"),
                "Projet ThumbForge (*.tfj)")
            if not path:
                return
            if not path.lower().endswith(".tfj"):
                path += ".tfj"
        payload = copy.deepcopy(self.doc)
        payload["app"] = APP_NAME
        payload["version"] = APP_VERSION
        payload["slot_a"] = copy.deepcopy(self.slot_a)
        payload["slot_b"] = copy.deepcopy(self.slot_b)
        try:
            docmod.save_project(path, payload)
        except OSError as exc:
            QMessageBox.warning(self, APP_NAME, "Impossible d'enregistrer :\n" + str(exc))
            return
        self.project_path = path
        self.modified = False
        self.cfg["last_project"] = path
        config.save(self.cfg)
        self._update_title()
        self._update_status()

    def action_copy(self) -> None:
        img = docmod.render_doc(self.doc)
        QApplication.clipboard().setPixmap(QPixmap.fromImage(img))
        self.status_right.setText("Miniature copiée dans le presse-papiers ✓")

    def _default_export_path(self, fmt: str, suggested: str | None = None) -> str:
        out_dir = self.cfg.get("output_dir", "")
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError:
            out_dir = os.path.expanduser("~")
        ext = ".png" if fmt == "png" else ".jpg"
        if suggested:
            base = os.path.splitext(suggested)[0]
        else:
            base = f"miniature_{datetime.datetime.now():%Y%m%d_%H%M%S}"
        return os.path.join(out_dir, base + ext)

    def export_doc_to(self, doc_dict: dict, fmt: str, suggested: str | None = None,
                      ask_path: bool = True) -> str | None:
        fmt = "jpg" if fmt in ("jpg", "jpeg") else "png"
        path = ""
        if ask_path:
            start = self._default_export_path(fmt, suggested)
            flt = "Image PNG (*.png)" if fmt == "png" else "Image JPEG (*.jpg *.jpeg)"
            path, _ = QFileDialog.getSaveFileName(
                self, "Exporter en " + fmt.upper(), start, flt)
            if not path:
                return None
            ext = ".png" if fmt == "png" else ".jpg"
            if not path.lower().endswith((".png", ".jpg", ".jpeg")):
                path += ext
        else:
            path = self._default_export_path(fmt, suggested)
        img = docmod.render_doc(doc_dict)
        ok = False
        try:
            if fmt == "png":
                ok = img.save(path, "PNG")
            else:
                ok = img.save(path, "JPEG", int(self.cfg.get("jpg_quality", 92)))
        except Exception:
            ok = False
        if not ok:
            QMessageBox.warning(self, APP_NAME, "L'export a échoué :\n" + path)
            return None
        entry = {
            "finished_at": time.time(), "kind": fmt.upper(), "path": path,
            "template": self.doc.get("template", ""), "bytes": os.path.getsize(path),
        }
        self.cfg.setdefault("history", []).insert(0, entry)
        self.cfg["history"] = self.cfg["history"][: config.HISTORY_LIMIT]
        config.save(self.cfg)
        self.status_right.setText(f"Exporté : {path} ✓")
        return path

    def export_both_slots(self) -> None:
        if not self.slot_a and not self.slot_b:
            return
        start_dir = self.cfg.get("output_dir", "") or os.path.expanduser("~")
        chosen = QFileDialog.getExistingDirectory(self, "Dossier pour les variantes A et B", start_dir)
        if not chosen:
            return
        done = []
        for key, snap in (("A", self.slot_a), ("B", self.slot_b)):
            if not snap:
                continue
            path = os.path.join(chosen, f"miniature_{key}.png")
            img = docmod.render_doc(snap)
            if img.save(path, "PNG"):
                done.append(path)
                self.cfg.setdefault("history", []).insert(0, {
                    "finished_at": time.time(), "kind": "PNG", "path": path,
                    "template": snap.get("template", ""), "bytes": os.path.getsize(path),
                })
        if done:
            config.save(self.cfg)
            self.status_right.setText(f"{len(done)} variante(s) exportée(s) dans {chosen} ✓")

    def open_ab_dialog(self) -> None:
        if self.slot_a is None:
            self.slot_a = copy.deepcopy(self.doc)
        ABDialog(self).exec()
        self._update_status()

    def open_settings(self) -> None:
        dlg = SettingsDialog(self)
        if dlg.exec() == QDialog.Accepted:
            values = dlg.result_values()
            values["history"] = self.cfg.get("history", [])
            values["last_project"] = self.cfg.get("last_project", "")
            self.cfg = values
            config.save(self.cfg)
            self._update_status()

    def closeEvent(self, event) -> None:
        config.save(self.cfg)
        super().closeEvent(event)


def _is_light(hex_color: str) -> bool:
    c = QColor(hex_color)
    return (c.red() * 299 + c.green() * 587 + c.blue() * 114) / 1000.0 > 150


def run_self_test(out_path: str) -> int:
    """--self-test <fichier> : vérifie le build gelé sans afficher de fenêtre."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    import shutil
    import tempfile

    lines: list[str] = []
    ok = True

    def step(label: str, cond: bool, detail: str = "") -> None:
        nonlocal ok
        ok = ok and bool(cond)
        lines.append(("OK    " if cond else "ECHEC ") + label + ((" — " + detail) if detail else ""))

    _app = QApplication.instance() or QApplication([APP_NAME])
    _app.setStyleSheet(STYLE)
    step("version", APP_VERSION == "1.0.0", APP_VERSION)
    step("templates", len(TEMPLATES) == 12 and len(TEMPLATE_ORDER) == 12, f"{len(TEMPLATES)} templates")
    for name in ("icon.ico", "icon.png", "favicon.ico", "favicon-32.png", "favicon-180.png",
                 "favicon-512.png", "bg.png"):
        step("asset " + name, os.path.isfile(asset_path(name)), asset_path(name))
    for key in TEMPLATE_ORDER:
        img = docmod.render_doc(docmod.new_doc(key))
        step("rendu " + key, img.width() == CANVAS_W and img.height() == CANVAS_H,
             f"{img.width()}x{img.height()}")
    tmp = tempfile.mkdtemp(prefix="thumbforge-selftest-")
    out_png = os.path.join(tmp, "export.png")
    step("export PNG", docmod.render_doc(docmod.new_doc("gaming")).save(out_png, "PNG")
         and os.path.getsize(out_png) > 1000, f"{os.path.getsize(out_png)} octets")
    compute = compute_window_size(1366, 728)
    step("fenêtre 1366x728", compute == (1326, 665), f"{compute[0]}x{compute[1]}")
    scr = _app.primaryScreen()
    if scr is not None:
        av = scr.availableGeometry()
        w, h = compute_window_size(av.width(), av.height())
        step("fenêtre tient dans l'écran", w + CHROME_W <= av.width() and h + CHROME_H <= av.height(),
             f"{w}x{h} (dispo {av.width()}x{av.height()})")
    win = MainWindow()
    win.show()
    _app.processEvents()
    step("fenêtre ouverte", win.isVisible() and len(win._template_buttons) == 12,
         f"{win.width()}x{win.height()}")
    win.close()
    shutil.rmtree(tmp, ignore_errors=True)
    lines.append("RESULTAT: " + ("OK" if ok else "ECHEC"))
    try:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    except OSError:
        return 1
    return 0 if ok else 1


def main() -> int:
    if "--self-test" in sys.argv:
        idx = sys.argv.index("--self-test")
        target = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else os.path.join(
            os.environ.get("TEMP", "."), "thumbforge-selftest.txt")
        return run_self_test(target)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("SWBS")
    app.setStyleSheet(STYLE)
    ico = asset_path("icon.ico")
    if os.path.isfile(ico):
        app.setWindowIcon(QIcon(ico))
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
