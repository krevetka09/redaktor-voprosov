"""Общая тема оформления приложения."""

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation
from PyQt6.QtGui import QColor, QFont, QPalette
from PyQt6.QtWidgets import (
    QApplication, QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QWidget
)

FONT_FAMILY = "Segoe UI"

COLORS = {
    'bg': '#F4F7FC',
    'card': '#FFFFFF',
    'border': '#E6ECF5',
    'text': '#0F172A',
    'muted': '#64748B',
    'subtle': '#94A3B8',
    'primary': '#3B82F6',
    'primary_dark': '#2563EB',
    'primary_soft': '#EFF6FF',
    'green': '#10B981',
    'green_dark': '#059669',
    'green_soft': '#ECFDF5',
    'red': '#EF4444',
    'red_dark': '#DC2626',
    'red_soft': '#FEF2F2',
    'amber': '#F59E0B',
    'amber_dark': '#B45309',
    'amber_soft': '#FFF7ED',
    'indigo': '#6366F1',
    'indigo_soft': '#EEF2FF',
    'slate_soft': '#F8FAFC',
    'slate_border': '#EEF2F7',
}


APP_QSS = f"""
* {{
    font-family: "{FONT_FAMILY}";
}}
QMainWindow, QDialog {{
    background-color: {COLORS['bg']};
}}
QWidget {{
    color: {COLORS['text']};
    font-size: 10pt;
}}
QLabel {{
    background: transparent;
}}
QFrame#Card {{
    background-color: {COLORS['card']};
    border: 1px solid {COLORS['border']};
    border-radius: 16px;
}}
QLabel#PageTitle {{
    font-size: 22px;
    font-weight: 700;
    color: {COLORS['text']};
}}
QLabel#PageSubtitle {{
    font-size: 12px;
    color: {COLORS['muted']};
}}
QLabel#SectionTitle {{
    font-size: 14px;
    font-weight: 700;
    color: {COLORS['text']};
}}
QLabel#SectionHint {{
    font-size: 10.5px;
    color: {COLORS['subtle']};
}}
QLabel#Overline {{
    font-size: 10px;
    font-weight: 700;
    color: {COLORS['subtle']};
}}
QLabel#FieldLabel {{
    font-size: 11.5px;
    font-weight: 600;
    color: #334155;
}}
QLabel#FieldHint {{
    font-size: 10.5px;
    color: {COLORS['subtle']};
}}
QLabel#QuestionText {{
    font-size: 16px;
    font-weight: 600;
    color: {COLORS['text']};
}}
QLabel#HistoryEmpty {{
    color: {COLORS['subtle']};
    font-size: 11.5px;
}}
QLabel#EmptyTitle {{
    font-size: 18px;
    font-weight: 700;
    color: {COLORS['text']};
}}
QLabel#EmptyText {{
    font-size: 12px;
    color: {COLORS['muted']};
}}
QPushButton {{
    border-radius: 10px;
    padding: 10px 16px;
    font-size: 12px;
    font-weight: 600;
}}
QPushButton#PrimaryButton {{
    background-color: {COLORS['primary']};
    color: #FFFFFF;
    border: none;
}}
QPushButton#PrimaryButton:hover {{
    background-color: {COLORS['primary_dark']};
}}
QPushButton#PrimaryButton:pressed {{
    background-color: #1D4ED8;
}}
QPushButton#PrimaryButton:disabled {{
    background-color: #E2E8F0;
    color: #94A3B8;
}}
QPushButton#SecondaryButton {{
    background-color: {COLORS['primary_soft']};
    color: {COLORS['primary_dark']};
    border: 1px solid #DBEAFE;
}}
QPushButton#SecondaryButton:hover {{
    background-color: #DBEAFE;
}}
QPushButton#SecondaryButton:disabled {{
    background-color: {COLORS['slate_soft']};
    color: {COLORS['subtle']};
    border-color: {COLORS['border']};
}}
QPushButton#GhostButton {{
    background-color: transparent;
    color: {COLORS['muted']};
    border: 1px solid #E2E8F0;
}}
QPushButton#GhostButton:hover {{
    background-color: {COLORS['slate_soft']};
    border-color: #CBD5E1;
}}
QPushButton#GhostButton:disabled {{
    color: #CBD5E1;
    border-color: #EEF2F7;
}}
QPushButton#DangerButton {{
    background-color: {COLORS['red_soft']};
    color: {COLORS['red_dark']};
    border: 1px solid #FECACA;
}}
QPushButton#DangerButton:hover {{
    background-color: #FEE2E2;
}}
QPushButton#DangerButton:disabled {{
    background-color: {COLORS['slate_soft']};
    color: {COLORS['subtle']};
    border-color: {COLORS['border']};
}}
QPushButton#CompactGhostButton {{
    background-color: transparent;
    color: {COLORS['muted']};
    border: 1px solid #E2E8F0;
    border-radius: 9px;
    padding: 7px 10px;
    font-size: 11px;
}}
QPushButton#CompactGhostButton:hover {{
    background-color: {COLORS['slate_soft']};
    border-color: #CBD5E1;
}}
QPushButton#CompactGhostButton:disabled {{
    color: #CBD5E1;
    border-color: #EEF2F7;
}}
QPushButton#CompactDangerButton {{
    background-color: {COLORS['red_soft']};
    color: {COLORS['red_dark']};
    border: 1px solid #FECACA;
    border-radius: 9px;
    padding: 7px 10px;
    font-size: 11px;
}}
QPushButton#CompactDangerButton:hover {{
    background-color: #FEE2E2;
}}
QPushButton#CompactDangerButton:disabled {{
    background-color: {COLORS['slate_soft']};
    color: {COLORS['subtle']};
    border-color: {COLORS['border']};
}}
QPushButton#IconButton {{
    background-color: {COLORS['slate_soft']};
    color: #475569;
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
    padding: 0px;
    font-size: 1px;
    font-weight: 600;
}}
QPushButton#IconButton:hover {{
    background-color: {COLORS['primary_soft']};
    border-color: #BFDBFE;
    color: {COLORS['primary_dark']};
}}
QPushButton#IconButton:disabled {{
    color: #CBD5E1;
    background-color: #F8FAFC;
}}
QPushButton#CorrectToggle {{
    background-color: #FFFFFF;
    color: #94A3B8;
    border: 1px solid #E2E8F0;
    border-radius: 9px;
    padding: 0px;
    font-size: 15px;
    font-weight: 700;
}}
QPushButton#CorrectToggle:hover {{
    background-color: #F0FDF4;
    color: {COLORS['green']};
    border-color: #86EFAC;
}}
QPushButton#CorrectToggle:checked {{
    background-color: {COLORS['green']};
    color: #FFFFFF;
    border-color: {COLORS['green']};
}}
QPushButton#CorrectToggle:checked:hover {{
    background-color: {COLORS['green_dark']};
    border-color: {COLORS['green_dark']};
}}
QLineEdit, QPlainTextEdit {{
    background-color: #FFFFFF;
    color: {COLORS['text']};
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 7px 10px;
    font-size: 12px;
    selection-background-color: #DBEAFE;
    selection-color: {COLORS['text']};
}}
QLineEdit:hover, QPlainTextEdit:hover {{
    border-color: #CBD5E1;
}}
QLineEdit:focus, QPlainTextEdit:focus {{
    border-color: #93C5FD;
}}
QLineEdit:disabled, QPlainTextEdit:disabled {{
    background-color: {COLORS['slate_soft']};
    color: {COLORS['subtle']};
}}
QPlainTextEdit#QuestionInput {{
    padding: 9px 12px;
    font-size: 12.5px;
}}
QLineEdit#QuestionReference {{
    font-size: 11.5px;
}}
QLineEdit#SearchInput {{
    background-color: {COLORS['slate_soft']};
    border-radius: 9px;
    padding: 4px 8px;
    min-height: 32px;
    font-size: 11.5px;
}}
QLineEdit#SearchInput:focus {{
    background-color: #FFFFFF;
    border-color: #93C5FD;
}}
QLineEdit#OptionInput {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 5px 6px;
    font-size: 12.5px;
}}
QLineEdit#OptionInput:hover {{
    border-color: #E2E8F0;
}}
QLineEdit#OptionInput:focus {{
    background-color: #FFFFFF;
    border-color: #BFDBFE;
}}
QFrame#EditorOptionRow {{
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
}}
QFrame#EditorOptionRow[correct="true"] {{
    background-color: #F0FDF4;
    border-color: #BBF7D0;
}}
QFrame#ValidationBanner {{
    background-color: {COLORS['amber_soft']};
    border: 1px solid #FED7AA;
    border-radius: 12px;
}}
QLabel#ValidationText {{
    color: #9A3412;
    font-size: 11.5px;
}}
QFrame#QuestionRow {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 10px;
}}
QFrame#QuestionRow:hover {{
    background-color: {COLORS['slate_soft']};
    border-color: {COLORS['slate_border']};
}}
QFrame#QuestionRow[selected="true"] {{
    background-color: {COLORS['primary_soft']};
    border-color: #BFDBFE;
}}
QListWidget#EditorQuestionList {{
    background: transparent;
    border: none;
    outline: none;
}}
QListWidget#EditorQuestionList::item {{
    background: transparent;
    border: none;
    padding: 0px;
    margin: 0px;
}}
QListWidget#EditorQuestionList::item:hover,
QListWidget#EditorQuestionList::item:selected {{
    background: transparent;
}}
QFrame#HistoryItem {{
    background-color: #FFFFFF;
    border: 1px solid {COLORS['slate_border']};
    border-radius: 12px;
}}
QFrame#HistoryItem:hover {{
    background-color: #F8FAFF;
    border-color: #C7DBFF;
}}
QFrame#OptionCard {{
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
}}
QFrame#OptionCard[correct="true"] {{
    border: 2px solid {COLORS['green']};
    background-color: {COLORS['green_soft']};
}}
QFrame#OptionCard[wrong="true"] {{
    border: 2px solid {COLORS['red']};
    background-color: {COLORS['red_soft']};
}}
QFrame#QuestionCard {{
    background-color: #FFFFFF;
    border: 1px solid {COLORS['border']};
    border-radius: 14px;
}}
QFrame#ControlsCard {{
    background-color: #FFFFFF;
    border: 1px solid {COLORS['border']};
    border-radius: 14px;
}}
QSpinBox {{
    background-color: #FFFFFF;
    color: {COLORS['text']};
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 4px 8px;
    min-height: 30px;
    font-size: 12px;
    font-weight: 600;
}}
QSpinBox:hover {{
    border-color: #CBD5E1;
}}
QSpinBox:focus {{
    border-color: #93C5FD;
}}
QScrollArea {{
    background: transparent;
    border: none;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 0px;
}}
QScrollBar::handle:vertical {{
    background: #CBD5E1;
    min-height: 26px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical:hover {{
    background: #94A3B8;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
}}
QScrollBar:horizontal {{
    height: 0px;
}}
QToolTip {{
    background-color: {COLORS['text']};
    color: #FFFFFF;
    border: none;
    padding: 6px 8px;
    border-radius: 6px;
    font-size: 10pt;
}}
QMessageBox {{
    background-color: #FFFFFF;
}}
QMessageBox QLabel {{
    color: {COLORS['text']};
    font-size: 10pt;
}}
QMessageBox QPushButton {{
    background-color: {COLORS['primary_soft']};
    color: {COLORS['primary_dark']};
    border: 1px solid #DBEAFE;
    border-radius: 8px;
    padding: 7px 16px;
    min-width: 74px;
}}
QMessageBox QPushButton:hover {{
    background-color: #DBEAFE;
}}
QMessageBox QPushButton:pressed {{
    background-color: #BFDBFE;
}}
"""


def apply_theme(app=None):
    """Применяет единый стиль ко всему приложению (идемпотентно)."""
    if app is None:
        app = QApplication.instance()
    if app is None:
        return
    if app.property('editor_theme_applied'):
        return
    app.setStyle('Fusion')
    app.setFont(QFont(FONT_FAMILY, 10))
    palette = app.palette()
    palette.setColor(
        QPalette.ColorRole.PlaceholderText, QColor(COLORS['subtle'])
    )
    palette.setColor(
        QPalette.ColorRole.Highlight, QColor('#DBEAFE')
    )
    palette.setColor(
        QPalette.ColorRole.HighlightedText, QColor(COLORS['text'])
    )
    app.setPalette(palette)
    app.setStyleSheet(APP_QSS)
    app.setProperty('editor_theme_applied', True)


def add_shadow(widget, blur=22, y_offset=5, alpha=26):
    """Мягкая тень для карточки."""
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0, y_offset)
    effect.setColor(QColor(15, 23, 42, alpha))
    widget.setGraphicsEffect(effect)
    return effect


def fade_in(widget: QWidget, duration=280, start=0.0, end=1.0):
    """Плавное появление виджета. Возвращает анимацию (нужно сохранить ссылку)."""
    previous = getattr(widget, '_editor_fade_animation', None)
    if previous is not None:
        previous.stop()

    if not isinstance(widget.graphicsEffect(), QGraphicsOpacityEffect):
        effect = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(effect)
    else:
        effect = widget.graphicsEffect()

    animation = QPropertyAnimation(effect, b'opacity', widget)
    animation.setDuration(duration)
    animation.setStartValue(start)
    animation.setEndValue(end)
    animation.setEasingCurve(QEasingCurve.Type.OutCubic)

    def cleanup():
        # Эффект нужен только на время анимации.
        if widget.graphicsEffect() is effect:
            widget.setGraphicsEffect(None)
            widget.update()

    animation.finished.connect(cleanup)
    animation.start()
    widget._editor_fade_animation = animation
    return animation


def plural_ru(number, forms):
    """Склонение русских существительных: forms = ('ответ', 'ответа', 'ответов')."""
    number = abs(int(number))
    if number % 10 == 1 and number % 100 != 11:
        return forms[0]
    if 2 <= number % 10 <= 4 and not 12 <= number % 100 <= 14:
        return forms[1]
    return forms[2]
