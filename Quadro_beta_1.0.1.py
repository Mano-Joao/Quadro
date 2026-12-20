#!/usr/bin/env python3
"""Quadro - animação quadro a quadro para PC.

Instalar:  pip install PySide6 Pillow imageio-ffmpeg
Executar:  python quadro.py
Os projetos ficam em  ~/Quadro/Projetos  (menu Arquivo > Meus projetos).
Atalhos: menu Ajuda > Atalhos.
"""
import sys, os, json, glob, math, random, zipfile, shutil, subprocess, tempfile, ctypes
from PySide6.QtCore import (Qt, QTimer, QPointF, QRectF, QLineF, QSize, QUrl, QEvent,
                            QObject, QByteArray, QBuffer, QIODevice, QSettings)
from PySide6.QtGui import (QImage, QPainter, QPainterPath, QPolygonF, QPen, QBrush, QColor,
                           QPixmap, QIcon, QAction, QRadialGradient, QConicalGradient, QLinearGradient, QCursor, QKeySequence, QTransform)
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QFrame, QListWidget,
                               QListWidgetItem, QStyledItemDelegate, QStyle, QToolButton,
                               QPushButton, QSlider, QSpinBox, QLabel, QCheckBox, QDialog,
                               QMenu, QComboBox, QGridLayout, QVBoxLayout, QHBoxLayout,
                               QLineEdit, QFileDialog, QColorDialog, QMessageBox, QInputDialog, QStackedWidget, QGroupBox, QDoubleSpinBox, QFormLayout, QScrollArea)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput

W, H = 960, 540
FMT = QImage.Format_ARGB32_Premultiplied
ACC, BG = "#ff4f7b", "#f1f1f4"
BR = ("Caneta", "Lápis", "Marcador", "Macio", "Spray", "Caligrafia", "Aquarela", "Giz", "Nanquim", "Carvão")
ACCUM_CAPABLE_BRUSHES = BR
TEXTURED_BRUSHES = ("Lápis", "Spray", "Giz", "Carvão", "Aquarela")   # várias variantes de carimbo
BRUSH_BASE_OP = {"Marcador": 0.55, "Aquarela": 0.7}                  # opacidade do traço inteiro
STEP_K = {"Lápis": 0.3, "Marcador": 0.14, "Macio": 0.12, "Aquarela": 0.07,
          "Giz": 0.25, "Spray": 0.22, "Carvão": 0.22}                # espaçamento (x raio)
STEP_MIN = {"Lápis": 0.9, "Marcador": 0.7, "Macio": 1.0, "Aquarela": 1.0,
            "Giz": 1.2, "Spray": 1.5, "Carvão": 1.2}
DEFAULT_PALETTES = {
    "Padrão": ["#1b1b1f", "#ff3b30", "#ffd60a", "#34c759", "#0a84ff", "#ffffff"],
    "Anime Clássico": ["#231f20", "#f2d2b6", "#e07a5f", "#3d5a80", "#f4a261", "#fff8f0"],
    "Retro 8-Bit": ["#0f380f", "#306230", "#8bac0f", "#9bbc0f", "#d95763", "#fbf236"],
    "Cyberpunk": ["#0b0c10", "#ff0055", "#00f0ff", "#fcee0a", "#7a04eb", "#e6e6ff"],
    "Pastel Suave": ["#ffadad", "#ffd6a5", "#fdffb6", "#caffbf", "#9bf6ff", "#bdb2ff"],
    "Outono": ["#3d2314", "#7f4f24", "#b07d62", "#c8553d", "#f28f3b", "#f6f0e6"],
    "Oceano": ["#03045e", "#0077b6", "#00b4d8", "#90e0ef", "#caf0f8", "#f7d08a"],
    "Floresta": ["#1b4332", "#2d6a4f", "#40916c", "#74c69d", "#b7e4c7", "#d8f3dc"],
    "Pôr do Sol": ["#2b2d42", "#6a0572", "#ab83a1", "#f77f00", "#fcbf49", "#eae2b7"],
    "Noite Estrelada": ["#0b132b", "#1c2541", "#3a506b", "#5bc0be", "#f4d35e", "#ffffff"],
    "Monocromático": ["#111111", "#3a3a3a", "#666666", "#999999", "#cccccc", "#f5f5f5"],
    "Sépia": ["#2b1e16", "#5c4033", "#8b6f5c", "#b89f8d", "#dfd0c2", "#f6efe8"],
    "Doces": ["#590d22", "#ff4d6d", "#ff8fa3", "#ffb3c1", "#fff0f3", "#ffd166"],
    "Terra & Argila": ["#3c2a21", "#6f4e37", "#a67b5b", "#c9a66b", "#e5d3b3", "#f8f4ec"],
    "Neon": ["#120024", "#ff2a85", "#ff7b00", "#00f5d4", "#00bbf9", "#fee440"],
    "Ártico": ["#1d3557", "#457b9d", "#a8dadc", "#e0fbfc", "#f1faee", "#8d99ae"],
    "Coral & Menta": ["#264653", "#2a9d8f", "#e9c46a", "#f4a261", "#e76f51", "#f4f1de"],
}
APP_VERSION = "1.0"
APP_AUTHOR = "João"
GITHUB_REPO = "https://github.com/Mano-Joao/Quadro"
GITHUB_RELEASES_API = "https://api.github.com/repos/Mano-Joao/Quadro/releases/latest"

HELP = """B  pincel      E  borracha      F  balde      V  seleção retangular      L  laço
1 a 6  escolhe o pincel      [  ]  tamanho
N  novo quadro      D  duplicar quadro      Enter  reproduzir
←  →  quadro anterior / próximo      Home  primeiro quadro
O  papel de seda      G  grade      0  ajustar zoom      + -  zoom
Roda: zoom      Espaço + arrastar: mover a tela
Ctrl + Espaço + arrastar: zoom
Ctrl + Alt + arrastar: tamanho do pincel
Balde: ajuste tolerância e expansão no painel de ferramentas
Seleção: arraste a alça circular acima da seleção para girar
Botão direito ou do meio arrastando: mover a tela
Ctrl+Z desfazer      Ctrl+Y refazer      Ctrl+S salvar      Ctrl+O abrir
Ctrl+N novo      Ctrl+P meus projetos
Ctrl+C copiar      Ctrl+X recortar      Ctrl+V colar      Ctrl+A selecionar tudo
Delete apaga a seleção      Enter / Esc confirma a seleção"""

QSS = """
QMainWindow,#root{background:#f1f1f4}
#panel,#bar,#lp,#tlp{background:#fff;border-radius:16px}
QLabel{color:#33333b}
QMenuBar{background:#fff;border-bottom:1px solid #e4e4ea;padding:2px 6px}
QMenuBar::item{padding:5px 10px;border-radius:6px;color:#33333b;background:transparent}
QMenuBar::item:selected{background:#ffe1e9}
QToolButton{border:none;border-radius:12px;padding:7px;background:transparent}
QToolButton:hover{background:#f0f0f4}
QToolButton:checked{background:#ffe1e9}
QToolButton::menu-indicator{image:none}
#play{background:#ff4f7b;border-radius:26px;padding:12px}
#play:hover{background:#ff6a90}
QSlider::groove:vertical{background:#e4e4ea;width:6px;border-radius:3px}
QSlider::groove:horizontal{background:#e4e4ea;height:6px;border-radius:3px}
QSlider::handle:vertical{background:#ff4f7b;height:20px;margin:0 -7px;border-radius:10px}
QSlider::handle:horizontal{background:#ff4f7b;width:20px;margin:-7px 0;border-radius:10px}
QListWidget{background:transparent;border:none;outline:none;color:#33333b}
#lp QListWidget::item,#tlp QListWidget::item{padding:6px}
#lp QListWidget::item:selected,#tlp QListWidget::item:selected,#gal::item:selected{background:#ffe1e9;color:#33333b;border-radius:8px}
#lp QPushButton,#tlp QPushButton{background:#f0f0f4;border:none;border-radius:8px;padding:7px;color:#33333b}
#lp QPushButton:hover,#tlp QPushButton:hover{background:#e6e6ec}
QScrollBar:horizontal{height:8px;background:transparent}
QScrollBar::handle:horizontal{background:#d0d0d8;border-radius:4px;min-width:30px}
QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal{width:0}
QDialog{background:#fff}
QMenu{background:#fff;border:1px solid #dcdce2;border-radius:10px;padding:6px}
QMenu::item{padding:7px 24px;border-radius:6px;color:#33333b}
QMenu::item:selected{background:#ffe1e9}
QMenu::separator{height:1px;background:#e4e4ea;margin:5px 8px}
QStatusBar{background:#fff;color:#6b6b76}
"""


DARK_QSS = QSS + """
QMainWindow,#root{background:#22232a}
#panel,#bar,#lp,#tlp,QDialog,QMenu,QMenuBar,QStatusBar{background:#30313a;color:#ececf2}
QLabel,QCheckBox,QMenu::item,QMenuBar::item,QListWidget{color:#ececf2}
QToolButton,QPushButton,QComboBox,QSpinBox,QLineEdit{background:#3c3d48;color:#ececf2;border:1px solid #50515c}
QToolButton:hover,QPushButton:hover,QMenu::item:selected,QMenuBar::item:selected{background:#53505d}
QToolButton:checked,#lp QListWidget::item:selected,#tlp QListWidget::item:selected,#gal::item:selected{background:#653e50;color:white}
#lp QPushButton,#tlp QPushButton{background:#3c3d48;color:#ececf2}
#play{background:#ff4f7b}
"""


def kv(x):
    return getattr(x, "value", x)


def proj_dir():
    d = os.path.join(os.path.expanduser("~"), "Quadro", "Projetos")
    os.makedirs(d, exist_ok=True)
    return d


def png_bytes(img):
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "PNG")
    return bytes(ba)


def blank(width=None, height=None):
    bw = W if width is None else int(width)
    bh = H if height is None else int(height)
    im = QImage(bw, bh, FMT)
    im.fill(Qt.transparent)
    return im



def _app_icon_path():
    base = os.path.dirname(os.path.abspath(__file__))
    for name in ("quadro_icon.ico", "quadro_icon.png", "aaaaaeae.jpg", "icon.ico", "icon.png"):
        p = os.path.join(base, name)
        if os.path.exists(p):
            return p
    return ""

def app_icon():
    p = _app_icon_path()
    if p:
        ic = QIcon(p)
        if not ic.isNull():
            return ic
    return QIcon()


def ico(name, col="#33333b"):
    """Desenha os ícones por código (sem arquivos externos)."""
    pm = QPixmap(52, 52)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(2, 2)
    c = QColor(col)
    pen = QPen(c)
    pen.setWidthF(2)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    L = lambda a, b, x, y: p.drawLine(QLineF(a, b, x, y))
    R = lambda x, y, w, h: QRectF(x, y, w, h)
    poly = lambda pts: p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in pts]))
    if name == "pen":
        poly([(5, 21), (6.5, 15), (17, 4.5), (21.5, 9), (11, 19.5)])
        L(14, 7.5, 18.5, 12)
    elif name == "eraser":
        poly([(4, 15), (12, 5), (22, 13), (14, 22)])
        L(8, 11, 17, 19)
    elif name in ("undo", "redo"):
        if name == "redo":
            p.translate(26, 0)
            p.scale(-1, 1)
        path = QPainterPath(QPointF(20, 20))
        path.cubicTo(20, 11, 13, 9, 6, 12)
        p.drawPath(path)
        L(6, 12, 11, 7)
        L(6, 12, 12, 15)
    elif name == "play":
        p.setBrush(c)
        poly([(8, 5), (21, 13), (8, 21)])
    elif name == "pause":
        p.setBrush(c)
        p.drawRoundedRect(R(7, 5, 4, 16), 1, 1)
        p.drawRoundedRect(R(15, 5, 4, 16), 1, 1)
    elif name == "rewind":
        L(6, 5, 6, 21)
        p.setBrush(c)
        poly([(21, 5), (21, 21), (9, 13)])
    elif name == "plus":
        L(13, 5, 13, 21)
        L(5, 13, 21, 13)
    elif name == "copy":
        p.drawRoundedRect(R(9, 9, 12, 12), 2, 2)
        p.drawRoundedRect(R(4, 4, 12, 12), 2, 2)
    elif name == "trash":
        L(5, 7, 21, 7)
        p.drawRoundedRect(R(8, 7, 10, 14), 2, 2)
        L(11, 4, 15, 4)
    elif name == "film":
        p.drawRoundedRect(R(3, 6, 15, 14), 2, 2)
        poly([(18, 10), (23, 7), (23, 19), (18, 16)])
        L(6, 6, 6, 9)
        L(10, 6, 10, 9)
        L(14, 6, 14, 9)
        L(6, 17, 10, 17)
    elif name == "layers":
        poly([(13, 4), (23, 9), (13, 14), (3, 9)])
        L(3, 13, 13, 18)
        L(13, 18, 23, 13)
        L(3, 17, 13, 22)
        L(13, 22, 23, 17)
    elif name == "onion":
        p.drawEllipse(R(3, 7, 12, 12))
        p.drawEllipse(R(11, 7, 12, 12))
    elif name == "select":
        pen.setStyle(Qt.DashLine)
        p.setPen(pen)
        p.drawRect(R(4, 5, 18, 16))
    elif name == "lasso":
        pen.setStyle(Qt.DashLine)
        p.setPen(pen)
        p.drawEllipse(R(3, 4, 20, 13))
        pen.setStyle(Qt.SolidLine)
        p.setPen(pen)
        L(9, 17, 7, 22)
    elif name == "fill":
        poly([(7, 5), (18, 16), (12, 22), (4, 14)])
        L(10, 8, 16, 14)
        p.drawArc(QRectF(13, 14, 9, 8), 20*16, 140*16)
        L(17, 23, 24, 23)
    elif name == "eyedropper":
        poly([(14, 5), (20, 11), (11, 20), (5, 21), (6, 15)])
        L(16, 4, 21, 9)
        L(8, 17, 11, 20)
    elif name == "grid":
        for t in (5, 13, 21):
            L(t, 4, t, 22)
            L(4, t, 22, t)
    p.end()
    return QIcon(pm)


class Timeline:
    def __init__(s, name="Timeline 1", width=None, height=None):
        w, h = int(width or W), int(height or H)
        s.name = name
        s.layers = ["Camada 1"]
        s.vis = [True]
        s.opacity = [1.0]
        s.frames = [[blank(w, h)]]      # frames[quadro][camada]
        s.cur = 0
        s.li = 0
        s.visible = True
        s.loop = True
        s.onion = True

    def compose_frame(s, fi, width, height):
        im = QImage(width, height, FMT)
        im.fill(Qt.transparent)
        if not s.visible or not s.frames:
            return im
        idx = (fi % len(s.frames)) if s.loop else fi
        if not (0 <= idx < len(s.frames)):
            return im
        p = QPainter(im)
        for li, layer in enumerate(s.frames[idx]):
            if li < len(s.vis) and s.vis[li]:
                p.setOpacity(s.opacity[li] if li < len(s.opacity) else 1.0)
                p.drawImage(0, 0, layer)
        p.end()
        return im


class Project:
    def __init__(s, width=None, height=None):
        s.width, s.height = int(width or W), int(height or H)
        s.fps = 12
        s.timelines = [Timeline("Timeline 1", s.width, s.height)]
        s.active_tl = 0
        s.audio = None

    @property
    def tl(s):
        if not s.timelines:
            s.timelines.append(Timeline("Timeline 1", s.width, s.height))
        s.active_tl = max(0, min(s.active_tl, len(s.timelines) - 1))
        return s.timelines[s.active_tl]

    @property
    def layers(s): return s.tl.layers
    @layers.setter
    def layers(s, v): s.tl.layers = v

    @property
    def vis(s): return s.tl.vis
    @vis.setter
    def vis(s, v): s.tl.vis = v

    @property
    def opacity(s): return s.tl.opacity
    @opacity.setter
    def opacity(s, v): s.tl.opacity = v

    @property
    def frames(s): return s.tl.frames
    @frames.setter
    def frames(s, v): s.tl.frames = v

    def max_frames(s):
        return max((len(t.frames) for t in s.timelines), default=1)

    def compose(s, fi, white=True, only_active=False):
        im = QImage(s.width, s.height, FMT)
        im.fill(Qt.white if white else Qt.transparent)
        p = QPainter(im)
        tls = [s.tl] if only_active else s.timelines
        for t in tls:
            if not t.visible:
                continue
            p.drawImage(0, 0, t.compose_frame(fi, s.width, s.height))
        p.end()
        return im


class NewProjectDialog(QDialog):
    """Criação de projeto com formatos comuns e dimensões livres."""
    PRESETS = [
        ("16:9 — HD (1280 × 720)", 1280, 720),
        ("16:9 — Full HD (1920 × 1080)", 1920, 1080),
        ("16:9 — 4K (3840 × 2160)", 3840, 2160),
        ("4:3 — 1200 × 900", 1200, 900),
        ("4:3 — 1600 × 1200", 1600, 1200),
        ("1:1 — 1080 × 1080", 1080, 1080),
        ("1:1 — 2048 × 2048", 2048, 2048),
        ("Personalizado", None, None),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Novo projeto — Quadro")
        self.setMinimumWidth(350)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.preset = QComboBox()
        for name, width, height in self.PRESETS:
            self.preset.addItem(name, (width, height))
        self.width_box = QSpinBox(); self.width_box.setRange(1, 12000); self.width_box.setValue(1920)
        self.height_box = QSpinBox(); self.height_box.setRange(1, 12000); self.height_box.setValue(1080)
        form.addRow("Formato / resolução", self.preset)
        form.addRow("Largura (px)", self.width_box)
        form.addRow("Altura (px)", self.height_box)
        layout.addLayout(form)
        self.preset.currentIndexChanged.connect(self.update_preset)
        self.update_preset(0)
        buttons = QHBoxLayout(); buttons.addStretch()
        cancel = QPushButton("Cancelar"); create = QPushButton("Criar projeto")
        cancel.clicked.connect(self.reject); create.clicked.connect(self.accept)
        create.setDefault(True)
        buttons.addWidget(cancel); buttons.addWidget(create)
        layout.addLayout(buttons)

    def update_preset(self, index):
        width, height = self.preset.currentData()
        custom = width is None
        self.width_box.setEnabled(custom); self.height_box.setEnabled(custom)
        if not custom:
            self.width_box.setValue(width); self.height_box.setValue(height)

    def dimensions(self):
        return self.width_box.value(), self.height_box.value()


class Card(QStyledItemDelegate):
    """Desenha cada quadro da linha do tempo como um cartão."""

    def sizeHint(s, o, i):
        return QSize(172, 96)

    def paint(s, p, o, i):
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        r = QRectF(o.rect).adjusted(4, 4, -4, -4)
        sel = bool(o.state & QStyle.State_Selected)
        pen = QPen(QColor(ACC if sel else "#d2d2d9"))
        pen.setWidthF(2.5 if sel else 1)
        p.setPen(pen)
        p.setBrush(Qt.white)
        p.drawRoundedRect(r, 9, 9)
        pm = i.data(Qt.UserRole)
        if pm is not None:
            h = r.height() - 12
            w = h * 16 / 9
            p.drawPixmap(QRectF(r.center().x() - w / 2, r.y() + 6, w, h).toRect(), pm)
        b = QRectF(r.right() - 40, r.y() + 5, 36, 18)
        if sel:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(ACC))
            p.drawRoundedRect(b, 6, 6)
        p.setPen(QColor("#ffffff" if sel else "#6b6b76"))
        f = p.font()
        f.setBold(True)
        p.setFont(f)
        p.drawText(b, Qt.AlignCenter, str(i.row() + 1))
        p.restore()


class Canvas(QWidget):
    def __init__(s, win):
        super().__init__()
        s.w = win
        s.down, s.last, s.pan = False, None, None
        s.sel, s.mv, s.sp, s.buf = None, None, [], None
        s.z, s.px, s.py = 1.0, 0.0, 0.0
        s.setMinimumSize(480, 270)
        s.setCursor(Qt.CrossCursor)
        s.setMouseTracking(True)
        s.hover = None
        s.gesture = None
        s.resize_sel = None
        s.rotate_sel = None
        s.space = False

    def _sel_transform(s):
        rect = QRectF(s.sel["pos"].x(), s.sel["pos"].y(), s.sel["img"].width(), s.sel["img"].height())
        ang = float(s.sel.get("angle", 0.0))
        tr = QTransform()
        tr.translate(rect.center().x(), rect.center().y())
        tr.rotate(ang)
        tr.translate(-rect.center().x(), -rect.center().y())
        return rect, ang, tr

    def _sel_handle_pos(s, k):
        rect, _, tr = s._sel_transform()
        local_handle = QPointF(rect.center().x(), rect.top() - 24.0 / k)
        return tr.map(local_handle)

    # ---- vista (zoom e deslocamento) ----
    def geom(s):
        pw = max(1, int(getattr(s.w.pr, "width", W)))
        ph = max(1, int(getattr(s.w.pr, "height", H)))
        k = min(s.width() / pw, s.height() / ph) * s.z
        return k, (s.width() - pw * k) / 2 + s.px, (s.height() - ph * k) / 2 + s.py

    def pt(s, pos):
        k, ox, oy = s.geom()
        return QPointF((pos.x() - ox) / k, (pos.y() - oy) / k)

    def zoom_by(s, f, pos=None):
        if pos is None:
            pos = QPointF(s.width() / 2, s.height() / 2)
        k, ox, oy = s.geom()
        ix, iy = (pos.x() - ox) / k, (pos.y() - oy) / k
        s.z = min(8.0, max(.2, s.z * f))
        k2, ox2, oy2 = s.geom()
        s.px += pos.x() - (ox2 + ix * k2)
        s.py += pos.y() - (oy2 + iy * k2)
        s.w.zl.setText("%d%%" % round(s.z * 100))
        s.update()

    def reset_view(s):
        s.z, s.px, s.py = 1.0, 0.0, 0.0
        s.w.zl.setText("100%")
        s.update()

    def wheelEvent(s, e):
        s.zoom_by(1.15 if e.angleDelta().y() > 0 else 1 / 1.15, e.position())

    # ---- desenho da tela ----
    def paintEvent(s, e):
        w = s.w
        p = QPainter(s)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.fillRect(s.rect(), QColor(BG))
        pw, ph = w.pr.width, w.pr.height
        k, ox, oy = s.geom()
        p.setPen(QColor("#d6d6dd"))
        p.drawRect(QRectF(ox - .5, oy - .5, pw * k + 1, ph * k + 1))
        p.translate(ox, oy)
        p.scale(k, k)
        bg_mode = getattr(w, "canvas_bg", "white")
        if bg_mode == "gray":
            p.fillRect(0, 0, pw, ph, QColor("#7a7d87"))
        elif bg_mode == "checker":
            cs = 24
            for yy in range(0, ph, cs):
                for xx in range(0, pw, cs):
                    c = QColor("#d8dae0") if ((xx // cs + yy // cs) % 2 == 0) else QColor("#f4f5f8")
                    p.fillRect(xx, yy, min(cs, pw - xx), min(cs, ph - yy), c)
        else:
            p.fillRect(0, 0, pw, ph, QColor("#ffffff"))
        o = w.on
        univ = getattr(w, "universal_view", True)
        for ti, tl in enumerate(w.pr.timelines):
            if not tl.visible or not tl.frames:
                continue
            if not univ and ti != w.pr.active_tl:
                continue
            cur_fi = w.cur if w.cur < len(tl.frames) else (w.cur % len(tl.frames) if tl.loop else -1)
            if o["on"] and getattr(tl, "onion", True) and ti == w.pr.active_tl and not w.playing:
                n = len(tl.frames)
                for d, col, cnt in ((-1, o["cb"], o["back"]), (1, o["cf"], o["fwd"])):
                    for k2 in range(cnt, 0, -1):
                        fi_ghost = w.cur + d * k2
                        if tl.loop and n > 0:
                            fi_ghost %= n
                        if 0 <= fi_ghost < n and fi_ghost != cur_fi:
                            p.setOpacity(o["op"] / 100 / k2)
                            p.drawImage(0, 0, w.ghost(fi_ghost, col, tl, ti))
                p.setOpacity(1)
            fi = w.cur if w.cur < len(tl.frames) else (w.cur % len(tl.frames) if tl.loop else -1)
            if fi < 0:
                continue
            if ti == w.pr.active_tl and fi < len(tl.frames):
                for li, layer in enumerate(tl.frames[fi]):
                    if tl.vis[li]:
                        p.setOpacity(tl.opacity[li])
                        if s.buf is not None and fi == w.cur and li == w.li:
                            comp_layer = layer.copy()
                            qp = QPainter(comp_layer)
                            if w.tool == "er":
                                qp.setCompositionMode(QPainter.CompositionMode_DestinationOut)
                            qp.setOpacity(s.stroke_op())
                            qp.drawImage(0, 0, s.buf)
                            qp.end()
                            p.drawImage(0, 0, comp_layer)
                        else:
                            p.drawImage(0, 0, layer)
                        p.setOpacity(1)
            else:
                p.drawImage(0, 0, tl.compose_frame(w.cur, w.pr.width, w.pr.height))
        if s.sel:
            rect, ang, tr = s._sel_transform()
            if abs(ang) > 1e-4:
                p.save()
                p.setTransform(tr, True)
                p.drawImage(s.sel["pos"], s.sel["img"])
                p.restore()
            else:
                p.drawImage(s.sel["pos"], s.sel["img"])
        if w.grid:
            gp = QPen(QColor(0, 0, 0, 50))
            gp.setCosmetic(True)
            p.setPen(gp)
            for x in range(0, pw + 1, w.gs):
                p.drawLine(QLineF(x, 0, x, ph))
            for y in range(0, ph + 1, w.gs):
                p.drawLine(QLineF(0, y, pw, y))
        dp = QPen(QColor(ACC))
        dp.setCosmetic(True)
        dp.setStyle(Qt.DashLine)
        dp.setWidthF(1.5)
        p.setPen(dp)
        p.setBrush(Qt.NoBrush)
        if s.sel:
            rect, ang, tr = s._sel_transform()
            p.save()
            if abs(ang) > 1e-4:
                p.setTransform(tr, True)
            if "path" in s.sel:
                p.drawPath(s.sel["path"].translated(s.sel["pos"]))
            else:
                p.drawRect(rect)
            if w.tool in ("sel", "lasso"):
                p.setPen(Qt.NoPen); p.setBrush(QColor(ACC))
                p.drawEllipse(rect.bottomRight(), 4/k, 4/k)
                top_mid = QPointF(rect.center().x(), rect.top())
                handle = QPointF(rect.center().x(), rect.top() - 24.0/k)
                p.setPen(QPen(QColor(ACC), 1.5/k)); p.drawLine(top_mid, handle)
                p.setPen(QPen(QColor(ACC), 1.5/k)); p.setBrush(QColor("#ffffff"))
                p.drawEllipse(handle, 7/k, 7/k)
            p.restore()
        elif s.sp and s.mv is None:
            if w.tool == "sel":
                p.drawRect(QRectF(s.sp[0], s.sp[-1]).normalized())
            elif len(s.sp) > 1:
                p.drawPolyline(QPolygonF(s.sp))
        p.end()
        if s.hover is not None and s.pan is None and not w.hand and not w.playing and w.tool in ("pen", "er"):
            q = QPainter(s)
            q.setRenderHint(QPainter.Antialiasing)
            k, ox, oy = s.geom()
            r = w.sz.value() * k / 2
            if w.brush == "Marcador" and w.tool == "pen": r *= 1.2
            q.setPen(QPen(QColor(0, 0, 0, 180), 2))
            q.setBrush(Qt.NoBrush)
            q.drawEllipse(s.hover, r, r)
            q.setPen(QPen(QColor(255, 255, 255, 230), 1))
            q.drawEllipse(s.hover, r, r)
            q.end()

    def leaveEvent(s, e):
        s.hover = None
        s.update()

    # ---- pincéis ----
    def stroke_op(s):
        """Opacidade do traço inteiro: aplicada uma única vez ao compor o buffer do traço."""
        w = s.w
        base = 1.0 if w.tool == "er" else BRUSH_BASE_OP.get(getattr(w, "brush", "Caneta"), 1.0)
        return w.br_op.value() / 100.0 * base

    def _get_stamp(s, kind, radius, color, variant=0):
        """Carimbo opaco do pincel (a transparência é aplicada ao desenhar).
        As variantes evitam que a textura se repita em padrão ao longo do traço."""
        r = max(2, int(round(radius)))
        key = (kind, r, color.rgb() & 0xFFFFFF, variant)
        cache = getattr(s, "_stamp_cache", None)
        if cache is None:
            cache = s._stamp_cache = {}
        cached = cache.get(key)
        if cached is not None and not cached.isNull():
            return cached

        pad = int(r * 0.25) + 6
        size = (r + pad) * 2
        img = QImage(size, size, FMT)
        if img.isNull():
            return img
        img.fill(Qt.transparent)
        p = QPainter(img)
        if not p.isActive():
            return img
        p.setRenderHint(QPainter.Antialiasing)
        base = QColor(color)
        base.setAlpha(255)
        c = QPointF(size / 2.0, size / 2.0)
        rng = random.Random(variant * 7919 + r * 31 + sum(ord(ch) for ch in kind))

        def tint(a):
            q = QColor(base)
            q.setAlphaF(max(0.0, min(1.0, a)))
            return q

        def scatter(n, spread, rlo, rhi, alo, ahi, gauss=False, fall=0.0):
            p.setPen(Qt.NoPen)
            for _ in range(n):
                ang = rng.uniform(0.0, math.tau)
                if gauss:
                    d = min(spread, abs(rng.gauss(0.0, spread * 0.45)))
                else:
                    d = spread * math.sqrt(rng.random())
                al = rng.uniform(alo, ahi) * (1.0 - fall * d / spread)
                p.setBrush(tint(al))
                rad = rng.uniform(rlo, rhi)
                p.drawEllipse(QPointF(c.x() + d * math.cos(ang), c.y() + d * math.sin(ang)), rad, rad)

        def disc(stops, rad):
            g = QRadialGradient(c, rad)
            for pos, a in stops:
                g.setColorAt(pos, tint(a))
            p.setPen(Qt.NoPen)
            p.setBrush(g)
            p.drawEllipse(c, rad, rad)

        if kind == "Lápis":          # grafite: grão fino, borda levemente áspera
            scatter(min(900, max(40, int(r * r * 2.2))), r, 0.5, 0.95, 0.35, 0.9)
        elif kind == "Spray":        # nuvem de gotas, mais densa no centro
            scatter(min(1100, max(60, int(r * r * 1.8))), r, 0.45, 0.85, 0.5, 0.75, gauss=True, fall=0.45)
        elif kind == "Carvão":       # núcleo macio + grãos grossos + falhas do papel
            disc([(0.0, 0.5), (1.0, 0.0)], r * 0.9)
            scatter(max(50, int(r * r * 1.0)), r, 0.8, max(1.4, r * 0.12), 0.5, 1.0)
            p.setCompositionMode(QPainter.CompositionMode_DestinationOut)
            scatter(int(r * r * 0.8), r, 0.7, 1.6, 0.6, 0.95)
        elif kind == "Giz":          # pastel seco: disco cheio de furinhos de papel
            p.setPen(Qt.NoPen)
            p.setBrush(tint(0.95))
            p.drawEllipse(c, r * 0.95, r * 0.95)
            p.setCompositionMode(QPainter.CompositionMode_DestinationOut)
            scatter(max(30, int(r * r * 2.6)), r, 0.7, 1.5, 0.55, 1.0)
        elif kind == "Macio":        # borda bem esfumada, centro cheio
            disc([(0.0, 0.30), (0.5, 0.17), (0.8, 0.05), (1.0, 0.0)], r)
        elif kind == "Aquarela":     # úmido, com a borda um pouco mais escura
            disc([(0.0, 0.07), (0.65, 0.08), (0.9, 0.10), (1.0, 0.0)], r)
        elif kind == "Marcador":     # ponta chata inclinada, cor chapada
            hl, ht = r * 1.25, max(1.5, r * 0.28)
            p.translate(c)
            p.rotate(-45)
            p.setPen(Qt.NoPen)
            p.setBrush(base)
            p.drawRoundedRect(QRectF(-hl, -ht, hl * 2, ht * 2), ht * 0.5, ht * 0.5)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(base)
            p.drawEllipse(c, r, r)

        p.end()
        if len(cache) > 800:
            cache.clear()
        cache[key] = img
        return img

    def seg(s, a, b, pres):
        w = s.w
        if not hasattr(w, "pr") or not w.pr.frames:
            return
        if not (0 <= w.cur < len(w.pr.frames)):
            return
        row = w.pr.frames[w.cur]
        if not (0 <= w.li < len(row)) or not (0 <= w.li < len(w.pr.vis)) or not w.pr.vis[w.li]:
            return
        layer = row[w.li]
        if layer is None or layer.isNull():
            return

        er = w.tool == "er"
        n, br = w.sz.value(), getattr(w, "brush", "Caneta")
        pressure = max(0.05, min(1.0, pres))
        size = max(1.0, n * (pressure if w.press_size.isChecked() else 1.0))

        accum_stroke = (
            (not er)
            and (br in ACCUM_CAPABLE_BRUSHES)
            and hasattr(w, "acc_op")
            and w.acc_op.isChecked()
            and w.br_op.value() < 100
        )
        alpha = w.col.alphaF() * (w.br_op.value() / 100.0 if accum_stroke else 1.0)
        if w.press_op.isChecked():
            alpha *= pressure
        alpha = max(0.0, min(1.0, alpha))

        color = QColor(w.col)
        color.setAlphaF(alpha)

        # Máscaras rasterizadas: não redesenha o caminho inteiro a cada evento.
        if accum_stroke:
            base = getattr(s, "_stroke_base", None)
            stroke_buf = getattr(s, "_stroke_buf", None)
            old_mask = getattr(s, "_stroke_prev_mask", None)
            overlap_acc = getattr(s, "_overlap_acc", None)
            if (base is None or base.isNull() or base.size() != layer.size()
                    or stroke_buf is None or stroke_buf.isNull() or stroke_buf.size() != layer.size()):
                base = s._stroke_base = layer.copy()
                stroke_buf = s._stroke_buf = blank(layer.width(), layer.height())
                old_mask = s._stroke_prev_mask = blank(layer.width(), layer.height())
                overlap_acc = s._overlap_acc = blank(layer.width(), layer.height())
                s._accum_hit_mask = blank(layer.width(), layer.height())
                s._accum_hit_rect = None
                s._accum_pending = []
                s._accum_pending_length = 0.0

            pad = int(size * 1.5) + 12
            dirty = QRectF(a, b).normalized().adjusted(-pad, -pad, pad, pad).toRect().intersected(layer.rect())
            if dirty.isEmpty():
                return

            def draw_mask_segment(image, aa, bb, width, offset=None):
                painter = QPainter(image)
                if not painter.isActive():
                    return
                painter.setRenderHint(QPainter.Antialiasing)
                if offset is not None:
                    painter.translate(-offset)
                pen = QPen(QColor(255, 255, 255, 255))
                pen.setWidthF(width)
                pen.setCapStyle(Qt.RoundCap)
                pen.setJoinStyle(Qt.RoundJoin)
                painter.setPen(pen)
                painter.drawLine(aa, bb)
                painter.end()

            def draw_brush_mask(image, aa, bb, width, offset=None):
                # A cobertura do traço mantém a ponta e a textura de cada pincel.
                if br in ("Caneta", "Nanquim"):
                    if br == "Nanquim":
                        speed = min(1.0, QLineF(aa, bb).length() / max(1.0, width * 1.4))
                        width = max(0.8, width * (1.22 - 0.48 * speed))
                    draw_mask_segment(image, aa, bb, width, offset)
                    return
                painter = QPainter(image)
                if not painter.isActive():
                    return
                painter.setRenderHint(QPainter.Antialiasing)
                if offset is not None:
                    painter.translate(-offset)
                if br == "Caligrafia":
                    ang = math.radians(32)
                    d = QPointF(math.cos(ang) * width * .65, math.sin(ang) * width * .65)
                    pen = QPen(QColor(255, 255, 255, 255))
                    pen.setCapStyle(Qt.FlatCap)
                    pen.setWidthF(max(1.4, width * .1))
                    painter.setPen(pen)
                    steps = max(1, int(QLineF(aa, bb).length() / .6))
                    for i in range(steps + 1):
                        c = aa + (bb - aa) * (i / steps)
                        painter.drawLine(c - d, c + d)
                else:
                    radius = max(2.0, width / 2.0)
                    dist = QLineF(aa, bb).length()
                    step = max(STEP_MIN.get(br, .8), radius * STEP_K.get(br, .2))
                    steps = max(1, int(dist / step))
                    white = QColor(255, 255, 255, 255)
                    for i in range(steps + 1):
                        c = aa + (bb - aa) * (i / steps)
                        variant = (int(c.x() * 13) + int(c.y() * 17)) % 8 if br in TEXTURED_BRUSHES else 0
                        stamp = s._get_stamp(br, radius, white, variant)
                        if stamp is not None and not stamp.isNull():
                            painter.drawImage(QPointF(c.x() - stamp.width() / 2, c.y() - stamp.height() / 2), stamp)
                painter.end()

            # Trechos recentes ainda não contam como uma nova passagem.
            distance = QLineF(a, b).length()
            s._accum_pending.append((QPointF(a), QPointF(b), distance, size))
            s._accum_pending_length += distance
            lag = max(4.0, size * 2.5)
            while s._accum_pending and s._accum_pending_length - s._accum_pending[0][2] >= lag:
                aa, bb, dd, width = s._accum_pending.pop(0)
                draw_brush_mask(old_mask, aa, bb, width)
                s._accum_pending_length -= dd

            # Interseção do segmento atual com tinta antiga. Só a entrada numa
            # região de sobreposição conta; eventos vizinhos não contam de novo.
            hit = blank(dirty.width(), dirty.height())
            draw_brush_mask(hit, a, b, size, dirty.topLeft())
            hp = QPainter(hit)
            if hp.isActive():
                hp.setCompositionMode(QPainter.CompositionMode_DestinationIn)
                hp.drawImage(0, 0, old_mask, dirty.x(), dirty.y(), dirty.width(), dirty.height())
                hp.end()
            previous = s._accum_hit_mask
            fresh = hit.copy()
            fp = QPainter(fresh)
            if fp.isActive():
                fp.setCompositionMode(QPainter.CompositionMode_DestinationOut)
                fp.drawImage(0, 0, previous, dirty.x(), dirty.y(), dirty.width(), dirty.height())
                fp.end()
            # Soma cobertura até 255, com acúmulo mais suave (25% da intensidade anterior).
            ap = QPainter(overlap_acc)
            if ap.isActive():
                ap.setCompositionMode(QPainter.CompositionMode_Plus)
                ap.setOpacity(0.25 * w.br_op.value() / 100.0 * BRUSH_BASE_OP.get(br, 1.0) * (pressure if w.press_op.isChecked() else 1.0))
                ap.drawImage(dirty.topLeft(), fresh)
                ap.end()
            pp = QPainter(previous)
            if pp.isActive():
                pp.setCompositionMode(QPainter.CompositionMode_Source)
                if s._accum_hit_rect is not None:
                    pp.fillRect(s._accum_hit_rect, Qt.transparent)
                pp.drawImage(dirty.topLeft(), hit)
                pp.end()
            s._accum_hit_rect = dirty
            draw_brush_mask(stroke_buf, a, b, size)

            # Junta a cobertura inicial e a acumulada antes de aplicar a cor.
            coverage = blank(dirty.width(), dirty.height())
            cp = QPainter(coverage)
            if cp.isActive():
                cp.setOpacity(w.br_op.value() / 100.0 * BRUSH_BASE_OP.get(br, 1.0) * (pressure if w.press_op.isChecked() else 1.0))
                cp.drawImage(0, 0, stroke_buf, dirty.x(), dirty.y(), dirty.width(), dirty.height())
                cp.setOpacity(1.0)
                cp.setCompositionMode(QPainter.CompositionMode_Plus)
                cp.drawImage(0, 0, overlap_acc, dirty.x(), dirty.y(), dirty.width(), dirty.height())
                cp.setCompositionMode(QPainter.CompositionMode_SourceIn)
                cp.fillRect(coverage.rect(), w.col)
                cp.end()
            lp = QPainter(layer)
            if lp.isActive():
                lp.setClipRect(dirty)
                lp.setCompositionMode(QPainter.CompositionMode_Source)
                lp.drawImage(dirty.topLeft(), base, dirty)
                lp.setCompositionMode(QPainter.CompositionMode_SourceOver)
                lp.drawImage(dirty.topLeft(), coverage)
                lp.end()
            s.update(dirty)
            return
        else:
            target = layer if (s.buf is None or s.buf.isNull()) else s.buf
            p = QPainter(target)
            if not p.isActive():
                return
            p.setRenderHint(QPainter.Antialiasing)

            if er:
                if s.buf is not None and not s.buf.isNull():
                    p.setCompositionMode(QPainter.CompositionMode_Source)
                pen = QPen(QColor(0, 0, 0, round(255 * color.alphaF())))
                pen.setCapStyle(Qt.RoundCap)
                pen.setJoinStyle(Qt.RoundJoin)
                pen.setWidthF(size)
                p.setPen(pen)
                p.drawLine(a, b)
            elif br == "Caneta":
                if s.buf is not None and not s.buf.isNull():
                    p.setCompositionMode(QPainter.CompositionMode_Source)
                pen = QPen(color)
                pen.setCapStyle(Qt.RoundCap)
                pen.setJoinStyle(Qt.RoundJoin)
                pen.setWidthF(size)
                p.setPen(pen)
                p.drawLine(a, b)
            elif br == "Nanquim":
                if s.buf is not None and not s.buf.isNull():
                    p.setCompositionMode(QPainter.CompositionMode_Source)
                dist_ab = QLineF(a, b).length()
                speed = min(1.0, dist_ab / max(1.0, size * 1.4))
                w_pen = max(0.8, size * (1.22 - 0.48 * speed))
                pen = QPen(color)
                pen.setCapStyle(Qt.RoundCap)
                pen.setJoinStyle(Qt.RoundJoin)
                pen.setWidthF(w_pen)
                p.setPen(pen)
                p.drawLine(a, b)
            elif br == "Caligrafia":
                # Ponta chata: varre a pena em passos curtos (sem emendas entre segmentos)
                if s.buf is not None and not s.buf.isNull():
                    p.setCompositionMode(QPainter.CompositionMode_Source)
                ang = math.radians(32)
                half = size * 0.65
                d = QPointF(math.cos(ang) * half, math.sin(ang) * half)
                pen = QPen(color)
                pen.setCapStyle(Qt.FlatCap)
                pen.setWidthF(max(1.4, size * 0.1))
                p.setPen(pen)
                nsteps = max(1, int(QLineF(a, b).length() / 0.6))
                for i in range(nsteps + 1):
                    t = i / nsteps
                    cc = QPointF(a.x() + (b.x() - a.x()) * t, a.y() + (b.y() - a.y()) * t)
                    p.drawLine(cc - d, cc + d)
            else:
                # Pincéis de textura/maciez: carimbos repetidos ao longo do traço
                radius = max(2.0, size / 2.0)
                dist = QLineF(a, b).length()
                step = max(STEP_MIN.get(br, 0.8), radius * STEP_K.get(br, 0.2))
                steps = max(1, int(dist / step))
                nvar = 8 if br in TEXTURED_BRUSHES else 1
                jit = radius * 0.05 if br == "Aquarela" else 0.0
                p.setOpacity(color.alphaF())
                for i in range(steps + 1):
                    t = i / steps
                    stamp = s._get_stamp(br, radius, color, random.randrange(nvar))
                    if stamp is None or stamp.isNull():
                        continue
                    x = a.x() + (b.x() - a.x()) * t + (random.uniform(-jit, jit) if jit else 0.0)
                    y = a.y() + (b.y() - a.y()) * t + (random.uniform(-jit, jit) if jit else 0.0)
                    p.drawImage(QPointF(x - stamp.width() / 2.0, y - stamp.height() / 2.0), stamp)
            p.end()

        pad = int(size * 1.6) + 24
        dirty = QRectF(a, b).normalized().adjusted(-pad, -pad, pad, pad).toRect()
        s.update(dirty)
    # ---- balde de tinta ----
    def flood_fill(s, point):
        # Comparação e expansão em C (Pillow); busca por faixas conectadas.
        from PIL import Image, ImageChops, ImageFilter
        import re
        w = s.w
        img = w.pr.frames[w.cur][w.li]
        width, height = img.width(), img.height()
        x, y = math.floor(point.x()), math.floor(point.y())
        if not (0 <= x < width and 0 <= y < height):
            return
        tol, expansion = w.bucket_tol.value(), w.bucket_expand.value()
        replacement = QColor(w.col)
        src = img.convertToFormat(QImage.Format_RGBA8888)
        pil = Image.frombytes("RGBA", (width, height), bytes(src.bits()),
                              "raw", "RGBA", src.bytesPerLine(), 1)
        # RGB pré-multiplicado evita diferenças invisíveis em pixels transparentes.
        channels = pil.convert("RGBa").split()
        diff = Image.new("L", pil.size, 0)
        for channel in channels:
            value = channel.getpixel((x, y))
            delta = ImageChops.difference(channel, Image.new("L", pil.size, value))
            diff = ImageChops.lighter(diff, delta)
        eligible = diff.point([255 if i <= tol else 0 for i in range(256)])

        # Veda pequenas falhas no contorno antes da busca. Pixels que não
        # correspondem à cor de origem formam uma barreira ligeiramente maior,
        # impedindo que uma fresta de 1-2 px faça o preenchimento escapar.
        gap = getattr(w, "bucket_gap", None)
        gap = gap.value() if gap is not None else 1
        if gap > 0:
            barrier = ImageChops.invert(eligible)
            barrier = barrier.filter(ImageFilter.MaxFilter(2 * gap + 1))
            eligible = ImageChops.invert(barrier)

        todo = bytearray(eligible.tobytes())
        result = bytearray(width * height)
        runs = re.compile(b"\xff+")
        stack = [(x, y)]
        while stack:
            sx, sy = stack.pop()
            row = sy * width
            if not todo[row + sx]:
                continue
            lo = todo.rfind(b"\x00", row, row + sx) + 1
            lo = max(row, lo)
            hi = todo.find(b"\x00", row + sx, row + width)
            if hi < 0:
                hi = row + width
            count = hi - lo
            todo[lo:hi] = b"\x00" * count
            result[lo:hi] = b"\xff" * count
            left, right = lo - row, hi - row
            for ny in (sy - 1, sy + 1):
                if 0 <= ny < height:
                    offset = ny * width
                    for match in runs.finditer(todo, offset + left, offset + right):
                        stack.append((match.start() - offset, ny))
        mask = Image.frombytes("L", pil.size, bytes(result))
        if expansion:
            mask = mask.filter(ImageFilter.MaxFilter(2 * expansion + 1))
        bounds = mask.getbbox()
        if bounds is None:
            return
        # Substitui somente a região preenchida, preservando o restante da camada.
        old = pil.crop(bounds)
        new = Image.composite(Image.new("RGBA", old.size, replacement.getRgb()),
                              old, mask.crop(bounds))
        if ImageChops.difference(old, new).getbbox(alpha_only=False) is None:
            return
        w.push_undo()
        data = new.tobytes()
        patch = QImage(data, new.width, new.height, new.width * 4,
                       QImage.Format_RGBA8888).copy()
        painter = QPainter(img)
        painter.setCompositionMode(QPainter.CompositionMode_Source)
        painter.drawImage(bounds[0], bounds[1], patch)
        painter.end()
        w.dirty = True
        w.refresh_thumb(w.cur)
        s.update()

    # ---- conta-gotas ----
    def sample_color(s, point):
        w = s.w
        only_active = not getattr(w, "universal_view", True)
        comp = w.pr.compose(w.cur, white=False, only_active=only_active)
        x, y = int(point.x()), int(point.y())
        if 0 <= x < comp.width() and 0 <= y < comp.height():
            c = comp.pixelColor(x, y)
            if c.alpha() > 0:
                w.set_color(c)
                w.msg(f"Cor capturada: {c.name(QColor.HexArgb)}")
            else:
                w.msg("Pixel transparente.")

    # ---- seleção ----
    def lift(s, path):
        w = s.w
        br = path.boundingRect().intersected(QRectF(0, 0, w.pr.width, w.pr.height)).toAlignedRect()
        if br.width() < 2 or br.height() < 2:
            return
        layer = w.pr.frames[w.cur][w.li]
        w.push_undo()
        img = QImage(br.size(), FMT)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setClipPath(path.translated(-br.x(), -br.y()))
        p.drawImage(-br.x(), -br.y(), layer)
        p.end()
        q = QPainter(layer)
        q.setClipPath(path)
        q.setCompositionMode(QPainter.CompositionMode_Clear)
        q.fillRect(layer.rect(), Qt.black)
        q.end()
        s.sel = {"img": img, "pos": QPointF(br.topLeft()), "path": path.translated(-br.x(), -br.y())}
        s.update()

    def _bake_angle(s):
        if not s.sel:
            return
        ang = float(s.sel.get("angle", 0.0))
        if abs(ang) <= 1e-4:
            return
        orig = s.sel["img"]
        ow, oh = orig.width(), orig.height()
        center = QPointF(s.sel["pos"].x() + ow / 2.0, s.sel["pos"].y() + oh / 2.0)
        tr = QTransform()
        tr.translate(ow / 2.0, oh / 2.0)
        tr.rotate(ang)
        tr.translate(-ow / 2.0, -oh / 2.0)
        # Compute exact bounding rect of the rotated image so img and path stay aligned
        corners = [tr.map(QPointF(0, 0)), tr.map(QPointF(ow, 0)),
                   tr.map(QPointF(ow, oh)), tr.map(QPointF(0, oh))]
        min_x = min(pt.x() for pt in corners)
        min_y = min(pt.y() for pt in corners)
        max_x = max(pt.x() for pt in corners)
        max_y = max(pt.y() for pt in corners)
        nw = max(1, int(math.ceil(max_x - min_x)))
        nh = max(1, int(math.ceil(max_y - min_y)))
        rot = QImage(nw, nh, FMT)
        rot.fill(Qt.transparent)
        qp = QPainter(rot)
        qp.setRenderHint(QPainter.SmoothPixmapTransform)
        qp.translate(nw / 2.0, nh / 2.0)
        qp.rotate(ang)
        qp.translate(-ow / 2.0, -oh / 2.0)
        qp.drawImage(0, 0, orig)
        qp.end()
        s.sel["img"] = rot
        s.sel["pos"] = center - QPointF(nw / 2.0, nh / 2.0)
        if "path" in s.sel:
            shift = QPointF(nw / 2.0 - ow / 2.0, nh / 2.0 - oh / 2.0)
            t_path = QTransform()
            t_path.translate(nw / 2.0, nh / 2.0)
            t_path.rotate(ang)
            t_path.translate(-ow / 2.0, -oh / 2.0)
            s.sel["path"] = t_path.map(s.sel["path"])
        s.sel["angle"] = 0.0

    def commit(s):
        if s.sel:
            s._bake_angle()
            w = s.w
            p = QPainter(w.pr.frames[w.cur][w.li])
            p.drawImage(s.sel["pos"], s.sel["img"])
            p.end()
            s.sel = None
            w.refresh_thumb(w.cur)
            s.update()

    def discard(s):
        if s.sel:
            s.sel = None
            s.w.refresh_thumb(s.w.cur)
            s.update()

    def copy_sel(s):
        if s.sel:
            s.w.clip = s.sel["img"].copy()
            s.w.msg("Seleção copiada.")

    def cut_sel(s):
        s.copy_sel()
        s.discard()

    def paste(s):
        w = s.w
        if w.clip is None or w.playing:
            return
        s.commit()
        w.set_tool("sel")
        w.push_undo()
        s.sel = {"img": w.clip.copy(), "pos": QPointF(0, 0)}
        s.update()

    def select_all(s):
        if s.w.playing:
            return
        s.w.set_tool("sel")
        path = QPainterPath()
        path.addRect(QRectF(0, 0, s.w.pr.width, s.w.pr.height))
        s.lift(path)

    # ---- mouse e mesa digitalizadora ----
    def begin(s, pos, pres):
        w = s.w
        if w.playing:
            return
        p = s.pt(pos)
        if w.tool in ("pen", "er", "bucket") and not w.pr.vis[w.li]:
            w.msg("Esta camada está oculta. Mostre a camada antes de desenhar nela.")
            QMessageBox.warning(w, "Camada oculta", "Não é possível desenhar em uma camada oculta.\nAtive a visibilidade da camada no painel Camadas.")
            return
        if w.tool == "eyedropper":
            s.sample_color(p)
            return
        if w.tool == "bucket":
            s.commit()
            s.flood_fill(p)
            return
        s.down = True
        if w.tool in ("sel", "lasso"):
            k = s.geom()[0]
            r = s.sel and QRectF(s.sel["pos"].x(), s.sel["pos"].y(),
                                 s.sel["img"].width(), s.sel["img"].height())
            rotate_handle = s._sel_handle_pos(k) if r else QPointF()
            s.rotate_sel = None
            s.resize_sel = None
            s.mv = None
            if r and w.tool in ("sel", "lasso") and QLineF(p, rotate_handle).length() < 14 / k:
                center = r.center()
                start_angle = math.degrees(math.atan2(p.y() - center.y(), p.x() - center.x()))
                s.rotate_sel = (center, start_angle, float(s.sel.get("angle", 0.0)))
            elif r and w.tool in ("sel", "lasso") and QLineF(p, r.bottomRight()).length() < 10 / k:
                s.resize_sel = (QPointF(s.sel["pos"]), s.sel["img"].copy(), s.sel.get("path"))
            elif r and r.contains(p):
                s.mv = (p, QPointF(s.sel["pos"]))
            else:
                s.commit()
                s.sp = [p]
            return
        s.commit()
        w.push_undo()
        accum_active = (
            (w.tool == "pen")
            and (getattr(w, "brush", "Caneta") in ACCUM_CAPABLE_BRUSHES)
            and hasattr(w, "acc_op")
            and w.acc_op.isChecked()
            and w.br_op.value() < 100
        )
        s._stroke_buf = None
        s._stroke_base = None
        s._stroke_prev_mask = None
        s._overlap_acc = None
        s._accum_old_path = None
        s._accum_pending = []
        s._accum_pending_length = 0.0
        s.buf = blank(w.pr.width, w.pr.height) if (w.tool in ("pen", "er") and not accum_active) else None
        s.last = p
        s.seg(p, p + QPointF(.01, 0), pres)

    def drag(s, pos, pres):
        if not s.down:
            return
        p = s.pt(pos)
        if s.w.tool in ("sel", "lasso"):
            if s.rotate_sel:
                center, start_angle, base_angle = s.rotate_sel
                delta = math.degrees(math.atan2(p.y() - center.y(), p.x() - center.x())) - start_angle
                s.sel["angle"] = base_angle + delta
            elif s.resize_sel:
                origin, img, path = s.resize_sel
                width = max(1, min(s.w.pr.width * 2, round(p.x() - origin.x())))
                height = max(1, min(s.w.pr.height * 2, round(p.y() - origin.y())))
                s.sel["img"] = img.scaled(width, height, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                if path is not None:
                    s.sel["path"] = QTransform.fromScale(width / img.width(), height / img.height()).map(path)
            elif s.mv:
                s.sel["pos"] = s.mv[1] + (p - s.mv[0])
            else:
                s.sp.append(p)
            s.update()
            return
        s.seg(s.last, p, pres)
        s.last = p

    def finish(s):
        if not s.down:
            return
        s.down = False
        w = s.w
        if w.tool in ("sel", "lasso"):
            if s.rotate_sel:
                s.rotate_sel = None
            elif s.resize_sel:
                s.resize_sel = None
            elif s.mv:
                s.mv = None
            elif s.sp:
                path = QPainterPath()
                if w.tool == "sel":
                    path.addRect(QRectF(s.sp[0], s.sp[-1]).normalized())
                elif len(s.sp) > 2:
                    path.addPolygon(QPolygonF(s.sp))
                    path.closeSubpath()
                s.sp = []
                if not path.isEmpty():
                    s.lift(path)
            s.update()
            return
        s._stroke_buf = None
        s._stroke_base = None
        if s.buf is not None:
            q = QPainter(w.pr.frames[w.cur][w.li])
            if w.tool == "er":
                q.setCompositionMode(QPainter.CompositionMode_DestinationOut)
            q.setOpacity(s.stroke_op())
            q.drawImage(0, 0, s.buf)
            q.end()
            s.buf = None
        w.refresh_thumb(w.cur)

    def start_gesture(s, pos, mods):
        ctrl = bool(mods & Qt.ControlModifier)
        alt = bool(mods & Qt.AltModifier)
        # Espaço é acompanhado pelo filtro global de teclado (cv.space).
        if ctrl and s.space:
            s.gesture = ("zoom", pos, pos, s.z)
            return True
        if ctrl and alt and s.w.tool in ("pen", "er"):
            s.gesture = ("size", pos, pos, s.w.sz.value())
            return True
        return False

    def move_gesture(s, pos):
        kind, origin, last, initial = s.gesture
        dx = pos.x() - origin.x()
        if kind == "size":
            s.w.sz.setValue(round(initial + dx * .25))
        elif kind == "zoom":
            target = max(.2, min(8.0, initial * (1.01 ** dx)))
            if s.z > 0:
                s.zoom_by(target / s.z, origin)
        s.gesture = (kind, origin, pos, initial)

    def mousePressEvent(s, e):
        if e.button() == Qt.LeftButton and s.start_gesture(e.position(), e.modifiers()):
            return
        if e.button() == Qt.LeftButton and s.w.hand:
            s.pan = e.position()
            s.setCursor(Qt.ClosedHandCursor)
        elif e.button() == Qt.LeftButton:
            s.begin(e.position(), 1.0)
        elif e.button() in (Qt.MiddleButton, Qt.RightButton):
            s.pan = e.position()
            s.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(s, e):
        s.hover = e.position()
        s.update()
        if s.gesture:
            s.move_gesture(e.position())
        elif s.pan is not None:
            d = e.position() - s.pan
            s.px += d.x()
            s.py += d.y()
            s.pan = e.position()
        else:
            s.drag(e.position(), 1.0)

    def mouseReleaseEvent(s, e):
        if s.gesture:
            s.gesture = None
        elif s.pan is not None:
            s.pan = None
            s.setCursor(Qt.OpenHandCursor if s.w.hand else (Qt.BlankCursor if s.w.tool in ("pen", "er") else Qt.CrossCursor))
        else:
            s.finish()

    def tabletEvent(s, e):
        t, pres = e.type(), max(e.pressure(), .05)
        s.hover = e.position()
        if t == QEvent.Type.TabletPress:
            if s.start_gesture(e.position(), e.modifiers()): pass
            elif s.w.hand: s.pan = e.position()
            else: s.begin(e.position(), pres)
        elif t == QEvent.Type.TabletMove:
            if s.gesture: s.move_gesture(e.position())
            elif s.pan is not None:
                d = e.position() - s.pan
                s.px += d.x()
                s.py += d.y()
                s.pan = e.position()
            else: s.drag(e.position(), pres)
        elif t == QEvent.Type.TabletRelease:
            if s.gesture: s.gesture = None
            elif s.pan is not None: s.pan = None
            else: s.finish()
        s.update()
        e.accept()


class Keys(QObject):
    """Captura as teclas na janela inteira, não importa qual widget tem o foco."""

    def __init__(s, w):
        super().__init__(w)
        s.w = w

    def eventFilter(s, o, e):
        if QApplication.activeWindow() is not s.w:
            return False
        if e.type() == QEvent.Type.KeyRelease and e.key() in (Qt.Key_Space, Qt.Key_Control, Qt.Key_Alt):
            if not e.isAutoRepeat():
                if e.key() == Qt.Key_Space: s.w.cv.space = False
                if e.key() == Qt.Key_Space and s.w.hand: s.w.set_hand(False)
            return False
        if e.type() != QEvent.Type.KeyPress: return False
        fw = QApplication.focusWidget()
        if isinstance(fw, QLineEdit) and not fw.isReadOnly():
            return False            # digitando um nome de camada, por exemplo
        return s.w.on_key(e)


class OnionDlg(QDialog):
    def __init__(s, w):
        super().__init__(w)
        s.w = w
        s.setWindowTitle("Papel de seda")
        s.setMinimumWidth(340)
        o = w.on
        g = QGridLayout(s)
        g.setSpacing(10)
        s.chk = QCheckBox("Ativar papel de seda")
        s.chk.setChecked(o["on"])
        s.chk.toggled.connect(w.set_onion)
        g.addWidget(s.chk, 0, 0, 1, 3)
        rows = (("Quadros anteriores", "back", "cb"), ("Quadros seguintes", "fwd", "cf"))
        for r, (lab, kn, kc) in enumerate(rows, 1):
            g.addWidget(QLabel(lab), r, 0)
            sp = QSpinBox()
            sp.setRange(0, 5)
            sp.setValue(o[kn])
            sp.valueChanged.connect(lambda v, kn=kn: w.onion_set(kn, v))
            g.addWidget(sp, r, 1)
            b = QPushButton()
            b.setFixedSize(40, 28)
            s.paint(b, o[kc])
            b.clicked.connect(lambda *_, kc=kc, b=b: s.pick(kc, b))
            g.addWidget(b, r, 2)
        g.addWidget(QLabel("Intensidade"), 3, 0)
        sl = QSlider(Qt.Horizontal)
        sl.setRange(5, 90)
        sl.setValue(o["op"])
        sl.valueChanged.connect(lambda v: w.onion_set("op", v))
        g.addWidget(sl, 3, 1, 1, 2)

    def paint(s, b, c):
        b.setStyleSheet("background:%s;border:2px solid #dcdce2;border-radius:7px" % c.name())

    def pick(s, kc, b):
        c = QColorDialog.getColor(s.w.on[kc], s)
        if c.isValid():
            s.w.onion_set(kc, c)
            s.paint(b, c)


class ColorWheel(QWidget):
    """Roda de matiz com triângulo HSV responsivo e seleção por arraste."""
    changed = __import__('PySide6.QtCore', fromlist=['Signal']).Signal(QColor)

    def __init__(s, color, parent=None):
        super().__init__(parent)
        h, sat, val, _ = color.getHsvF()
        s.h, s.sat, s.val = max(0, h), sat, val
        s.setMinimumSize(250, 250)
        s.setMouseTracking(True)
        s._drag_mode = None

    def geometry_parts(s):
        c = QPointF(s.width()/2, s.height()/2)
        r = min(s.width(), s.height())/2-9
        return c, r

    def triangle(s):
        c, r = s.geometry_parts()
        rad = r * .69
        return (QPointF(c.x(), c.y()-rad),
                QPointF(c.x()-rad*.866, c.y()+rad*.5),
                QPointF(c.x()+rad*.866, c.y()+rad*.5))

    def barycentric(s, p, a, b, c):
        v0=b-a; v1=c-a; v2=p-a
        den=v0.x()*v1.y()-v1.x()*v0.y()
        if abs(den)<1e-8: return (1,0,0)
        wb=(v2.x()*v1.y()-v1.x()*v2.y())/den
        wc=(v0.x()*v2.y()-v2.x()*v0.y())/den
        return 1-wb-wc, wb, wc

    def paintEvent(s, e):
        p=QPainter(s); p.setRenderHint(QPainter.Antialiasing)
        center,r=s.geometry_parts()
        grad=QConicalGradient(center, 0)
        for i in range(25): grad.setColorAt(i/24, QColor.fromHsvF(i/24,1,1))
        p.setPen(Qt.NoPen); p.setBrush(QBrush(grad)); p.drawEllipse(center,r,r)
        p.setBrush(s.palette().window().color()); p.drawEllipse(center,r-13,r-13)
        a,b,c=s.triangle(); poly=QPolygonF([a,b,c])
        path=QPainterPath(); path.addPolygon(poly)
        # Renderização por gradientes do Qt: evita gerar uma imagem pixel a pixel
        # a cada movimento do mouse, deixando a roda responsiva durante o arraste.
        p.save()
        p.setClipPath(path)
        base = QLinearGradient(b, c)
        base.setColorAt(0.0, QColor(255, 255, 255))
        base.setColorAt(1.0, QColor(0, 0, 0))
        p.fillPath(path, QBrush(base))
        hue = QColor.fromHsvF(s.h, 1.0, 1.0)
        mid = QPointF((b.x()+c.x())/2, (b.y()+c.y())/2)
        overlay = QLinearGradient(a, mid)
        overlay.setColorAt(0.0, QColor(hue.red(), hue.green(), hue.blue(), 255))
        overlay.setColorAt(1.0, QColor(hue.red(), hue.green(), hue.blue(), 0))
        p.fillPath(path, QBrush(overlay))
        p.restore()
        ang=s.h*math.tau
        hp=center+QPointF(math.cos(ang)*(r-6),-math.sin(ang)*(r-6))
        p.setBrush(Qt.NoBrush); p.setPen(QPen(QColor('black'),3)); p.drawEllipse(hp,6,6)
        p.setPen(QPen(QColor('white'),1.5)); p.drawEllipse(hp,6,6)
        wa=s.sat*s.val; wb=(1-s.sat)*s.val; wc=1-s.val
        cp=QPointF(a.x()*wa+b.x()*wb+c.x()*wc,a.y()*wa+b.y()*wb+c.y()*wc)
        p.setPen(QPen(QColor('black'),3)); p.drawEllipse(cp,6,6)
        p.setPen(QPen(QColor('white'),1.5)); p.drawEllipse(cp,6,6)
        p.end()

    def choose(s,pos,mode=None):
        center,r=s.geometry_parts(); d=pos-center
        a,b,c=s.triangle()
        if mode is None:
            mode='hue' if abs(math.hypot(d.x(),d.y())-(r-6)) < 20 else 'triangle'
        if mode == 'hue':
            # Durante o arraste, usa o ângulo mesmo se o cursor sair alguns pixels do anel.
            if math.hypot(d.x(), d.y()) > 0.001:
                s.h=(math.atan2(-d.y(),d.x())/math.tau)%1
        else:
            wa,wb,wc=s.barycentric(pos,a,b,c)
            # Mantém o cursor dentro do triângulo quando o usuário arrasta além da borda.
            vals=[max(0.0,wa),max(0.0,wb),max(0.0,wc)]
            total=sum(vals) or 1.0
            wa,wb,wc=[v/total for v in vals]
            # Topo = matiz puro, esquerda = branco, base direita = preto.
            s.val=max(0.0,min(1.0,wa+wb))
            s.sat=0.0 if s.val < 1e-6 else max(0.0,min(1.0,wa/s.val))
        s.changed.emit(QColor.fromHsvF(s.h,s.sat,s.val)); s.update()

    def mousePressEvent(s,e):
        if e.button() == Qt.LeftButton:
            center, r = s.geometry_parts()
            distance = QLineF(center, e.position()).length()
            # A faixa inteira do anel é selecionável, não apenas uma linha fina.
            if r-19 <= distance <= r+2:
                s._drag_mode = 'hue'
            else:
                s._drag_mode = 'triangle'
            s.grabMouse()
            s.choose(e.position(), s._drag_mode)
            e.accept()

    def mouseMoveEvent(s,e):
        if s._drag_mode:
            s.choose(e.position(), s._drag_mode)
            e.accept()

    def mouseReleaseEvent(s,e):
        if e.button() == Qt.LeftButton and s._drag_mode:
            s._drag_mode = None
            s.releaseMouse()
            e.accept()


class ColorPicker(QDialog):
    def __init__(s, color, parent=None, recent=None, palettes=None):
        super().__init__(parent); s.setWindowTitle('Quadro — Cor')
        s.recent = list(recent or [])
        s.palettes = {k: list(v) for k, v in (palettes or {}).items()}
        s.color = QColor(color); s.busy = False
        v = QVBoxLayout(s); s.wheel = ColorWheel(color); v.addWidget(s.wheel)
        s.wheel.changed.connect(s.from_wheel)
        s.val = QSlider(Qt.Horizontal); s.val.setRange(0, 100); s.val.setValue(round(color.valueF()*100))
        v.addWidget(QLabel('Luminosidade')); v.addWidget(s.val)
        s.alpha = QSlider(Qt.Horizontal); s.alpha.setRange(0, 100); s.alpha.setValue(round(color.alphaF()*100))
        v.addWidget(QLabel('Opacidade da cor')); v.addWidget(s.alpha)
        s.hex = QLineEdit(color.name(QColor.HexArgb)); v.addWidget(s.hex)
        s.preview = QLabel(); s.preview.setMinimumHeight(30); v.addWidget(s.preview)
        s.val.valueChanged.connect(s.update_from_sliders); s.alpha.valueChanged.connect(s.update_from_sliders)
        s.hex.editingFinished.connect(s.from_hex)
        if s.recent:
            v.addWidget(QLabel('Cores recentes'))
            rrow = QHBoxLayout()
            for hx in s.recent[:8]:
                qc = QColor(hx)
                b = QPushButton()
                b.setFixedSize(24, 24)
                b.setToolTip(hx)
                b.setStyleSheet('background:%s;border:1px solid #888;border-radius:12px' % qc.name())
                b.clicked.connect(lambda *_, qc=qc: (setattr(s, 'color', qc), s.accept()))
                rrow.addWidget(b)
            rrow.addStretch()
            v.addLayout(rrow)
        row = QHBoxLayout(); v.addLayout(row)
        for text, fn in [('Cancelar', s.reject), ('Aplicar', s.accept)]:
            b = QPushButton(text); b.clicked.connect(fn); row.addWidget(b)
        s.preview_color()

    def preview_color(s):
        s.preview.setStyleSheet('background:rgba(%d,%d,%d,%d);border:1px solid #888' % (s.color.red(),s.color.green(),s.color.blue(),s.color.alpha()))

    def from_wheel(s, c):
        s.color=QColor(c); s.val.blockSignals(True); s.val.setValue(round(c.valueF()*100)); s.val.blockSignals(False)
        s.color.setAlphaF(s.alpha.value()/100)
        s.hex.setText(s.color.name(QColor.HexArgb)); s.preview_color()

    def update_from_sliders(s, *args):
        s.wheel.val=s.val.value()/100
        s.color=QColor.fromHsvF(s.wheel.h,s.wheel.sat,s.wheel.val,s.alpha.value()/100)
        s.hex.setText(s.color.name(QColor.HexArgb)); s.preview_color(); s.wheel.update()

    def from_hex(s):
        c=QColor(s.hex.text())
        if not c.isValid(): s.hex.setText(s.color.name(QColor.HexArgb)); return
        h,sat,val,_=c.getHsvF()
        if h>=0: s.wheel.h=h
        s.wheel.sat=sat; s.wheel.val=val
        s.val.blockSignals(True); s.val.setValue(round(val*100)); s.val.blockSignals(False)
        s.alpha.blockSignals(True); s.alpha.setValue(round(c.alphaF()*100)); s.alpha.blockSignals(False)
        s.color=c; s.wheel.update(); s.preview_color()


class PaletteDialog(QDialog):
    def __init__(s, parent, palettes, current_color):
        super().__init__(parent)
        s.setWindowTitle("Paletas de cores")
        s.setMinimumWidth(420)
        s.palettes = {k: list(v) for k, v in (palettes or {}).items()}
        if not s.palettes:
            s.palettes = {k: list(v) for k, v in DEFAULT_PALETTES.items()}
        s.current_color = QColor(current_color)
        s.chosen = None

        lay = QVBoxLayout(s)
        top = QHBoxLayout()
        s.combo = QComboBox()
        s.combo.setMaxVisibleItems(8)
        s.combo.view().setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        s.combo.addItems(list(s.palettes.keys()))
        s.combo.currentTextChanged.connect(s.refresh_swatches)
        top.addWidget(QLabel("Paleta:"))
        top.addWidget(s.combo, 1)
        b_new = QPushButton("Nova")
        b_new.clicked.connect(s.new_palette)
        b_del = QPushButton("Excluir")
        b_del.clicked.connect(s.del_palette)
        top.addWidget(b_new)
        top.addWidget(b_del)
        lay.addLayout(top)

        s.grid_w = QWidget()
        s.grid = QGridLayout(s.grid_w)
        lay.addWidget(s.grid_w)

        actions = QHBoxLayout()
        b_add = QPushButton("Salvar cor atual na paleta")
        b_add.clicked.connect(s.add_current_color)
        actions.addWidget(b_add)
        actions.addStretch()
        b_ok = QPushButton("Fechar")
        b_ok.clicked.connect(s.accept)
        actions.addWidget(b_ok)
        lay.addLayout(actions)
        s.refresh_swatches(s.combo.currentText())

    def refresh_swatches(s, name):
        while s.grid.count():
            item = s.grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        colors = s.palettes.get(name, [])
        for i, hx in enumerate(colors):
            qc = QColor(hx)
            b = QPushButton(hx)
            b.setStyleSheet("background:%s;color:%s;padding:6px;border:1px solid #888;border-radius:6px" % (
                qc.name(), "#fff" if qc.lightness() < 128 else "#111"))
            b.clicked.connect(lambda *_, qc=qc: (setattr(s, "chosen", qc), s.accept()))
            s.grid.addWidget(b, i // 3, i % 3)

    def new_palette(s):
        name, ok = QInputDialog.getText(s, "Nova paleta", "Nome da paleta:")
        name = name.strip()
        if ok and name:
            if name not in s.palettes:
                s.palettes[name] = [s.current_color.name()]
                s.combo.addItem(name)
            s.combo.setCurrentText(name)
            s.refresh_swatches(name)

    def del_palette(s):
        name = s.combo.currentText()
        if len(s.palettes) <= 1 or name not in s.palettes:
            return
        del s.palettes[name]
        s.combo.clear()
        s.combo.addItems(list(s.palettes.keys()))
        s.combo.view().setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        s.refresh_swatches(s.combo.currentText())

    def add_current_color(s):
        name = s.combo.currentText()
        if not name:
            return
        hx = s.current_color.name()
        lst = s.palettes.setdefault(name, [])
        if hx not in lst:
            lst.append(hx)
        s.refresh_swatches(name)


class Gallery(QDialog):
    """Lista os projetos salvos em ~/Quadro/Projetos."""

    def __init__(s, w):
        super().__init__(w)
        s.w = w
        s.setWindowTitle("Quadro")
        s.setWindowIcon(app_icon())
        s.resize(1100, 700)
        outer = QHBoxLayout(s); outer.setContentsMargins(0, 0, 0, 0)
        side = QFrame(); side.setObjectName('panel'); side.setFixedWidth(220)
        nav = QVBoxLayout(side); nav.setContentsMargins(18, 24, 18, 18)
        title = QLabel('Quadro'); title.setStyleSheet('font-size:28px;font-weight:bold;'); nav.addWidget(title)
        sub = QLabel(f'v{APP_VERSION}\nCriado por {APP_AUTHOR}'); sub.setStyleSheet('color:#6b6b76;font-size:12px;'); nav.addWidget(sub)
        nav.addSpacing(24)
        b = QPushButton('＋  Novo projeto'); b.clicked.connect(s.do_new); nav.addWidget(b)
        b = QPushButton('Projetos locais'); b.clicked.connect(s.fill); nav.addWidget(b)
        b = QPushButton('Abrir arquivo...'); b.clicked.connect(s.browse); nav.addWidget(b)
        nav.addStretch()
        b = QPushButton('Aparência'); b.clicked.connect(s.appearance); nav.addWidget(b)
        b = QPushButton('Sair'); b.clicked.connect(s.reject); nav.addWidget(b)
        outer.addWidget(side)
        main = QVBoxLayout(); main.setContentsMargins(30, 24, 30, 24); outer.addLayout(main, 1)
        title = QLabel('Seus projetos'); title.setStyleSheet('font-size:24px;font-weight:bold;'); main.addWidget(title)
        s.search = QLineEdit(); s.search.setPlaceholderText('Buscar projeto...'); main.addWidget(s.search)
        s.lst = QListWidget(); s.lst.setObjectName('gal'); s.lst.setViewMode(QListWidget.IconMode)
        s.lst.setIconSize(QSize(200, 112)); s.lst.setResizeMode(QListWidget.Adjust)
        s.lst.setMovement(QListWidget.Static); s.lst.setSpacing(12)
        s.lst.itemDoubleClicked.connect(lambda *_: s.do_open()); main.addWidget(s.lst, 1)
        s.search.textChanged.connect(s.filter_projects)
        row = QHBoxLayout(); main.addLayout(row)
        for t, f in [('Abrir', s.do_open), ('Excluir', s.do_rm)]:
            b = QPushButton(t); b.clicked.connect(lambda *_, f=f: f()); row.addWidget(b)
        row.addStretch()
        b_upd = QPushButton('Buscar atualizações'); b_upd.clicked.connect(s.check_updates); row.addWidget(b_upd)
        b_gh = QPushButton('GitHub'); b_gh.clicked.connect(s.open_github); row.addWidget(b_gh)
        s.fill()

    def filter_projects(s, text):
        for i in range(s.lst.count()):
            it = s.lst.item(i); it.setHidden(text.lower() not in it.text().lower())

    def open_github(s):
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl(GITHUB_REPO))

    def check_updates(s):
        import urllib.request
        from PySide6.QtGui import QDesktopServices
        try:
            req = urllib.request.Request(GITHUB_RELEASES_API, headers={"User-Agent": "Quadro-App"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            tag = str(data.get("tag_name", "")).lstrip("vV")
            url = data.get("html_url") or GITHUB_REPO
            if tag and tag != APP_VERSION:
                r = QMessageBox.question(
                    s, "Atualização disponível",
                    f"Nova versão {tag} encontrada (atual: {APP_VERSION}).\nDeseja abrir a página de download no GitHub?",
                    QMessageBox.Yes | QMessageBox.No
                )
                if r == QMessageBox.Yes:
                    QDesktopServices.openUrl(QUrl(url))
            else:
                QMessageBox.information(s, "Atualizações", f"Você já está na versão mais recente (v{APP_VERSION}).")
        except Exception as ex:
            r = QMessageBox.question(
                s, "Atualizações",
                f"Não foi possível verificar atualizações agora ({ex}).\nDeseja abrir o repositório no GitHub?",
                QMessageBox.Yes | QMessageBox.No
            )
            if r == QMessageBox.Yes:
                QDesktopServices.openUrl(QUrl(GITHUB_REPO))

    def browse(s):
        p, _ = QFileDialog.getOpenFileName(s, 'Abrir projeto', proj_dir(), 'Quadro (*.quadro)')
        if p and s.w.ask_save():
            s.w.open_path(p)
            if s.w.file == p: s.accept()

    def appearance(s):
        m = QMenu(s); m.addAction('Tema claro', lambda: s.w.set_dark(False))
        m.addAction('Tema escuro', lambda: s.w.set_dark(True))
        m.addAction('Cor da interface...', s.w.pick_accent)
        m.exec(QCursor.pos())

    def fill(s):
        s.lst.clear()
        files = glob.glob(os.path.join(proj_dir(), "*.quadro"))
        for f in sorted(files, key=os.path.getmtime, reverse=True):
            try:
                with zipfile.ZipFile(f) as z:
                    n = json.loads(z.read("meta.json"))["n"]
                    pm = QPixmap()
                    if "thumb.png" in z.namelist():
                        pm.loadFromData(z.read("thumb.png"))
            except Exception:
                continue
            it = QListWidgetItem(QIcon(pm), "%s\n%d quadros" % (os.path.basename(f)[:-7], n))
            it.setData(Qt.UserRole, f)
            s.lst.addItem(it)

    def do_new(s):
        if not s.w.ask_save():
            return
        dlg = NewProjectDialog(s)
        if dlg.exec() == QDialog.Accepted:
            width, height = dlg.dimensions()
            s.w.adopt(Project(width, height))
            s.accept()

    def do_open(s):
        it = s.lst.currentItem()
        if it is not None and s.w.ask_save():
            s.w.open_path(it.data(Qt.UserRole))
            s.accept()

    def do_rm(s):
        it = s.lst.currentItem()
        if it is None:
            return
        f = it.data(Qt.UserRole)
        if QMessageBox.question(s, "Excluir projeto",
                                "Excluir %s para sempre?" % os.path.basename(f)) == QMessageBox.Yes:
            try:
                os.remove(f)
            except OSError as ex:
                QMessageBox.warning(s, "Erro", str(ex))
            if s.w.file == f:
                s.w.file = None
                s.w.dirty = True
            s.fill()


class Win(QMainWindow):
    def __init__(s):
        super().__init__()
        s._dirty = False
        s.pr = Project()
        s.cur = s.li = 0
        s.hand = False
        prefs = QSettings('Quadro', 'Quadro')
        s.dark = prefs.value('dark', False, type=bool)
        global ACC
        saved_accent = prefs.value('accent', ACC)
        if QColor(saved_accent).isValid(): ACC = saved_accent
        s.tool, s.col, s.brush = "pen", QColor("#1b1b1f"), "Caneta"
        s.playing, s.grid, s.gs, s.clip = False, False, 40, None
        s.universal_view = True
        s.canvas_bg = prefs.value("canvas_bg", "white")
        if s.canvas_bg not in ("white", "gray", "checker"):
            s.canvas_bg = "white"
        s.undo, s.redo, s.cache = [], [], {}
        raw_recent = prefs.value("recent_colors", ["#1b1b1f", "#ff3b30", "#ffd60a", "#34c759", "#0a84ff", "#ffffff"])
        s.recent_colors = [c for c in (raw_recent or []) if QColor(c).isValid()][:12]
        raw_palettes = prefs.value("palettes", None)
        try:
            loaded = json.loads(raw_palettes) if isinstance(raw_palettes, str) else (dict(raw_palettes) if raw_palettes else {})
        except Exception:
            loaded = {}
        s.palettes = {k: list(v) for k, v in DEFAULT_PALETTES.items()}
        for k, v in loaded.items():
            if isinstance(v, (list, tuple)) and v:
                s.palettes[k] = list(v)
        s.file, s.dirty, s.odlg = None, False, None
        s.on = dict(on=True, back=1, fwd=1, cb=QColor("#ff3b30"),
                    cf=QColor("#34c759"), op=35)

        s.timer = QTimer(s)
        s.timer.timeout.connect(s.tick)
        s.player = QMediaPlayer()
        s.aout = QAudioOutput()
        s.player.setAudioOutput(s.aout)
        s.zl = QLabel("100%")
        s.statusBar().addPermanentWidget(s.zl)
        s.cv = Canvas(s)

        root = QWidget()
        root.setObjectName("root")
        s.setCentralWidget(root)
        v = QVBoxLayout(root)
        v.setContentsMargins(12, 10, 12, 8)
        v.setSpacing(10)

        # ---- barra superior ----
        top = QHBoxLayout()
        s.info_lbl = QLabel()
        s.spin = QSpinBox()
        s.spin.setRange(1, 60)
        s.spin.setValue(12)
        s.spin.setFocusPolicy(Qt.NoFocus)
        s.spin.lineEdit().setFocusPolicy(Qt.NoFocus)   # senão o campo rouba os atalhos
        s.spin.lineEdit().setReadOnly(True)
        s.spin.valueChanged.connect(s.fps_changed)
        s.b_onion = s.tbtn("onion", "Papel de seda (O)", s.open_onion, True)
        s.b_onion.setChecked(True)
        s.b_grid = s.tbtn("grid", "Grade (G)", lambda: s.set_grid(s.b_grid.isChecked()), True)
        s.b_tl_panel = s.tbtn("film", "Painel de Timelines", lambda: s.tlp.setVisible(s.b_tl_panel.isChecked()), True)
        s.b_lay = s.tbtn("layers", "Camadas", lambda: s.lp.setVisible(s.b_lay.isChecked()), True)
        s.b_undo = s.tbtn("undo", "Desfazer (Ctrl+Z)", lambda: s.swap(s.undo, s.redo))
        s.b_redo = s.tbtn("redo", "Refazer (Ctrl+Y)", lambda: s.swap(s.redo, s.undo))
        top.addWidget(s.info_lbl)
        top.addStretch()
        top.addWidget(QLabel("Timeline"))
        s.tl_combo = QComboBox()
        s.tl_combo.setFocusPolicy(Qt.NoFocus)
        s.tl_combo.setMinimumWidth(140)
        s.tl_combo.currentIndexChanged.connect(s.switch_timeline)
        top.addWidget(s.tl_combo)
        s.b_univ = QPushButton("Visão universal")
        s.b_univ.setCheckable(True)
        s.b_univ.setChecked(True)
        s.b_univ.setFocusPolicy(Qt.NoFocus)
        s.b_univ.setToolTip("Exibe e reproduz todas as timelines juntas (mesmo além do número de quadros da timeline atual)")
        s.b_univ.toggled.connect(s.set_universal_view)
        top.addWidget(s.b_univ)
        s.b_tl_add = QPushButton("+ TL")
        s.b_tl_add.setFocusPolicy(Qt.NoFocus)
        s.b_tl_add.setToolTip("Nova timeline com camadas próprias")
        s.b_tl_add.clicked.connect(lambda: s.add_timeline(False))
        top.addWidget(s.b_tl_add)
        s.b_tl_dup = QPushButton("Dup TL")
        s.b_tl_dup.setFocusPolicy(Qt.NoFocus)
        s.b_tl_dup.setToolTip("Duplicar timeline atual")
        s.b_tl_dup.clicked.connect(lambda: s.add_timeline(True))
        top.addWidget(s.b_tl_dup)
        s.b_tl_menu = QPushButton("⋮")
        s.b_tl_menu.setFocusPolicy(Qt.NoFocus)
        s.b_tl_menu.setFixedWidth(30)
        s.b_tl_menu.setToolTip("Opções da timeline (renomear, loop, visibilidade, excluir)")
        s.b_tl_menu.clicked.connect(s.timeline_menu)
        top.addWidget(s.b_tl_menu)
        top.addWidget(QLabel("Quadros/s"))
        top.addWidget(s.spin)
        for b in (s.b_onion, s.b_grid, s.b_tl_panel, s.b_lay, s.b_undo, s.b_redo):
            top.addWidget(b)
        v.addLayout(top)

        # ---- painel de ferramentas ----
        pan = QFrame()
        pan.setObjectName("panel")
        pan.setMinimumWidth(185)
        pan.setMaximumWidth(220)
        pl = QVBoxLayout(pan)
        pl.setContentsMargins(8, 12, 8, 12)
        pl.setSpacing(8)
        g0 = QGridLayout()
        g0.setSpacing(4)
        s.tbs = {}
        tools = (("pen", "pen", "Pincel (B)"), ("er", "eraser", "Borracha (E)"),
                 ("bucket", "fill", "Balde de tinta (F)"),
                 ("eyedropper", "eyedropper", "Conta-gotas (I)"),
                 ("sel", "select", "Seleção retangular (V)"), ("lasso", "lasso", "Laço (L)"))
        for n, (t, ic, tip) in enumerate(tools):
            b = s.tbtn(ic, tip, lambda t=t: s.set_tool(t), True)
            s.tbs[t] = b
            g0.addWidget(b, n // 2, n % 2)
        s.tbs["pen"].setChecked(True)
        pl.addLayout(g0)
        s.cb = QComboBox()
        s.cb.addItems(BR)
        s.cb.setFocusPolicy(Qt.NoFocus)
        s.cb.setToolTip("Pincel (teclas 1 a 6 / 10 pincéis disponíveis)")
        s.cb.currentTextChanged.connect(s.set_brush)
        pl.addWidget(s.cb)
        s.cbtn = QPushButton()
        s.cbtn.setFixedSize(40, 40)
        s.cbtn.setFocusPolicy(Qt.NoFocus)
        s.cbtn.setToolTip("Escolher cor")
        s.cbtn.clicked.connect(s.pick_color)
        s.paint_cbtn()
        pl.addWidget(s.cbtn, 0, Qt.AlignHCenter)
        grid = QGridLayout()
        grid.setSpacing(6)
        for n, c in enumerate(("#1b1b1f", "#ff3b30", "#ffd60a", "#34c759", "#0a84ff", "#ffffff")):
            b = QPushButton()
            b.setFixedSize(26, 26)
            b.setFocusPolicy(Qt.NoFocus)
            b.setStyleSheet("background:%s;border:1px solid #cfcfd6;border-radius:13px" % c)
            b.clicked.connect(lambda *_, c=c: s.set_color(QColor(c)))
            grid.addWidget(b, n // 2, n % 2)
        pl.addLayout(grid)
        pl.addWidget(QLabel("Recentes"))
        s.recent_grid = QGridLayout()
        s.recent_grid.setSpacing(4)
        pl.addLayout(s.recent_grid)
        s.refresh_recent_swatches()
        s.pal_btn = QPushButton("Paletas...")
        s.pal_btn.setFocusPolicy(Qt.NoFocus)
        s.pal_btn.clicked.connect(s.open_palettes_dialog)
        pl.addWidget(s.pal_btn)
        s.sz = QSlider(Qt.Vertical)
        s.sz.setRange(1, 200)
        s.sz.setValue(6)
        s.sz.setFixedHeight(80)
        s.sz.setFocusPolicy(Qt.NoFocus)
        s.szl = QLabel("6")
        s.sz.valueChanged.connect(lambda x: s.szl.setText(str(x)))
        pl.addWidget(s.sz, 0, Qt.AlignHCenter)
        pl.addWidget(s.szl, 0, Qt.AlignHCenter)
        pl.addWidget(QLabel("Opacidade"))
        op_row = QHBoxLayout()
        op_row.setSpacing(6)
        s.br_op_slider = QSlider(Qt.Horizontal)
        s.br_op_slider.setRange(0, 100)
        s.br_op_slider.setValue(100)
        s.br_op_slider.setFocusPolicy(Qt.NoFocus)
        s.br_op = QSpinBox()
        s.br_op.setRange(0, 100)
        s.br_op.setValue(100)
        s.br_op.setSuffix("%")
        s.br_op.setFixedWidth(64)
        s.br_op_slider.valueChanged.connect(s.br_op.setValue)
        s.br_op.valueChanged.connect(s.br_op_slider.setValue)
        op_row.addWidget(s.br_op_slider, 1)
        op_row.addWidget(s.br_op)
        pl.addLayout(op_row)
        s.bucket_options = QGroupBox("Balde de tinta")
        bucket_form = QFormLayout(s.bucket_options)
        bucket_form.setContentsMargins(8, 10, 8, 8)
        bucket_form.setSpacing(6)
        s.bucket_tol = QSpinBox()
        s.bucket_tol.setRange(0, 255)
        s.bucket_tol.setValue(18)
        s.bucket_tol.setToolTip("Diferença de cor aceita pelo balde (0 = exata)")
        s.bucket_tol.setFocusPolicy(Qt.NoFocus)
        bucket_form.addRow("Tolerância", s.bucket_tol)
        s.bucket_expand = QSpinBox()
        s.bucket_expand.setRange(0, 20)
        s.bucket_expand.setValue(0)
        s.bucket_expand.setSuffix(" px")
        s.bucket_expand.setToolTip("Expande a área preenchida para cobrir pequenas bordas")
        s.bucket_expand.setFocusPolicy(Qt.NoFocus)
        bucket_form.addRow("Expansão", s.bucket_expand)
        s.bucket_gap = QSpinBox()
        s.bucket_gap.setRange(0, 5)
        s.bucket_gap.setValue(1)
        s.bucket_gap.setSuffix(" px")
        s.bucket_gap.setToolTip("Fecha pequenas frestas no contorno antes de preencher (0 desativa)")
        s.bucket_gap.setFocusPolicy(Qt.NoFocus)
        bucket_form.addRow("Fechar frestas", s.bucket_gap)
        s.bucket_options.hide()
        pl.addWidget(s.bucket_options)
        s.acc_op = QCheckBox("Acumular opacidade")
        s.acc_op.setChecked(False)
        s.acc_op.setToolTip("Soma opacidade ao passar por cima do mesmo traço")
        s.press_op = QCheckBox("Pressão: opacidade")
        s.press_size = QCheckBox("Pressão: tamanho")
        s.press_size.setChecked(True)
        pl.addWidget(s.acc_op)
        pl.addWidget(s.press_op)
        pl.addWidget(s.press_size)
        pl.addStretch()

        pan_scroll = QScrollArea()
        pan_scroll.setWidget(pan)
        pan_scroll.setWidgetResizable(True)
        pan_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        pan_scroll.setFrameShape(QFrame.NoFrame)
        pan_scroll.setFixedWidth(220)
        pan_scroll.setStyleSheet("QScrollArea{background:transparent;border:none}")

        # ---- painel de camadas (escondido até clicar no ícone) ----
        s.lp = QFrame()
        s.lp.setObjectName("lp")
        s.lp.setFixedWidth(210)
        s.lp.hide()
        ll = QVBoxLayout(s.lp)
        ll.setContentsMargins(10, 10, 10, 10)
        ll.addWidget(QLabel("Camadas (duplo clique renomeia)"))
        s.ll = QListWidget()
        s.ll.setFocusPolicy(Qt.NoFocus)
        s.ll.currentRowChanged.connect(s.layer_sel)
        s.ll.itemChanged.connect(s.layer_chg)
        ll.addWidget(s.ll)
        ll.addWidget(QLabel("Opacidade da camada"))
        s.layer_op = QSlider(Qt.Horizontal)
        s.layer_op.setRange(0, 100)
        s.layer_op.setValue(100)
        s.layer_op.setFocusPolicy(Qt.NoFocus)
        s.layer_op.valueChanged.connect(s.layer_op_changed)
        ll.addWidget(s.layer_op)
        g2 = QGridLayout()
        btns = (("Nova", s.add_layer), ("Excluir", s.del_layer),
                ("Subir", lambda: s.move_layer(1)), ("Descer", lambda: s.move_layer(-1)))
        for n, (t, f) in enumerate(btns):
            b = QPushButton(t)
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(lambda *_, f=f: f())
            g2.addWidget(b, n // 2, n % 2)
        ll.addLayout(g2)

        # ---- painel de timelines (igual ao painel de camadas) ----
        s.tlp = QFrame()
        s.tlp.setObjectName("tlp")
        s.tlp.setFixedWidth(215)
        s.tlp.hide()
        tpl = QVBoxLayout(s.tlp)
        tpl.setContentsMargins(10, 10, 10, 10)
        tpl.addWidget(QLabel("Timelines (duplo clique renomeia)"))
        s.tll = QListWidget()
        s.tll.setFocusPolicy(Qt.NoFocus)
        s.tll.currentRowChanged.connect(s.switch_timeline)
        s.tll.itemChanged.connect(s.timeline_item_chg)
        tpl.addWidget(s.tll)
        s.tl_loop_chk = QCheckBox("Repetir timeline em loop")
        s.tl_loop_chk.setFocusPolicy(Qt.NoFocus)
        s.tl_loop_chk.toggled.connect(s.set_timeline_loop)
        tpl.addWidget(s.tl_loop_chk)
        gtl = QGridLayout()
        tl_btns = (("Nova", lambda: s.add_timeline(False)), ("Duplicar", lambda: s.add_timeline(True)),
                   ("Excluir", s.del_timeline), ("Loop", s.toggle_timeline_loop),
                   ("Subir", lambda: s.move_timeline(-1)), ("Descer", lambda: s.move_timeline(1)))
        for n, (t, f) in enumerate(tl_btns):
            b = QPushButton(t)
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(lambda *_, f=f: f())
            gtl.addWidget(b, n // 2, n % 2)
        tpl.addLayout(gtl)

        mid = QHBoxLayout()
        mid.setSpacing(10)
        mid.addWidget(pan_scroll)
        mid.addWidget(s.cv, 1)
        mid.addWidget(s.tlp)
        mid.addWidget(s.lp)
        v.addLayout(mid, 1)

        # ---- linha do tempo ----
        bar = QFrame()
        bar.setObjectName("bar")
        bar.setFixedHeight(132)
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(10, 8, 10, 8)
        col = QVBoxLayout()
        col.setSpacing(0)
        for n, t, f in (("plus", "Novo quadro (N)", lambda: s.add_frame(False)),
                        ("copy", "Duplicar quadro (D)", lambda: s.add_frame(True)),
                        ("trash", "Excluir quadro", s.del_frame)):
            b = s.tbtn(n, t, f)
            b.setIconSize(QSize(20, 20))
            col.addWidget(b)
        s.tl = QListWidget()
        s.tl.setItemDelegate(Card(s.tl))
        s.tl.setFlow(QListWidget.LeftToRight)
        s.tl.setWrapping(False)
        s.tl.setMovement(QListWidget.Static)
        s.tl.setFocusPolicy(Qt.NoFocus)
        s.tl.setHorizontalScrollMode(QListWidget.ScrollPerPixel)
        s.tl.setFixedHeight(114)
        s.tl.currentRowChanged.connect(s.go)
        s.b_rew = s.tbtn("rewind", "Voltar ao início (Home)", lambda: s.go(0))
        s.b_play = s.tbtn("play", "Reproduzir (Enter)", s.toggle_play)
        s.b_play.setObjectName("play")
        s.b_play.setIcon(ico("play", "#ffffff"))
        s.b_play.setIconSize(QSize(28, 28))
        bl.addLayout(col)
        bl.addWidget(s.tl, 1)
        bl.addWidget(s.b_rew)
        bl.addWidget(s.b_play)
        v.addWidget(bar)

        s.build_menus()
        s.set_dark(s.dark)
        s.refresh_tl_combo()
        s.build_tl()
        s.build_ll()
        s.setWindowIcon(app_icon())
        s.upd_title()
        s.keys = Keys(s)
        QApplication.instance().installEventFilter(s.keys)

    # ---------- construção ----------
    def tbtn(s, name, tip, fn, check=False):
        b = QToolButton()
        b.setIcon(ico(name))
        b.setIconSize(QSize(26, 26))
        b.setToolTip(tip)
        b.setCheckable(check)
        b.setFocusPolicy(Qt.NoFocus)
        b.clicked.connect(lambda *_: fn())
        return b

    def build_menus(s):
        mb = s.menuBar()

        def add(m, t, f):
            a = QAction(t, m)
            a.triggered.connect(lambda *_: f())
            m.addAction(a)
            return a

        m = mb.addMenu("Arquivo")
        add(m, "Meus projetos...\tCtrl+P", s.open_gallery)
        add(m, "Novo projeto\tCtrl+N", s.new)
        add(m, "Abrir arquivo...\tCtrl+O", s.load)
        add(m, "Salvar\tCtrl+S", s.save)
        add(m, "Salvar como...", lambda: s.save(True))
        m.addSeparator()
        x = m.addMenu("Exportar")
        for t, f in (("GIF animado...", s.export_gif),
                     ("GIF sem fundo...", lambda: s.export_gif(True)),
                     ("Vídeo MP4...", s.export_video),
                     ("Vídeo WebM sem fundo...", lambda: s.export_video(True)),
                     ("Sequência de PNGs...", s.export_png),
                     ("Sequência de PNGs sem fundo...", lambda: s.export_png(True))):
            add(x, t, f)
        m.addSeparator()
        add(m, "Sair", s.close)

        m = mb.addMenu("Editar")
        add(m, "Desfazer\tCtrl+Z", lambda: s.swap(s.undo, s.redo))
        add(m, "Refazer\tCtrl+Y", lambda: s.swap(s.redo, s.undo))
        m.addSeparator()
        add(m, "Recortar\tCtrl+X", s.cv.cut_sel)
        add(m, "Copiar\tCtrl+C", s.cv.copy_sel)
        add(m, "Colar\tCtrl+V", s.cv.paste)
        add(m, "Selecionar tudo\tCtrl+A", s.cv.select_all)
        add(m, "Apagar seleção\tDel", s.cv.discard)
        m.addSeparator()
        add(m, "Limpar camada neste quadro", s.clear_layer)

        m = mb.addMenu("Ver")
        s.a_grid = QAction("Mostrar grade\tG", m)
        s.a_grid.setCheckable(True)
        s.a_grid.toggled.connect(s.set_grid)
        m.addAction(s.a_grid)
        s.a_univ = QAction("Visualização universal (todas as timelines)", m)
        s.a_univ.setCheckable(True)
        s.a_univ.setChecked(True)
        s.a_univ.toggled.connect(s.set_universal_view)
        m.addAction(s.a_univ)
        gm = m.addMenu("Tamanho da grade")
        for n in (20, 40, 80):
            add(gm, "%d px" % n, lambda n=n: s.set_gs(n))
        m.addSeparator()
        add(m, "Papel de seda...", s.open_onion)
        add(m, "Ligar/desligar papel de seda\tO", s.toggle_onion)
        m.addSeparator()
        add(m, "Ajustar zoom\t0", s.cv.reset_view)
        add(m, "Aproximar\t+", lambda: s.cv.zoom_by(1.25))
        add(m, "Afastar\t-", lambda: s.cv.zoom_by(1 / 1.25))
        m.addSeparator()
        bgm = m.addMenu("Fundo da tela")
        for label, mode in (("Branco", "white"), ("Cinza (animação)", "gray"), ("Quadriculado (transparência)", "checker")):
            act = QAction(label, m)
            act.setCheckable(True)
            act.setChecked(s.canvas_bg == mode)
            act.triggered.connect(lambda checked, mode=mode: s.set_canvas_bg(mode))
            bgm.addAction(act)
        s.bg_actions = bgm.actions()

        m = mb.addMenu("Quadro")
        add(m, "Novo quadro\tN", lambda: s.add_frame(False))
        add(m, "Duplicar quadro\tD", lambda: s.add_frame(True))
        add(m, "Excluir quadro", s.del_frame)
        m.addSeparator()
        add(m, "Quadro anterior\t←", lambda: s.go(s.cur - 1))
        add(m, "Próximo quadro\t→", lambda: s.go(s.cur + 1))
        add(m, "Reproduzir / parar\tEnter", s.toggle_play)

        m = mb.addMenu("Timeline")
        add(m, "Nova timeline", lambda: s.add_timeline(False))
        add(m, "Duplicar timeline", lambda: s.add_timeline(True))
        add(m, "Renomear timeline", s.rename_timeline)
        add(m, "Alternar loop da timeline", s.toggle_timeline_loop)
        add(m, "Subir timeline", lambda: s.move_timeline(-1))
        add(m, "Descer timeline", lambda: s.move_timeline(1))
        add(m, "Excluir timeline", s.del_timeline)

        m = mb.addMenu("Camada")
        add(m, "Nova camada", s.add_layer)
        add(m, "Excluir camada", s.del_layer)
        add(m, "Subir", lambda: s.move_layer(1))
        add(m, "Descer", lambda: s.move_layer(-1))

        m = mb.addMenu("Áudio")
        add(m, "Importar áudio...", s.import_audio)
        add(m, "Remover áudio", s.remove_audio)

        m = mb.addMenu("Aparência")
        s.dark_action = QAction("Modo escuro", m)
        s.dark_action.setCheckable(True)
        s.dark_action.toggled.connect(s.set_dark)
        m.addAction(s.dark_action)
        add(m, "Cor da interface...", s.pick_accent)
        m = mb.addMenu("Ajuda")
        add(m, "Atalhos do teclado", lambda: QMessageBox.information(s, "Atalhos", HELP))

    def msg(s, text):
        s.statusBar().showMessage(text, 6000)

    # ---------- título e estado ----------
    @property
    def dirty(s):
        return s._dirty

    @dirty.setter
    def dirty(s, v):
        s._dirty = v
        s.upd_title()

    def upd_title(s):
        name = os.path.basename(s.file)[:-7] if s.file else "Sem título"
        s.setWindowTitle("%s%s - Quadro" % ("* " if s._dirty else "", name))

    # ---------- teclado ----------
    def on_key(s, e):
        k, m = kv(e.key()), e.modifiers()
        K = lambda n: kv(getattr(Qt, "Key_" + n))
        if k == K("Space"):
            if not e.isAutoRepeat():
                s.cv.space = True
                if not (m & Qt.ControlModifier):
                    s.set_hand(True)
            return True
        if m & Qt.ControlModifier:
            shift = bool(m & Qt.ShiftModifier)
            table = {K("Z"): (lambda: s.swap(s.redo, s.undo) if shift else s.swap(s.undo, s.redo)),
                     K("Y"): lambda: s.swap(s.redo, s.undo), K("S"): s.save, K("O"): s.load,
                     K("N"): s.new, K("P"): s.open_gallery, K("C"): s.cv.copy_sel,
                     K("X"): s.cv.cut_sel, K("V"): s.cv.paste, K("A"): s.cv.select_all}
            f = table.get(k)
            if f is None:
                return False
            if not e.isAutoRepeat():
                f()
            return True
        if m & Qt.AltModifier:
            return False
        if s.cv.sel and k in (K("Left"), K("Right"), K("Up"), K("Down")):
            delta = {K('Left'): (-1,0), K('Right'): (1,0), K('Up'): (0,-1), K('Down'): (0,1)}[k]
            step = 10 if m & Qt.ShiftModifier else 1
            s.cv.sel['pos'] += QPointF(delta[0]*step, delta[1]*step)
            s.cv.update(); return True
        if k in (K("Return"), K("Enter")) and s.cv.sel is None:
            if not e.isAutoRepeat(): s.toggle_play()
            return True
        if k in (K("Delete"), K("Backspace"), K("Return"), K("Enter"), K("Escape")):
            if s.cv.sel is None:
                return False
            if k in (K("Delete"), K("Backspace")):
                s.cv.discard()
            else:
                s.cv.commit()
            return True
        acts = {K("B"): lambda: s.set_tool("pen"), K("E"): lambda: s.set_tool("er"),
                K("F"): lambda: s.set_tool("bucket"), K("I"): lambda: s.set_tool("eyedropper"),
                K("V"): lambda: s.set_tool("sel"), K("L"): lambda: s.set_tool("lasso"),
                K("N"): lambda: s.add_frame(False), K("D"): lambda: s.add_frame(True),
                K("Left"): lambda: s.go(s.cur - 1),
                K("Right"): lambda: s.go(s.cur + 1), K("Home"): lambda: s.go(0),
                K("O"): s.toggle_onion, K("G"): lambda: s.set_grid(not s.grid),
                K("0"): s.cv.reset_view,
                K("Plus"): lambda: s.cv.zoom_by(1.25), K("Equal"): lambda: s.cv.zoom_by(1.25),
                K("Minus"): lambda: s.cv.zoom_by(1 / 1.25),
                K("BracketLeft"): lambda: s.sz.setValue(s.sz.value() - 2),
                K("BracketRight"): lambda: s.sz.setValue(s.sz.value() + 2)}
        for n in range(6):
            acts[K(str(n + 1))] = lambda n=n: s.cb.setCurrentIndex(n)
        f = acts.get(k)
        if f is None:
            return False
        if not e.isAutoRepeat() or k in (K("Left"), K("Right")):
            f()
        return True

    # ---------- ferramentas, cor, grade ----------
    def set_tool(s, t):
        if t not in ("sel", "lasso"): s.cv.commit()
        s.tool = t
        s.bucket_options.setVisible(t == "bucket")
        s.cv.setCursor(Qt.OpenHandCursor if s.hand else (Qt.BlankCursor if t in ("pen", "er") else Qt.CrossCursor))
        s.cv.update()
        for k, b in s.tbs.items():
            b.setChecked(k == t)

    def set_brush(s, name):
        if not name:
            return
        s.brush = name
        if hasattr(s, "acc_op"):
            can_acc = name in ACCUM_CAPABLE_BRUSHES
            s.acc_op.setEnabled(can_acc)
            s.acc_op.setVisible(can_acc)
            if not can_acc and s.acc_op.isChecked():
                s.acc_op.setChecked(False)
        if getattr(s, "cv", None) is not None:
            s.cv.buf = None
            s.cv.down = False
        if getattr(s, "tool", None) != "pen":
            s.set_tool("pen")
        elif getattr(s, "cv", None) is not None:
            s.cv.update()

    def set_color(s, c):
        s.col = QColor(c)
        s.push_recent_color(s.col)
        s.paint_cbtn()
        s.set_tool("pen")

    def push_recent_color(s, c):
        hx = c.name(QColor.HexArgb) if c.alpha() < 255 else c.name()
        if hx in s.recent_colors:
            s.recent_colors.remove(hx)
        s.recent_colors.insert(0, hx)
        s.recent_colors = s.recent_colors[:12]
        QSettings("Quadro", "Quadro").setValue("recent_colors", s.recent_colors)
        s.refresh_recent_swatches()

    def refresh_recent_swatches(s):
        if not hasattr(s, "recent_grid"):
            return
        while s.recent_grid.count():
            item = s.recent_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for n, hx in enumerate(s.recent_colors[:8]):
            qc = QColor(hx)
            b = QPushButton()
            b.setFixedSize(24, 24)
            b.setFocusPolicy(Qt.NoFocus)
            b.setToolTip(hx)
            b.setStyleSheet("background:rgba(%d,%d,%d,%d);border:1px solid #cfcfd6;border-radius:12px" % (
                qc.red(), qc.green(), qc.blue(), qc.alpha()))
            b.clicked.connect(lambda *_, qc=qc: s.set_color(qc))
            s.recent_grid.addWidget(b, n // 4, n % 4)

    def pick_color(s):
        dlg = ColorPicker(s.col, s, recent=s.recent_colors, palettes=s.palettes)
        if dlg.exec() == QDialog.Accepted:
            s.palettes = dlg.palettes
            QSettings("Quadro", "Quadro").setValue("palettes", json.dumps(s.palettes))
            s.set_color(dlg.color)

    def open_palettes_dialog(s):
        dlg = PaletteDialog(s, s.palettes, s.col)
        if dlg.exec() == QDialog.Accepted:
            s.palettes = dlg.palettes
            QSettings("Quadro", "Quadro").setValue("palettes", json.dumps(s.palettes))
            if dlg.chosen is not None:
                s.set_color(dlg.chosen)

    def paint_cbtn(s):
        s.cbtn.setStyleSheet("background:rgba(%d,%d,%d,%d);border:3px solid #e4e4ea;border-radius:20px" % (s.col.red(), s.col.green(), s.col.blue(), s.col.alpha()))

    def set_hand(s, v):
        s.hand = v
        if not v and s.cv.pan is not None: s.cv.pan = None
        s.cv.setCursor(Qt.OpenHandCursor if v else (Qt.BlankCursor if s.tool in ("pen", "er") else Qt.CrossCursor))
        s.cv.update()

    def pick_accent(s):
        global ACC
        c = QColorDialog.getColor(QColor(ACC), s, 'Cor da interface')
        if c.isValid():
            ACC = c.name(); QSettings('Quadro', 'Quadro').setValue('accent', ACC); s.apply_theme()

    def apply_theme(s):
        global BG
        BG = '#22232a' if s.dark else '#f1f1f4'
        c = QColor(ACC)
        sheet = DARK_QSS if s.dark else QSS
        sheet = sheet.replace('#ff4f7b', ACC).replace('#ff6a90', c.lighter(115).name())
        sheet = sheet.replace('#ffe1e9', ACC).replace('#653e50', ACC)
        QApplication.instance().setStyleSheet(sheet)
        if hasattr(s, 'cv'): s.cv.update()

    def set_dark(s, v):
        s.dark = v
        QSettings('Quadro', 'Quadro').setValue('dark', v)
        if hasattr(s, 'dark_action') and s.dark_action.isChecked() != v:
            s.dark_action.blockSignals(True); s.dark_action.setChecked(v); s.dark_action.blockSignals(False)
        s.apply_theme()

    def layer_op_changed(s, v):
        if not hasattr(s, "ll") or not 0 <= s.li < len(s.pr.opacity): return
        s.pr.opacity[s.li] = v / 100
        s.dirty = True
        s.cv.update()
        s.build_tl()

    def set_grid(s, v):
        s.grid = bool(v)
        s.b_grid.setChecked(s.grid)
        s.a_grid.blockSignals(True)
        s.a_grid.setChecked(s.grid)
        s.a_grid.blockSignals(False)
        s.cv.update()

    def set_gs(s, n):
        s.gs = n
        s.set_grid(True)

    def set_universal_view(s, v):
        s.universal_view = bool(v)
        if hasattr(s, "b_univ") and s.b_univ.isChecked() != s.universal_view:
            s.b_univ.blockSignals(True)
            s.b_univ.setChecked(s.universal_view)
            s.b_univ.blockSignals(False)
        if hasattr(s, "a_univ") and s.a_univ.isChecked() != s.universal_view:
            s.a_univ.blockSignals(True)
            s.a_univ.setChecked(s.universal_view)
            s.a_univ.blockSignals(False)
        s.build_tl()
        s.cv.update()

    def set_canvas_bg(s, mode):
        if mode not in ("white", "gray", "checker"):
            return
        s.canvas_bg = mode
        QSettings("Quadro", "Quadro").setValue("canvas_bg", mode)
        if hasattr(s, "bg_actions"):
            modes = ("white", "gray", "checker")
            for act, m in zip(s.bg_actions, modes):
                act.blockSignals(True)
                act.setChecked(m == mode)
                act.blockSignals(False)
        s.cv.update()

    # ---------- múltiplas timelines ----------
    def refresh_tl_combo(s):
        if not hasattr(s, "tl_combo"):
            return
        s.tl_combo.blockSignals(True)
        s.tl_combo.clear()
        for i, tl in enumerate(s.pr.timelines):
            tag = "" if tl.visible else " [oculto]"
            loop_tag = " ↻" if tl.loop else ""
            s.tl_combo.addItem(f"{tl.name}{loop_tag}{tag}", i)
        s.tl_combo.setCurrentIndex(s.pr.active_tl)
        s.tl_combo.blockSignals(False)
        if hasattr(s, "tll"):
            s.tll.blockSignals(True)
            s.tll.clear()
            for i, tl in enumerate(s.pr.timelines):
                it = QListWidgetItem(tl.name)
                it.setData(Qt.UserRole, i)
                it.setFlags(it.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsEditable)
                it.setCheckState(Qt.Checked if tl.visible else Qt.Unchecked)
                s.tll.addItem(it)
            s.tll.setCurrentRow(s.pr.active_tl)
            s.tll.blockSignals(False)
            if hasattr(s, "tl_loop_chk"):
                s.tl_loop_chk.blockSignals(True)
                s.tl_loop_chk.setChecked(s.pr.tl.loop)
                s.tl_loop_chk.blockSignals(False)

    def switch_timeline(s, idx):
        if not (0 <= idx < len(s.pr.timelines)):
            return
        s.cv.commit()
        s.pr.tl.cur = s.cur
        s.pr.tl.li = s.li
        s.pr.active_tl = idx
        s.cur = max(0, min(s.pr.tl.cur, len(s.pr.frames) - 1))
        s.li = max(0, min(s.pr.tl.li, len(s.pr.layers) - 1))
        s.build_tl()
        s.build_ll()
        s.cv.update()

    def add_timeline(s, copy=False):
        if s.playing:
            return
        s.cv.commit()
        base = s.pr.tl
        idx = len(s.pr.timelines) + 1
        new_tl = Timeline(f"{base.name} (cópia)" if copy else f"Timeline {idx}", s.pr.width, s.pr.height)
        if copy:
            new_tl.layers = list(base.layers)
            new_tl.vis = list(base.vis)
            new_tl.opacity = list(base.opacity)
            new_tl.frames = [[l.copy() for l in fr] for fr in base.frames]
            new_tl.loop = base.loop
            new_tl.onion = getattr(base, "onion", True)
        s.pr.timelines.append(new_tl)
        s.pr.active_tl = len(s.pr.timelines) - 1
        s.cur = 0
        s.li = 0
        s.dirty = True
        s.refresh_tl_combo()
        s.build_tl()
        s.build_ll()
        s.cv.update()
        s.msg(f"Timeline '{new_tl.name}' criada.")

    def rename_timeline(s):
        tl = s.pr.tl
        name, ok = QInputDialog.getText(s, "Renomear timeline", "Nome:", text=tl.name)
        if ok and name.strip():
            tl.name = name.strip()
            s.dirty = True
            s.refresh_tl_combo()

    def set_timeline_loop(s, v):
        tl = s.pr.tl
        tl.loop = bool(v)
        s.dirty = True
        s.refresh_tl_combo()

    def toggle_timeline_loop(s):
        tl = s.pr.tl
        s.set_timeline_loop(not tl.loop)
        s.msg(f"Loop da timeline '{tl.name}': {'ligado' if tl.loop else 'desligado'}.")

    def timeline_item_chg(s, it):
        ti = it.data(Qt.UserRole)
        if ti is None or not (0 <= ti < len(s.pr.timelines)):
            return
        tl = s.pr.timelines[ti]
        tl.visible = (it.checkState() == Qt.Checked)
        new_name = it.text().strip()
        if new_name:
            tl.name = new_name
        s.dirty = True
        s.refresh_tl_combo()
        s.build_tl()
        s.cv.update()

    def del_timeline(s):
        if len(s.pr.timelines) < 2:
            return s.msg("O projeto precisa de pelo menos uma timeline.")
        s.cv.commit()
        rem = s.pr.timelines.pop(s.pr.active_tl)
        s.pr.active_tl = min(s.pr.active_tl, len(s.pr.timelines) - 1)
        s.cur = min(s.pr.tl.cur, len(s.pr.frames) - 1)
        s.li = min(s.pr.tl.li, len(s.pr.layers) - 1)
        s.dirty = True
        s.refresh_tl_combo()
        s.build_tl()
        s.build_ll()
        s.cv.update()
        s.msg(f"Timeline '{rem.name}' removida.")

    def move_timeline(s, d):
        a = s.pr.active_tl
        b = a + d
        if not (0 <= b < len(s.pr.timelines)):
            return
        s.cv.commit()
        s.pr.timelines[a], s.pr.timelines[b] = s.pr.timelines[b], s.pr.timelines[a]
        s.pr.active_tl = b
        s.dirty = True
        s.refresh_tl_combo()
        s.build_tl()
        s.build_ll()
        s.cv.update()
        s.msg(f"Timeline '{s.pr.tl.name}' movida.")

    def timeline_menu(s):
        tl = s.pr.tl
        m = QMenu(s)
        a_vis = m.addAction("Timeline visível")
        a_vis.setCheckable(True)
        a_vis.setChecked(tl.visible)
        a_vis.triggered.connect(lambda checked: (setattr(tl, "visible", checked), setattr(s, "dirty", True), s.refresh_tl_combo(), s.build_tl(), s.cv.update()))
        a_loop = m.addAction("Repetir em loop (↻)")
        a_loop.setCheckable(True)
        a_loop.setChecked(tl.loop)
        a_loop.triggered.connect(lambda *_: s.toggle_timeline_loop())
        m.addSeparator()
        m.addAction("Renomear...", s.rename_timeline)
        m.addAction("Duplicar timeline", lambda: s.add_timeline(True))
        m.addAction("Excluir timeline", s.del_timeline)
        m.exec(QCursor.pos())

    # ---------- papel de seda ----------
    def ghost(s, fi, col, tl=None, ti=None):
        if tl is None:
            tl = s.pr.tl
        if ti is None:
            ti = s.pr.active_tl
        k = (ti, fi, col.rgb())
        if k not in s.cache:
            im = tl.compose_frame(fi, s.pr.width, s.pr.height)
            p = QPainter(im)
            p.setCompositionMode(QPainter.CompositionMode_SourceIn)
            p.fillRect(im.rect(), col)
            p.end()
            s.cache[k] = im
        return s.cache[k]

    def onion_set(s, k, v):
        s.on[k] = v
        s.cache.clear()
        s.cv.update()

    def set_onion(s, v):
        s.on["on"] = v
        s.b_onion.setChecked(v)
        if s.odlg is not None:
            s.odlg.chk.blockSignals(True)
            s.odlg.chk.setChecked(v)
            s.odlg.chk.blockSignals(False)
        s.cv.update()

    def toggle_onion(s):
        s.set_onion(not s.on["on"])

    def open_onion(s):
        s.b_onion.setChecked(s.on["on"])
        s.odlg = OnionDlg(s)
        s.odlg.show()

    # ---------- linha do tempo ----------
    def thumb(s, i):
        im = s.pr.tl.compose_frame(i, s.pr.width, s.pr.height)
        bg = QImage(s.pr.width, s.pr.height, FMT)
        bg.fill(Qt.white)
        qp = QPainter(bg)
        qp.drawImage(0, 0, im)
        qp.end()
        return QPixmap.fromImage(bg.scaled(
            288, 162, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def build_tl(s):
        s.cache.clear()
        s.tl.blockSignals(True)
        s.tl.clear()
        for i in range(len(s.pr.frames)):
            it = QListWidgetItem()
            it.setData(Qt.UserRole, s.thumb(i))
            s.tl.addItem(it)
        if s.cur >= len(s.pr.frames):
            s.cur = max(0, len(s.pr.frames) - 1)
        s.tl.setCurrentRow(s.cur)
        s.tl.blockSignals(False)
        s.info()

    def refresh_thumb(s, i):
        s.cache.clear()
        it = s.tl.item(i)
        if it is not None:
            it.setData(Qt.UserRole, s.thumb(i))
            s.tl.viewport().update()

    def info(s):
        s.info_lbl.setText("TL: %s  •  Quadro %d de %d  •  %d × %d px" % (
            s.pr.tl.name, s.cur + 1, len(s.pr.frames), s.pr.width, s.pr.height))

    def go(s, i, seek=True):
        if not 0 <= i < len(s.pr.frames):
            return
        s.cv.commit()
        s.cur = i
        s.tl.blockSignals(True)
        s.tl.setCurrentRow(i)
        s.tl.blockSignals(False)
        s.info()
        s.cv.update()
        if seek and s.playing and s.pr.audio:
            s.player.setPosition(int(i * 1000 / s.spin.value()))

    # ---------- camadas ----------
    def build_ll(s):
        s.ll.blockSignals(True)
        s.ll.clear()
        n = len(s.pr.layers)
        for li in reversed(range(n)):
            it = QListWidgetItem(s.pr.layers[li])
            it.setData(Qt.UserRole, li)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsEditable)
            it.setCheckState(Qt.Checked if s.pr.vis[li] else Qt.Unchecked)
            s.ll.addItem(it)
        s.ll.setCurrentRow(n - 1 - s.li)
        s.ll.blockSignals(False)
        s.layer_op.blockSignals(True)
        s.layer_op.setValue(round(s.pr.opacity[s.li] * 100))
        s.layer_op.blockSignals(False)

    def layer_sel(s, r):
        if r >= 0:
            s.cv.commit()
            s.li = s.ll.item(r).data(Qt.UserRole)
            s.layer_op.blockSignals(True)
            s.layer_op.setValue(round(s.pr.opacity[s.li] * 100))
            s.layer_op.blockSignals(False)

    def layer_chg(s, it):
        li = it.data(Qt.UserRole)
        s.pr.vis[li] = it.checkState() == Qt.Checked
        s.pr.layers[li] = it.text()
        s.dirty = True
        s.cv.update()
        s.build_tl()

    def add_layer(s):
        s.cv.commit()
        n = len(s.pr.layers)
        s.pr.layers.append("Camada %d" % (n + 1))
        s.pr.vis.append(True)
        s.pr.opacity.append(1.0)
        for f in s.pr.frames:
            f.append(blank(s.pr.width, s.pr.height))
        s.li = n
        s.reset()
        s.build_ll()

    def del_layer(s):
        if len(s.pr.layers) < 2:
            return s.msg("O projeto precisa de pelo menos uma camada.")
        s.cv.commit()
        for f in s.pr.frames:
            f.pop(s.li)
        s.pr.layers.pop(s.li)
        s.pr.vis.pop(s.li)
        s.pr.opacity.pop(s.li)
        s.li = min(s.li, len(s.pr.layers) - 1)
        s.reset()
        s.build_ll()

    def move_layer(s, d):
        a, b = s.li, s.li + d
        if not 0 <= b < len(s.pr.layers):
            return
        s.cv.commit()
        for lst in [s.pr.layers, s.pr.vis, s.pr.opacity] + s.pr.frames:
            lst[a], lst[b] = lst[b], lst[a]
        s.li = b
        s.reset()
        s.build_ll()

    # ---------- quadros ----------
    def reset(s):
        s.undo.clear()
        s.redo.clear()
        s.dirty = True
        s.build_tl()
        s.cv.update()

    def _snapshot_tl(s, ti=None):
        ti = s.pr.active_tl if ti is None else ti
        tl = s.pr.timelines[ti]
        return (
            "tl",
            ti,
            s.cur,
            s.li,
            list(tl.layers),
            list(tl.vis),
            list(tl.opacity),
            [[l.copy() for l in fr] for fr in tl.frames],
        )

    def push_tl_undo(s):
        s.undo.append(s._snapshot_tl())
        del s.undo[:-60]
        s.redo.clear()
        s.dirty = True

    def add_frame(s, copy):
        if s.playing:
            return
        s.cv.commit()
        s.push_tl_undo()
        f = ([l.copy() for l in s.pr.frames[s.cur]] if copy
             else [blank(s.pr.width, s.pr.height) for _ in s.pr.layers])
        s.pr.frames.insert(s.cur + 1, f)
        s.cur += 1
        s.dirty = True
        s.build_tl()
        s.cv.update()

    def del_frame(s):
        if s.playing:
            return
        s.cv.commit()
        s.push_tl_undo()
        if len(s.pr.frames) == 1:
            s.pr.frames[0] = [blank(s.pr.width, s.pr.height) for _ in s.pr.layers]
        else:
            s.pr.frames.pop(s.cur)
            s.cur = min(s.cur, len(s.pr.frames) - 1)
        s.dirty = True
        s.build_tl()
        s.cv.update()

    def clear_layer(s):
        if s.playing:
            return
        s.cv.commit()
        s.push_undo()
        s.pr.frames[s.cur][s.li].fill(Qt.transparent)
        s.cv.update()
        s.refresh_thumb(s.cur)

    # ---------- desfazer / refazer ----------
    def push_undo(s):
        s.undo.append((s.pr.active_tl, s.cur, s.li, s.pr.frames[s.cur][s.li].copy()))
        del s.undo[:-60]
        s.redo.clear()
        s.dirty = True

    def swap(s, a, b):
        if s.playing:
            return
        s.cv.commit()
        if not a:
            return
        entry = a.pop()
        if isinstance(entry, tuple) and entry and entry[0] == "tl":
            _, ti, cur, li, layers, vis, opacity, frames = entry
            if not (0 <= ti < len(s.pr.timelines)):
                return
            b.append(s._snapshot_tl(ti))
            tl = s.pr.timelines[ti]
            tl.layers = list(layers)
            tl.vis = list(vis)
            tl.opacity = list(opacity)
            tl.frames = [[l.copy() for l in fr] for fr in frames]
            s.pr.active_tl = ti
            s.cur = max(0, min(cur, len(tl.frames) - 1))
            s.li = max(0, min(li, len(tl.layers) - 1))
            tl.cur, tl.li = s.cur, s.li
            s.refresh_tl_combo()
            s.dirty = True
            s.cv.update()
            s.build_tl()
            s.build_ll()
            return
        ti, fi, li, im = entry
        if not (0 <= ti < len(s.pr.timelines)):
            return
        tl = s.pr.timelines[ti]
        if not (0 <= fi < len(tl.frames)) or not (0 <= li < len(tl.frames[fi])):
            return
        b.append((ti, fi, li, tl.frames[fi][li].copy()))
        tl.frames[fi][li] = im
        s.pr.active_tl = ti
        s.cur, s.li = fi, li
        s.pr.tl.cur, s.pr.tl.li = s.cur, s.li
        s.refresh_tl_combo()
        s.dirty = True
        s.cv.update()
        s.build_tl()
        s.build_ll()

    # ---------- reprodução e áudio ----------
    def fps_changed(s, v):
        s.pr.fps = v
        if s.playing:
            s.timer.setInterval(int(1000 / v))

    def toggle_play(s):
        s.cv.commit()
        if s.playing:
            s.timer.stop()
            s.player.pause()
            s.playing = False
        else:
            s.playing = True
            s.timer.start(int(1000 / s.spin.value()))
            if s.pr.audio:
                s.player.setPosition(int(s.cur * 1000 / s.spin.value()))
                s.player.play()
        s.b_play.setIcon(ico("pause" if s.playing else "play", "#ffffff"))
        s.cv.update()

    def tick(s):
        total = s.pr.max_frames() if getattr(s, "universal_view", True) else len(s.pr.frames)
        total = max(1, total)
        nxt = (s.cur + 1) % total
        if nxt == 0 and s.pr.audio:
            s.player.setPosition(0)
            s.player.play()
        if nxt < len(s.pr.frames):
            s.go(nxt, False)
        else:
            s.cv.commit()
            s.cur = nxt
            s.info_lbl.setText("TL: %s  •  Quadro %d (universal %d)  •  %d × %d px" % (
                s.pr.tl.name, s.cur + 1, s.pr.max_frames(), s.pr.width, s.pr.height))
            s.cv.update()

    def set_audio(s, path):
        s.pr.audio = path
        s.player.setSource(QUrl.fromLocalFile(path) if path else QUrl())

    def import_audio(s):
        p, _ = QFileDialog.getOpenFileName(
            s, "Importar áudio", "", "Áudio (*.mp3 *.wav *.ogg *.m4a *.flac)")
        if p:
            s.set_audio(p)
            s.dirty = True
            s.msg("Áudio: " + os.path.basename(p))

    def remove_audio(s):
        s.set_audio(None)
        s.dirty = True
        s.msg("Áudio removido.")

    # ---------- projetos ----------
    def adopt(s, pr):
        if s.playing:
            s.toggle_play()
        s.cv.sel, s.cv.buf = None, None
        global W, H
        pw = int(getattr(pr, "width", W) or W)
        ph = int(getattr(pr, "height", H) or H)
        pr.width, pr.height = pw, ph
        W, H = pw, ph
        for tl in getattr(pr, "timelines", []):
            for fi, row in enumerate(tl.frames):
                for li, im in enumerate(row):
                    if im.width() != pw or im.height() != ph:
                        norm = QImage(pw, ph, FMT)
                        norm.fill(Qt.transparent)
                        qp = QPainter(norm)
                        qp.drawImage(0, 0, im)
                        qp.end()
                        row[li] = norm
        s.pr = pr
        s.cur = s.li = 0
        s.file = None
        s.spin.setValue(pr.fps)
        s.set_audio(pr.audio)
        s.cv.reset_view()
        s.reset()
        s.refresh_tl_combo()
        s.build_ll()
        s.dirty = False

    def ask_save(s):
        if not s.dirty:
            return True
        r = QMessageBox.question(
            s, "Quadro", "Salvar as alterações do projeto atual?",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
        if r == QMessageBox.Cancel:
            return False
        if r == QMessageBox.Save:
            s.save()
            return not s.dirty
        return True

    def new(s):
        if not s.ask_save():
            return
        dlg = NewProjectDialog(s)
        if dlg.exec() == QDialog.Accepted:
            width, height = dlg.dimensions()
            s.adopt(Project(width, height))

    def open_gallery(s):
        Gallery(s).exec()

    def startup(s):
        QApplication.instance().setQuitOnLastWindowClosed(False)
        s.hide()
        gallery = Gallery(s)
        gallery.setParent(None)
        if gallery.exec() == QDialog.Accepted:
            s.show()
        else:
            QApplication.instance().quit()
        QApplication.instance().setQuitOnLastWindowClosed(True)

    def save(s, as_=False):
        s.cv.commit()
        p = s.file
        if as_ or not p:
            old = os.path.basename(s.file)[:-7] if s.file else ""
            name, ok = QInputDialog.getText(s, "Salvar projeto", "Nome do projeto:", text=old)
            name = "".join(c for c in name.strip() if c not in '\\/:*?"<>|')
            if not ok or not name:
                return
            p = os.path.join(proj_dir(), name + ".quadro")
            if os.path.exists(p) and p != s.file and QMessageBox.question(
                    s, "Salvar", "Já existe um projeto com esse nome. Substituir?") != QMessageBox.Yes:
                return
        tl_meta = []
        for ti, tl in enumerate(s.pr.timelines):
            tl_meta.append({
                "name": tl.name, "layers": tl.layers, "vis": tl.vis,
                "opacity": tl.opacity, "n": len(tl.frames),
                "cur": tl.cur, "li": tl.li, "visible": tl.visible, "loop": tl.loop, "onion": getattr(tl, "onion", True),
            })
        meta = {"fps": s.spin.value(), "layers": s.pr.layers,
                "vis": s.pr.vis, "opacity": s.pr.opacity, "n": len(s.pr.frames),
                "width": s.pr.width, "height": s.pr.height,
                "active_tl": s.pr.active_tl, "timelines": tl_meta}
        try:
            with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
                a = s.pr.audio
                if a and os.path.exists(a):
                    meta["audio"] = "audio" + os.path.splitext(a)[1]
                    z.write(a, meta["audio"])
                for ti, tl in enumerate(s.pr.timelines):
                    for fi, f in enumerate(tl.frames):
                        for li, layer in enumerate(f):
                            z.writestr("tl%d_%d_%d.png" % (ti, fi, li), png_bytes(layer))
                            if ti == 0:
                                z.writestr("%d_%d.png" % (fi, li), png_bytes(layer))
                z.writestr("thumb.png", png_bytes(s.pr.compose(0).scaled(
                    320, 180, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)))
                z.writestr("meta.json", json.dumps(meta))
            s.file = p
            s.dirty = False
            s.msg("Projeto salvo.")
        except Exception as ex:
            QMessageBox.warning(s, "Erro ao salvar", str(ex))

    def load(s):
        p, _ = QFileDialog.getOpenFileName(s, "Abrir arquivo", proj_dir(),
                                           "Projeto Quadro (*.quadro)")
        if p and s.ask_save():
            s.open_path(p)

    def open_path(s, p):
        try:
            with zipfile.ZipFile(p) as z:
                meta = json.loads(z.read("meta.json"))
                pr = Project(meta.get("width", W), meta.get("height", H))
                pr.fps = meta["fps"]
                if "timelines" in meta and meta["timelines"]:
                    pr.timelines = []
                    for ti, tm in enumerate(meta["timelines"]):
                        tl = Timeline(tm.get("name", f"Timeline {ti+1}"), pr.width, pr.height)
                        tl.layers = tm["layers"]
                        tl.vis = tm["vis"]
                        tl.opacity = tm.get("opacity", [1.0] * len(tl.layers))
                        tl.visible = tm.get("visible", True)
                        tl.loop = tm.get("loop", True)
                        tl.onion = tm.get("onion", True)
                        tl.cur = tm.get("cur", 0)
                        tl.li = tm.get("li", 0)
                        tl.frames = []
                        for fi in range(tm["n"]):
                            row = []
                            for li in range(len(tl.layers)):
                                key = "tl%d_%d_%d.png" % (ti, fi, li)
                                if key not in z.namelist() and ti == 0:
                                    key = "%d_%d.png" % (fi, li)
                                im = QImage()
                                im.loadFromData(z.read(key), "PNG")
                                row.append(im.convertToFormat(FMT))
                            tl.frames.append(row)
                        pr.timelines.append(tl)
                    pr.active_tl = max(0, min(meta.get("active_tl", 0), len(pr.timelines) - 1))
                else:
                    tl = pr.timelines[0]
                    tl.layers, tl.vis = meta["layers"], meta["vis"]
                    tl.opacity = meta.get("opacity", [1.0] * len(tl.layers))
                    tl.frames = []
                    for fi in range(meta["n"]):
                        row = []
                        for li in range(len(tl.layers)):
                            im = QImage()
                            im.loadFromData(z.read("%d_%d.png" % (fi, li)), "PNG")
                            row.append(im.convertToFormat(FMT))
                        tl.frames.append(row)
                if "audio" in meta:
                    pr.audio = z.extract(meta["audio"], tempfile.mkdtemp())
            s.adopt(pr)
            s.file = p
            s.upd_title()
            s.msg("Projeto aberto.")
        except Exception as ex:
            QMessageBox.warning(s, "Erro ao abrir", str(ex))

    def closeEvent(s, e):
        if not s.ask_save():
            return e.ignore()
        s.player.stop()
        e.accept()

    # ---------- exportação ----------
    def rgba_frames(s, alpha=False):
        s.cv.commit()
        for i in range(s.pr.max_frames()):
            im = s.pr.compose(i, not alpha).convertToFormat(QImage.Format_RGBA8888)
            yield bytes(im.constBits())

    def export_gif(s, alpha=False):
        p, _ = QFileDialog.getSaveFileName(s, "Exportar GIF", "animacao.gif", "GIF (*.gif)")
        if not p:
            return
        try:
            from PIL import Image
            pal = getattr(Image, "Palette", Image).ADAPTIVE
            ims = []
            for b in s.rgba_frames(alpha):
                im = Image.frombytes("RGBA", (s.pr.width, s.pr.height), b)
                if alpha:
                    q = im.convert("RGB").convert("P", palette=pal, colors=255)
                    q.paste(255, None, im.getchannel("A").point(lambda v: 255 if v < 128 else 0))
                    ims.append(q)
                else:
                    ims.append(im.convert("RGB"))
            kw = dict(transparency=255, disposal=2) if alpha else {}
            ims[0].save(p, save_all=True, append_images=ims[1:],
                        duration=int(1000 / s.spin.value()), loop=0, **kw)
            s.msg("GIF exportado.")
        except ImportError:
            QMessageBox.warning(s, "Falta o Pillow", "Instale com: pip install Pillow")
        except Exception as ex:
            QMessageBox.warning(s, "Erro ao exportar", str(ex))

    def export_video(s, alpha=False):
        ff = None
        try:
            import imageio_ffmpeg
            ff = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            ff = shutil.which("ffmpeg")
        if not ff:
            return QMessageBox.warning(
                s, "Falta o ffmpeg",
                "Instale com: pip install imageio-ffmpeg\n(ou instale o ffmpeg no sistema)")
        ext = "webm" if alpha else "mp4"
        p, _ = QFileDialog.getSaveFileName(s, "Exportar vídeo", "animacao." + ext,
                                           "Vídeo (*.%s)" % ext)
        if not p:
            return
        a = s.pr.audio if s.pr.audio and os.path.exists(s.pr.audio) else None
        cmd = [ff, "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "%dx%d" % (s.pr.width, s.pr.height),
               "-r", str(s.spin.value()), "-i", "-"]
        if a:
            cmd += ["-i", a]
        if alpha:
            cmd += ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0"]
            if a:
                cmd += ["-c:a", "libopus", "-shortest"]
        else:
            cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p"]
            if a:
                cmd += ["-c:a", "aac", "-shortest"]
        cmd.append(p)
        try:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
            for b in s.rgba_frames(alpha):
                proc.stdin.write(b)
            proc.stdin.close()
            proc.wait()
            s.msg("Vídeo exportado." if proc.returncode == 0 else "Falha ao exportar o vídeo.")
        except Exception as ex:
            QMessageBox.warning(s, "Erro ao exportar", str(ex))

    def export_png(s, alpha=False):
        d = QFileDialog.getExistingDirectory(s, "Pasta para os PNGs")
        if d:
            s.cv.commit()
            for i in range(s.pr.max_frames()):
                s.pr.compose(i, not alpha).save(os.path.join(d, "quadro_%04d.png" % (i + 1)))
            s.msg("PNGs exportados.")


if __name__ == "__main__":
    if sys.platform.startswith("win"):
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Quadro.Animacao.1.4.2")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(QSS)
    app.setWindowIcon(app_icon())
    w = Win()
    w.resize(1280, 820)
    QTimer.singleShot(0, w.startup)
    sys.exit(app.exec())
