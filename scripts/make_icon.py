"""Собирает PNG и ICO иконки приложения из SVG."""

import os
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PIL import Image  # noqa: E402
from PyQt6.QtCore import QRectF, Qt  # noqa: E402
from PyQt6.QtGui import QGuiApplication, QImage, QPainter  # noqa: E402
from PyQt6.QtSvg import QSvgRenderer  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVG_PATH = os.path.join(ROOT, 'assets', 'editor_icon.svg')
PNG_PATH = os.path.join(ROOT, 'assets', 'app_icon.png')
ICO_PATH = os.path.join(ROOT, 'assets', 'app_icon.ico')
SIZE = 1024
ICO_SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
             (128, 128), (256, 256)]


def render_png():
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    renderer = QSvgRenderer(SVG_PATH)
    if not renderer.isValid():
        raise SystemExit('Не удалось прочитать SVG-иконку.')

    image = QImage(SIZE, SIZE, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    renderer.render(painter, QRectF(0, 0, SIZE, SIZE))
    painter.end()

    if not image.save(PNG_PATH, 'PNG'):
        raise SystemExit('Не удалось сохранить PNG-иконку.')
    del app
    return PNG_PATH


def make_ico():
    image = Image.open(PNG_PATH).convert('RGBA')
    image.save(ICO_PATH, format='ICO', sizes=ICO_SIZES)
    return ICO_PATH


if __name__ == '__main__':
    print('SVG ', SVG_PATH)
    print('PNG ', render_png())
    print('ICO ', make_ico())
