"""Headless smoke test for ThumbForge (offscreen Qt).

Checks: window opens at a size that fits the screen, 12 templates, 12 template
previews, render 1280x720, layer add/select/move, project JSON roundtrip,
PNG/JPG export, A/B slots, plain-background cutout.
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
appdata = tempfile.mkdtemp(prefix="thumbforge-smoke-")
os.environ["APPDATA"] = appdata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtCore import QPointF, QSize, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication

app = QApplication(sys.argv)

import config
import doc as docmod
import main as app_main


def check(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


# 1. Initial window size logic fits every common screen without overflow.
for aw, ah in ((1366, 728), (1280, 680), (1920, 1032), (1024, 720)):
    w, h = app_main.compute_window_size(aw, ah)
    # Client area + window frame (title bar) must fit inside the available screen.
    check(w + app_main.CHROME_W <= aw and h + app_main.CHROME_H <= ah,
          f"window {w}+{app_main.CHROME_W} x {h}+{app_main.CHROME_H} overflows available {aw}x{ah}")
    check(w >= min(app_main.MIN_WINDOW_W, aw - app_main.CHROME_W)
          and h >= min(app_main.MIN_WINDOW_H, ah - app_main.CHROME_H),
          f"window {w}x{h} below minimum for {aw}x{ah}")
# Exact target for this machine's screen.
check(app_main.compute_window_size(1366, 728) == (1326, 665), "unexpected size for 1366x728")

win = app_main.MainWindow()
win.resize(1342, 704)
win.show()
for _ in range(10):
    app.processEvents()

# 2. Templates + previews.
check(len(docmod.TEMPLATE_ORDER) == 12, "expected 12 templates")
check(len(docmod.TEMPLATES) == 12, "expected 12 template builders")
check(len(win._template_buttons) == 12, "template tiles missing")
for key in docmod.TEMPLATE_ORDER:
    d = docmod.new_doc(key)
    img = docmod.render_doc(d)
    check(img.width() == 1280 and img.height() == 720, f"bad render size for {key}")
    check(len(d["layers"]) >= 3, f"template {key} should have at least 3 layers")

# 3. Icons / favicon / background assets exist.
for name in ("icon.ico", "icon.png", "favicon.ico", "favicon-32.png", "favicon-180.png",
             "favicon-512.png", "bg.png"):
    path = app_main.asset_path(name)
    check(os.path.isfile(path) and os.path.getsize(path) > 200, f"missing asset {name}")

# 4. Layer operations.
before = len(win.doc["layers"])
win.add_text_layer()
win.select_layer(len(win.doc["layers"]) - 1)
check(len(win.doc["layers"]) == before + 1, "add_text_layer failed")
layer = win._selected_layer()
check(layer is not None and layer["type"] == "text", "selected layer not text")
win._set_prop(layer, "text", "TEST SMOKE")
win._set_prop(layer, "size", 120)
check(win.doc["layers"][-1]["text"] == "TEST SMOKE", "property edit failed")
win.on_layer_dragged()
check(win._x_spin is not None and win._x_spin.value() == int(layer["x"]), "x spin not synced")
win.duplicate_layer()
win.move_layer(-1)
win.delete_layer()
check(len(win.doc["layers"]) == before + 1, "duplicate/move/delete failed")
win.add_shape_layer()
win.delete_layer()

# 5. Previews / canvas pixmap present.
win.refresh_canvas_only()
check(win.canvas._pix is not None and not win.canvas._pix.isNull(), "canvas pixmap missing")
check(win.canvas._pix.width() == 1280, "canvas pixmap not 1280 wide")

# 6. Project roundtrip.
tmp = tempfile.mkdtemp(prefix="thumbforge-smoke-out-")
proj_path = os.path.join(tmp, "test.tfj")
payload = dict(win.doc)
payload["slot_a"] = win.doc
payload["slot_b"] = None
docmod.save_project(proj_path, payload)
loaded = docmod.load_project(proj_path)
check(loaded["template"] == win.doc["template"], "project template mismatch")
check(len(loaded["layers"]) == len(win.doc["layers"]), "project layer count mismatch")
check(loaded.get("slot_a") is not None, "slot_a not saved")

# 7. Export PNG + JPG.
png_path = win.export_doc_to(win.doc, "png", ask_path=False)
jpg_path = win.export_doc_to(win.doc, "jpg", ask_path=False)
check(png_path and os.path.isfile(png_path) and os.path.getsize(png_path) > 5000, "png export failed")
check(jpg_path and os.path.isfile(jpg_path) and os.path.getsize(jpg_path) > 5000, "jpg export failed")
check(QImage(png_path).width() == 1280 and QImage(png_path).height() == 720, "png not 1280x720")
check(len(win.cfg.get("history", [])) >= 2, "export history not recorded")

# 8. A/B slots.
win.slot_a = None
win.slot_b = None
win.open_ab_capture_for_test = None
ab = app_main.ABDialog(win)
ab.capture("a")
ab.capture("b")
check(win.slot_a is not None and win.slot_b is not None, "A/B capture failed")
ab.refresh()
ab.close()

# 9. Cutout on a synthetic plain-background image.
src = QImage(240, 240, QImage.Format_RGB32)
src.fill(QColor("#0f7a3c"))
p = QPainter(src)
p.setBrush(QColor("#ffffff"))
p.setPen(Qt.NoPen)
p.drawEllipse(70, 70, 100, 100)
p.end()
src_path = os.path.join(tmp, "face.png")
cut_path = os.path.join(tmp, "face_cut.png")
check(src.save(src_path), "could not write synthetic face")
check(docmod.cutout_plain_background(src_path, cut_path), "cutout failed")
cut = QImage(cut_path)
check(not cut.isNull() and cut.hasAlphaChannel(), "cutout has no alpha")
check(cut.pixelColor(5, 5).alpha() == 0, "background not removed")
check(cut.pixelColor(120, 120).alpha() > 200, "foreground removed by mistake")

# 10. Window title / version.
check(app_main.APP_VERSION == "1.0.0", "version mismatch")

win.close()
shutil.rmtree(tmp, ignore_errors=True)
shutil.rmtree(appdata, ignore_errors=True)
print("smoke ok, templates: 12 | window:", win.width(), "x", win.height(),
      "| layers:", len(win.doc["layers"]), "| icon + bg ok | export ok | cutout ok")
