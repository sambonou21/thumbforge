"""ThumbForge document model, templates and QPainter renderer (1280x720).

A document is a plain dict so it round-trips straight to JSON (.tfj):
    {"width": 1280, "height": 720, "template": "gaming",
     "bg": ["#0b0f2a", "#1d2463"], "layers": [layer, ...]}
Layers are drawn in list order; each layer is centred on (x, y) in canvas pixels.
"""
from __future__ import annotations

import copy
import os
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor, QFont, QFontDatabase, QImage, QLinearGradient, QPainter,
    QPainterPath, QPen, QPixmap, QPolygonF,
)

CANVAS_W = 1280
CANVAS_H = 720
MAX_TEXT_WIDTH = CANVAS_W - 90

FONT_CHOICES = (
    "Segoe UI Black", "Impact", "Arial Black", "Bahnschrift", "Segoe UI",
    "Arial Narrow", "Georgia", "Trebuchet MS", "Verdana", "Consolas",
)


# --------------------------------------------------------------------------
# Layer constructors
# --------------------------------------------------------------------------

def T(text: str, x: float, y: float, size: int, color: str = "#ffffff",
      font: str = "Segoe UI Black", stroke: str = "#000000", sw: int = 0,
      shadow: bool = True, rot: float = 0, name: str = "Texte") -> dict:
    return {
        "type": "text", "name": name, "x": x, "y": y, "text": text, "font": font,
        "size": size, "color": color, "stroke": stroke, "stroke_w": sw,
        "shadow": shadow, "rotation": rot, "opacity": 100, "visible": True,
    }


def S(kind: str, x: float, y: float, w: float, h: float, color: str,
      radius: int = 24, opacity: int = 100, rot: float = 0, name: str = "Forme") -> dict:
    return {
        "type": "shape", "name": name, "x": x, "y": y, "w": w, "h": h,
        "shape": kind, "color": color, "radius": radius, "opacity": opacity,
        "rotation": rot, "visible": True,
    }


def new_text_layer(x: float = 640, y: float = 360, text: str = "TEXTE ICI") -> dict:
    return T(text, x, y, 104, "#ffffff", stroke="#0b0f2a", sw=7, shadow=True, name="Texte")


def new_shape_layer(x: float = 640, y: float = 360) -> dict:
    return S("round", x, y, 440, 140, "#d6284a", radius=22, opacity=95, name="Forme")


def new_image_layer(path: str, x: float = 640, y: float = 360, max_side: float = 520) -> dict | None:
    img = QImage(path)
    if img.isNull():
        return None
    w, h = img.width(), img.height()
    scale = min(max_side / max(1, w), max_side / max(1, h), 1.0)
    # Tiny images get scaled up to a usable thumbnail size.
    if max(w, h) < 180:
        scale = 180.0 / max(w, h)
    return {
        "type": "image", "name": "Image", "x": x, "y": y,
        "w": round(w * scale), "h": round(h * scale), "path": path,
        "opacity": 100, "rotation": 0, "visible": True,
    }


# --------------------------------------------------------------------------
# Templates (12)
# --------------------------------------------------------------------------

def _tpl(bg, layers):
    return {"bg": bg, "layers": layers}


def _build_templates() -> dict[str, dict]:
    t: dict[str, dict] = {}

    t["gaming"] = _tpl(("#0b0f2a", "#1d2463"), [
        S("rect", 150, 610, 360, 900, "#d6284a", 0, 92, -12, "Bande rouge"),
        S("ellipse", 1090, 150, 260, 260, "#ffd60a", 0, 90, 0, "Pastille"),
        S("round", 640, 630, 1100, 80, "#080b20", 18, 88, 0, "Bandeau"),
        T("NOUVEAU RECORD !", 640, 360, 122, "#ffe14d", stroke="#0b0f2a", sw=10, rot=-3, name="Titre"),
        T("ÉPISODE 12", 640, 630, 38, "#ffffff", font="Segoe UI", sw=0, shadow=False, name="Sous-titre"),
    ])

    t["vlog"] = _tpl(("#ff9966", "#ff3d77"), [
        S("ellipse", 130, 640, 420, 420, "#ffffff", 0, 18, 0, "Cercle"),
        S("ellipse", 1140, 90, 380, 380, "#ffffff", 0, 18, 0, "Cercle"),
        S("round", 640, 640, 1060, 86, "#ffffff", 20, 90, 0, "Bandeau"),
        T("MA JOURNÉE À PARIS", 640, 330, 110, "#ffffff", stroke="#7a1030", sw=8, name="Titre"),
        T("VLOG · ÉTÉ 2026", 640, 640, 40, "#d6284a", font="Segoe UI", sw=0, shadow=False, name="Sous-titre"),
    ])

    t["finance"] = _tpl(("#052e22", "#0e5a3f"), [
        S("round", 840, 470, 110, 160, "#16a34a", 12, 100, 0, "Barre 1"),
        S("round", 980, 410, 110, 280, "#22c55e", 12, 100, 0, "Barre 2"),
        S("round", 1120, 330, 110, 440, "#4ade80", 12, 100, 0, "Barre 3"),
        S("round", 590, 630, 1080, 76, "#02170f", 16, 85, 0, "Bandeau"),
        T("J'AI GAGNÉ 10 000 €", 560, 280, 108, "#ffd166", stroke="#02170f", sw=8, name="Titre"),
        T("EN 30 JOURS", 590, 630, 40, "#7dffb0", font="Segoe UI", sw=0, shadow=False, name="Sous-titre"),
    ])

    t["muscu"] = _tpl(("#101010", "#2b2b2b"), [
        S("ellipse", 1120, 520, 250, 250, "#ff3b30", 0, 85, 0, "Cercle"),
        S("rect", 640, 665, 1280, 110, "#d6284a", 0, 100, 0, "Bande basse"),
        T("TRANSFORMATION", 640, 280, 128, "#ffffff", stroke="#000000", sw=8, name="Titre"),
        T("90 JOURS", 640, 665, 66, "#ffffff", font="Segoe UI Black", sw=0, shadow=False, name="Sous-titre"),
    ])

    t["tutoriel"] = _tpl(("#0f2a52", "#2563eb"), [
        S("round", 230, 150, 300, 84, "#ffd60a", 16, 100, -4, "Badge"),
        T("3 ERREURS", 640, 300, 140, "#ffffff", stroke="#081a33", sw=8, name="Titre"),
        T("À ÉVITER", 640, 470, 96, "#ffd60a", stroke="#081a33", sw=6, name="Sous-titre"),
        S("round", 640, 650, 900, 14, "#ffffff", 7, 60, 0, "Ligne"),
    ])

    t["reaction"] = _tpl(("#2b0a3d", "#7b1fa2"), [
        S("ellipse", 140, 150, 300, 300, "#e23a5c", 0, 92, 0, "Cercle"),
        S("ellipse", 640, 360, 520, 520, "#ffd60a", 0, 16, 0, "Halo"),
        T("IL NE S'Y ATTENDAIT PAS", 640, 360, 98, "#ffe14d", stroke="#1a0325", sw=10, rot=-2, name="Titre"),
        T("RÉACTION", 150, 150, 44, "#ffffff", font="Segoe UI", sw=0, shadow=False, name="Badge texte"),
    ])

    t["horreur"] = _tpl(("#050505", "#2b0505"), [
        S("ellipse", 640, 360, 660, 660, "#e63946", 0, 16, 0, "Halo"),
        S("rect", 640, 650, 1280, 90, "#000000", 0, 85, 0, "Bande basse"),
        T("NE REGARDE PAS ÇA", 640, 320, 104, "#e63946", stroke="#000000", sw=10, name="Titre"),
        T("HISTOIRE VRAIE", 640, 650, 40, "#ffffff", font="Segoe UI", sw=0, shadow=False, name="Sous-titre"),
    ])

    t["podcast"] = _tpl(("#1c1c28", "#3a2f4f"), [
        S("round", 150, 560, 42, 120, "#e23a5c", 10, 100, 0, "Barre 1"),
        S("round", 205, 530, 42, 180, "#ffffff", 10, 90, 0, "Barre 2"),
        S("round", 260, 500, 42, 240, "#e23a5c", 10, 100, 0, "Barre 3"),
        S("round", 315, 545, 42, 150, "#ffffff", 10, 90, 0, "Barre 4"),
        S("round", 370, 575, 42, 90, "#e23a5c", 10, 100, 0, "Barre 5"),
        T("ÉPISODE 42", 730, 300, 140, "#ffffff", stroke="#0b0b12", sw=6, name="Titre"),
        T("INVITÉ : TON NOM ICI", 730, 470, 52, "#ffb703", font="Segoe UI", sw=0, shadow=False, name="Sous-titre"),
    ])

    t["cuisine"] = _tpl(("#fff3d6", "#ffcf70"), [
        S("ellipse", 1040, 560, 340, 340, "#e23a5c", 0, 92, 0, "Assiette"),
        S("ellipse", 1090, 505, 150, 150, "#22c55e", 0, 92, 0, "Garniture"),
        S("round", 640, 630, 1120, 110, "#7a2e0e", 20, 100, 0, "Bandeau"),
        T("RECETTE EN 10 MIN", 640, 290, 112, "#3b1c0a", stroke="#fff3d6", sw=0, name="Titre"),
        T("FACILE & RAPIDE", 640, 630, 46, "#ffe8c2", font="Segoe UI", sw=0, shadow=False, name="Sous-titre"),
    ])

    t["tech"] = _tpl(("#0b1220", "#1e293b"), [
        S("ellipse", 1080, 130, 300, 300, "#38bdf8", 0, 22, 0, "Halo"),
        S("round", 640, 630, 1100, 78, "#e23a5c", 16, 100, 0, "Bandeau"),
        T("CE TRUC CHANGE TOUT", 640, 330, 104, "#38bdf8", stroke="#0b1220", sw=8, name="Titre"),
        T("TESTÉ POUR TOI", 640, 630, 38, "#ffffff", font="Segoe UI", sw=0, shadow=False, name="Sous-titre"),
    ])

    t["actu"] = _tpl(("#111111", "#262626"), [
        S("rect", 640, 300, 1280, 180, "#d6284a", 0, 100, 0, "Bande rouge"),
        T("ALERTE INFO", 640, 300, 128, "#ffffff", stroke="#7a0f24", sw=6, shadow=False, name="Titre"),
        T("CE QUI VIENT DE SE PASSER", 640, 530, 54, "#f5f5f5", font="Segoe UI", sw=0, name="Sous-titre"),
    ])

    t["mystere"] = _tpl(("#0b1020", "#1b2a4a"), [
        S("ellipse", 1040, 170, 300, 300, "#7c3aed", 0, 55, 0, "Halo violet"),
        S("ellipse", 190, 610, 220, 220, "#e23a5c", 0, 55, 0, "Halo rouge"),
        T("LA VÉRITÉ SUR...", 640, 330, 128, "#e9d5ff", stroke="#0b1020", sw=8, name="Titre"),
        T("PERSONNE NE VOUS LE DIRA", 640, 530, 46, "#a5b4fc", font="Segoe UI", sw=0, shadow=False, name="Sous-titre"),
    ])

    return t


TEMPLATES = _build_templates()
TEMPLATE_ORDER = ("gaming", "vlog", "finance", "muscu", "tutoriel", "reaction",
                  "horreur", "podcast", "cuisine", "tech", "actu", "mystere")
TEMPLATE_LABELS = {
    "gaming": "Gaming", "vlog": "Vlog", "finance": "Finance", "muscu": "Musculation",
    "tutoriel": "Tutoriel", "reaction": "Réaction", "horreur": "Horreur", "podcast": "Podcast",
    "cuisine": "Cuisine", "tech": "Tech", "actu": "Actu", "mystere": "Mystère",
}


def template_label(key: str) -> str:
    return TEMPLATE_LABELS.get(key, key or "Personnalisé")


def new_doc(template_key: str = "gaming") -> dict:
    tpl = TEMPLATES.get(template_key) or TEMPLATES["gaming"]
    return {
        "width": CANVAS_W, "height": CANVAS_H, "template": template_key,
        "bg": list(tpl["bg"]), "layers": copy.deepcopy(tpl["layers"]),
    }


# --------------------------------------------------------------------------
# Text path + renderer
# --------------------------------------------------------------------------

def _font_for(layer: dict) -> QFont:
    font = QFont(layer.get("font", "Segoe UI Black"))
    font.setPixelSize(max(6, int(layer.get("size", 96))))
    family = layer.get("font", "Segoe UI Black")
    # Explicit families already carry weight; styles are only forced for plain families.
    if family in ("Segoe UI", "Arial Narrow", "Georgia", "Trebuchet MS", "Verdana", "Consolas"):
        font.setBold(bool(layer.get("bold", True)))
    font.setItalic(bool(layer.get("italic", False)))
    font.setStyleStrategy(QFont.PreferAntialias)
    return font


def text_path(layer: dict) -> tuple[QPainterPath, float]:
    """Path centred on the origin + scale factor applied to keep it inside the canvas."""
    font = _font_for(layer)
    path = QPainterPath()
    path.addText(0, 0, font, str(layer.get("text", "")))
    br = path.boundingRect()
    path.translate(-br.center().x(), -br.center().y())
    fit = 1.0
    if br.width() > MAX_TEXT_WIDTH and br.width() > 0:
        fit = MAX_TEXT_WIDTH / br.width()
    return path, fit


def _apply_alpha(color: QColor, opacity: int) -> QColor:
    c = QColor(color)
    c.setAlpha(int(c.alpha() * max(0, min(100, opacity)) / 100.0))
    return c


def paint_layer(p: QPainter, layer: dict) -> None:
    if not layer.get("visible", True):
        return
    p.save()
    p.translate(float(layer.get("x", 640)), float(layer.get("y", 360)))
    p.rotate(float(layer.get("rotation", 0) or 0))
    opacity = int(layer.get("opacity", 100) or 100)
    kind = layer.get("type")

    if kind == "text":
        text = str(layer.get("text", ""))
        if text.strip():
            path, fit = text_path(layer)
            if fit != 1.0:
                p.scale(fit, fit)
            color = QColor(layer.get("color", "#ffffff"))
            if layer.get("shadow", True):
                size = float(layer.get("size", 96))
                off = max(4.0, size * 0.065)
                sh = QPainterPath(path)
                sh.translate(off, off)
                p.fillPath(sh, QColor(0, 0, 0, 150))
            sw = int(layer.get("stroke_w", 0) or 0)
            if sw > 0:
                pen = QPen(QColor(layer.get("stroke", "#000000")), sw * 2.0,
                           Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
                p.strokePath(path, pen)
            p.fillPath(path, _apply_alpha(color, opacity))

    elif kind == "shape":
        w = float(layer.get("w", 200))
        h = float(layer.get("h", 100))
        rect = QRectF(-w / 2.0, -h / 2.0, w, h)
        brush = _apply_alpha(QColor(layer.get("color", "#d6284a")), opacity)
        p.setPen(Qt.NoPen)
        p.setBrush(brush)
        form = layer.get("shape", "round")
        if form == "ellipse":
            p.drawEllipse(rect)
        elif form == "rect":
            p.drawRect(rect)
        else:
            r = max(0.0, min(float(layer.get("radius", 24)), min(w, h) / 2.0))
            p.drawRoundedRect(rect, r, r)

    elif kind in ("image", "face"):
        path_src = str(layer.get("path", ""))
        w = float(layer.get("w", 300))
        h = float(layer.get("h", 300))
        rect = QRectF(-w / 2.0, -h / 2.0, w, h)
        pix = _load_pixmap(path_src)
        if pix is None or pix.isNull():
            p.setPen(QPen(QColor("#e23a5c"), 4, Qt.DashLine))
            p.setBrush(QColor(0, 0, 0, 60))
            p.drawRoundedRect(rect, 14, 14)
            p.setPen(QColor("#ffffff"))
            f = QFont("Segoe UI", 10)
            f.setPixelSize(max(16, int(h / 10)))
            p.setFont(f)
            p.drawText(rect, Qt.AlignCenter, "Image introuvable")
        else:
            p.setOpacity(max(0.0, min(1.0, opacity / 100.0)))
            p.setRenderHint(QPainter.SmoothPixmapTransform, True)
            p.drawPixmap(rect, pix, QRectF(pix.rect()))
            p.setOpacity(1.0)
    p.restore()


@lru_cache(maxsize=64)
def _load_pixmap_cached(path: str, mtime: float) -> QPixmap:
    return QPixmap(path)


def _load_pixmap(path: str) -> QPixmap | None:
    if not path or not os.path.isfile(path):
        return None
    try:
        return _load_pixmap_cached(path, os.path.getmtime(path))
    except OSError:
        return None


def render_doc(doc: dict) -> QImage:
    w = int(doc.get("width", CANVAS_W))
    h = int(doc.get("height", CANVAS_H))
    img = QImage(w, h, QImage.Format_ARGB32)
    p = QPainter(img)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
    bg = doc.get("bg") or ["#0b0f2a", "#1d2463"]
    c1 = QColor(bg[0] if len(bg) > 0 else "#0b0f2a")
    c2 = QColor(bg[1] if len(bg) > 1 else bg[0])
    grad = QLinearGradient(0, 0, w, h)
    grad.setColorAt(0.0, c1)
    grad.setColorAt(1.0, c2)
    p.fillRect(0, 0, w, h, grad)
    for layer in doc.get("layers", []):
        paint_layer(p, layer)
    p.end()
    return img


def render_pixmap(doc: dict) -> QPixmap:
    return QPixmap.fromImage(render_doc(doc))


def layer_bounds(layer: dict, pad: float = 26.0) -> QRectF:
    """Axis-aligned bounds of a layer in canvas coordinates (ignores rotation)."""
    kind = layer.get("type")
    x = float(layer.get("x", 640))
    y = float(layer.get("y", 360))
    if kind == "text":
        path, fit = text_path(layer)
        br = path.boundingRect()
        w = br.width() * fit
        h = br.height() * fit
    else:
        w = float(layer.get("w", 200))
        h = float(layer.get("h", 100))
    return QRectF(x - w / 2 - pad, y - h / 2 - pad, w + pad * 2, h + pad * 2)


def hit_test(doc: dict, x: float, y: float) -> int:
    """Topmost layer index under canvas point (x, y), or -1."""
    layers = doc.get("layers", [])
    for i in range(len(layers) - 1, -1, -1):
        layer = layers[i]
        if not layer.get("visible", True):
            continue
        if layer_bounds(layer, pad=8.0).contains(QPointF(x, y)):
            return i
    return -1


# --------------------------------------------------------------------------
# Background cutout (solid / plain backgrounds, pure Python byte loop)
# --------------------------------------------------------------------------

def cutout_plain_background(src_path: str, dst_path: str, tol_lo: int = 70, tol_hi: int = 200) -> bool:
    """Remove a plain background by colour distance; writes an RGBA PNG."""
    img = QImage(src_path)
    if img.isNull():
        return False
    img = img.convertToFormat(QImage.Format_RGBA8888)
    w, h = img.width(), img.height()
    if max(w, h) > 1100:
        img = img.scaled(1100, 1100, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        img = img.convertToFormat(QImage.Format_RGBA8888)
        w, h = img.width(), img.height()
    ptr = img.bits()
    data = memoryview(ptr).cast("B")  # RGBA8888, stride == w*4 after conversion
    stride = img.bytesPerLine()
    # Sample the border to estimate background colour.
    sr = sg = sb = n = 0
    step = max(1, w // 80)
    for x in range(0, w, step):
        for yy in (0, h - 1):
            off = yy * stride + x * 4
            sr += data[off]; sg += data[off + 1]; sb += data[off + 2]; n += 1
    step = max(1, h // 80)
    for yy in range(0, h, step):
        for x in (0, w - 1):
            off = yy * stride + x * 4
            sr += data[off]; sg += data[off + 1]; sb += data[off + 2]; n += 1
    if n == 0:
        return False
    br, bg, bb = sr / n, sg / n, sb / n
    span = max(1, tol_hi - tol_lo)
    for yy in range(h):
        row = yy * stride
        for x in range(w):
            off = row + x * 4
            r, g, b = data[off], data[off + 1], data[off + 2]
            d = abs(r - br) + abs(g - bg) + abs(b - bb)
            if d <= tol_lo:
                data[off + 3] = 0
            elif d < tol_hi:
                a = int(255 * (d - tol_lo) / span)
                if a < data[off + 3]:
                    data[off + 3] = a
    return img.save(dst_path, "PNG")


# --------------------------------------------------------------------------
# Project JSON (.tfj)
# --------------------------------------------------------------------------

def load_project(path: str) -> dict:
    import json
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or "layers" not in data:
        raise ValueError("Fichier projet invalide")
    data.setdefault("width", CANVAS_W)
    data.setdefault("height", CANVAS_H)
    data.setdefault("template", "")
    data.setdefault("bg", ["#0b0f2a", "#1d2463"])
    return data


def save_project(path: str, payload: dict) -> None:
    import json
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)


def available_fonts() -> list[str]:
    families = set(QFontDatabase.families())
    out = [f for f in FONT_CHOICES if f in families]
    for fallback in ("Segoe UI Black", "Arial Black", "Impact", "Segoe UI", "Arial"):
        if fallback not in out and fallback in families:
            out.append(fallback)
    return out or list(FONT_CHOICES)
