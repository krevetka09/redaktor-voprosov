"""Главное окно редактора баз вопросов."""

import os

from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QKeySequence, QShortcut, QTextCursor
from PyQt6.QtWidgets import (
    QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton,
    QScrollArea, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget
)

from . import config
from .icons import app_icon, make_icon
from .models import (
    BaseError, Question, QuestionBase, option_letter, plural_ru
)
from .styles import COLORS, add_shadow, apply_theme, fade_in


class ElidedLabel(QLabel):
    """QLabel, который сам сокращает текст с многоточием по ширине."""

    def __init__(self, text='', parent=None):
        super().__init__(parent)
        self._full_text = ''
        self.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.setText(text)

    def setText(self, text):
        self._full_text = ' '.join(str(text).split())
        self._update_elided()

    def full_text(self):
        return self._full_text

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_elided()

    def _update_elided(self):
        width = max(0, self.width() - 2)
        if width <= 0:
            super().setText(self._full_text)
            return
        elided = self.fontMetrics().elidedText(
            self._full_text, Qt.TextElideMode.ElideRight, width
        )
        super().setText(elided)


class StatusChip(QLabel):
    """Компактный статус сохранения в заголовке окна."""

    STYLES = {
        'new': (
            COLORS['primary_soft'], COLORS['primary_dark'], '#DBEAFE',
            'Новая база'
        ),
        'dirty': (
            COLORS['amber_soft'], COLORS['amber_dark'], '#FED7AA',
            '● Не сохранено'
        ),
        'saved': (
            COLORS['green_soft'], '#047857', '#A7F3D0',
            '✓ Сохранено'
        ),
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedHeight(38)
        self.setMinimumWidth(128)
        self.set_state('new')

    def set_state(self, state):
        background, color, border, text = self.STYLES.get(
            state, self.STYLES['new']
        )
        self.setText(text)
        self.setStyleSheet(
            f"background-color: {background}; color: {color};"
            f"border: 1px solid {border}; border-radius: 10px;"
            "padding: 0px 13px; font-size: 11px; font-weight: 600;"
        )


class QuestionListRow(QFrame):
    """Строка вопроса в списке слева."""

    activated = pyqtSignal(int)

    def __init__(self, index, question, parent=None):
        super().__init__(parent)
        self.setObjectName('QuestionRow')
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(64)
        self.index = index
        self.question = question
        self.selected = False

        layout = QHBoxLayout(self)
        layout.setContentsMargins(9, 8, 10, 8)
        layout.setSpacing(10)

        self.badge = QLabel(str(index + 1))
        self.badge.setFixedSize(30, 30)
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.badge.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )
        layout.addWidget(self.badge)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)
        title = ElidedLabel(question.text or 'Без текста вопроса')
        title.setStyleSheet(
            "font-size: 11.5px; font-weight: 600; color: #1E293B;"
        )
        title.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )
        text_layout.addWidget(title)
        self.title_label = title

        self.meta = QLabel()
        self.meta.setStyleSheet("font-size: 10px; color: #94A3B8;")
        self.meta.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )
        text_layout.addWidget(self.meta)
        layout.addLayout(text_layout, 1)

        self.update_question(question)
        self.set_selected(False)

    def update_question(self, question):
        self.question = question
        display = ' '.join((question.text or 'Без текста вопроса').split())
        self.title_label.setText(display)
        self.title_label.setToolTip(display)
        errors = question.validation_errors()
        if errors:
            self.meta.setText('Есть замечания')
            self.meta.setStyleSheet(
                f"font-size: 10px; color: {COLORS['amber_dark']};"
                "font-weight: 600;"
            )
            self.meta.setToolTip('\n'.join(f'• {error}' for error in errors))
        else:
            self.meta.setText(question.summary())
            self.meta.setStyleSheet("font-size: 10px; color: #94A3B8;")
            self.meta.setToolTip(question.summary())
        self.setToolTip(display)
        self._refresh_badge()

    def set_selected(self, selected):
        self.selected = bool(selected)
        self.setProperty('selected', self.selected)
        self.style().unpolish(self)
        self.style().polish(self)
        self._refresh_badge()

    def _refresh_badge(self):
        errors = self.question.validation_errors()
        if self.selected:
            style = (
                f"background-color: {COLORS['primary']}; color: #FFFFFF;"
                "border: none; border-radius: 15px;"
                "font-size: 11px; font-weight: 700;"
            )
        elif errors:
            style = (
                f"background-color: {COLORS['amber_soft']};"
                f"color: {COLORS['amber_dark']};"
                "border: 1px solid #FED7AA; border-radius: 15px;"
                "font-size: 11px; font-weight: 700;"
            )
        else:
            style = (
                f"background-color: {COLORS['primary_soft']};"
                f"color: {COLORS['primary_dark']};"
                "border: 1px solid #DBEAFE; border-radius: 15px;"
                "font-size: 11px; font-weight: 700;"
            )
        self.badge.setStyleSheet(style)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.activated.emit(self.index)
            event.accept()
            return
        super().mousePressEvent(event)


class OptionRow(QFrame):
    """Один редактируемый вариант ответа."""

    changed = pyqtSignal()
    remove_requested = pyqtSignal(object)

    def __init__(self, letter, text, correct, can_remove=True, parent=None):
        super().__init__(parent)
        self.setObjectName('EditorOptionRow')
        self.setProperty('correct', bool(correct))

        layout = QHBoxLayout(self)
        layout.setContentsMargins(9, 7, 8, 7)
        layout.setSpacing(9)

        self.badge = QLabel(letter)
        self.badge.setFixedSize(30, 30)
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.badge.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )
        layout.addWidget(self.badge)

        self.edit = QLineEdit()
        self.edit.setObjectName('OptionInput')
        self.edit.setPlaceholderText('Текст варианта ответа')
        self.edit.setText(text)
        self.edit.setMinimumHeight(34)
        layout.addWidget(self.edit, 1)

        self.toggle = QPushButton('✓')
        self.toggle.setObjectName('CorrectToggle')
        self.toggle.setCheckable(True)
        self.toggle.setChecked(bool(correct))
        self.toggle.setFixedSize(38, 36)
        self.toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle.setToolTip(
            'Правильный ответ. Отметьте все правильные варианты.'
        )
        layout.addWidget(self.toggle)

        self.remove_button = QPushButton()
        self.remove_button.setObjectName('IconButton')
        self.remove_button.setFixedSize(36, 36)
        self.remove_button.setIcon(make_icon('trash', COLORS['red'], 17))
        self.remove_button.setIconSize(QSize(17, 17))
        self.remove_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.remove_button.setToolTip('Удалить вариант')
        self.remove_button.setEnabled(can_remove)
        layout.addWidget(self.remove_button)

        self.edit.textChanged.connect(self.changed)
        self.toggle.toggled.connect(self._on_toggled)
        self.remove_button.clicked.connect(
            lambda: self.remove_requested.emit(self)
        )

        self._refresh_style()

    def _on_toggled(self, checked):
        self.setProperty('correct', bool(checked))
        self._refresh_style()
        self.changed.emit()

    def _refresh_style(self):
        correct = self.toggle.isChecked()
        if correct:
            badge_style = (
                f"background-color: {COLORS['green_soft']};"
                f"color: {COLORS['green_dark']};"
                "border: 1px solid #A7F3D0; border-radius: 15px;"
                "font-size: 11px; font-weight: 700;"
            )
        else:
            badge_style = (
                "background-color: #F1F5F9; color: #64748B;"
                "border: 1px solid #E2E8F0; border-radius: 15px;"
                "font-size: 11px; font-weight: 700;"
            )
        self.badge.setStyleSheet(badge_style)
        self.style().unpolish(self)
        self.style().polish(self)

    def set_letter(self, letter):
        self.badge.setText(letter)

    def set_can_remove(self, can_remove):
        self.remove_button.setEnabled(bool(can_remove))

    def text_value(self):
        return self.edit.text()

    def is_correct(self):
        return self.toggle.isChecked()


class QuestionForm(QWidget):
    """Форма редактирования одного вопроса."""

    MAX_OPTIONS = 12

    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.question = None
        self.option_rows = []
        self._loading = False
        self._build_ui()

    # ------------------------------------------------------------------
    # Построение
    # ------------------------------------------------------------------
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        question_card = QFrame()
        question_card.setObjectName('Card')
        add_shadow(question_card, blur=20, y_offset=5, alpha=20)
        card_layout = QVBoxLayout(question_card)
        card_layout.setContentsMargins(20, 16, 20, 18)
        card_layout.setSpacing(9)

        header = QHBoxLayout()
        header.setSpacing(10)
        self.lbl_counter = QLabel('ВОПРОС 1 ИЗ 1')
        self.lbl_counter.setObjectName('Overline')
        header.addWidget(self.lbl_counter)
        header.addStretch()
        self.lbl_status = QLabel()
        self.lbl_status.setStyleSheet(
            f"background-color: {COLORS['green_soft']};"
            f"color: {COLORS['green_dark']};"
            "border: 1px solid #A7F3D0; border-radius: 9px;"
            "padding: 3px 9px; font-size: 10px; font-weight: 600;"
        )
        header.addWidget(self.lbl_status)
        card_layout.addLayout(header)

        question_label = QLabel('Текст вопроса')
        question_label.setObjectName('FieldLabel')
        card_layout.addWidget(question_label)

        self.text_edit = QPlainTextEdit()
        self.text_edit.setObjectName('QuestionInput')
        self.text_edit.setPlaceholderText(
            'Введите вопрос так, как он должен отображаться в тесте…'
        )
        self.text_edit.setMinimumHeight(92)
        self.text_edit.setMaximumHeight(160)
        self.text_edit.setTabChangesFocus(True)
        self.text_edit.textChanged.connect(self._on_field_changed)
        card_layout.addWidget(self.text_edit)

        reference_header = QHBoxLayout()
        reference_header.setSpacing(8)
        reference_label = QLabel('Пояснение к ответу')
        reference_label.setObjectName('FieldLabel')
        reference_header.addWidget(reference_label)
        reference_hint = QLabel('необязательно')
        reference_hint.setObjectName('FieldHint')
        reference_header.addWidget(reference_hint)
        reference_header.addStretch()
        card_layout.addLayout(reference_header)

        self.reference_edit = QLineEdit()
        self.reference_edit.setObjectName('QuestionReference')
        self.reference_edit.setPlaceholderText(
            'Например: этот вариант соответствует требованиям безопасности'
        )
        self.reference_edit.textChanged.connect(self._on_field_changed)
        card_layout.addWidget(self.reference_edit)

        layout.addWidget(question_card)

        options_card = QFrame()
        options_card.setObjectName('Card')
        add_shadow(options_card, blur=20, y_offset=5, alpha=20)
        options_layout = QVBoxLayout(options_card)
        options_layout.setContentsMargins(20, 16, 20, 18)
        options_layout.setSpacing(9)

        options_header = QHBoxLayout()
        options_header.setSpacing(10)
        options_title = QLabel('Варианты ответов')
        options_title.setObjectName('SectionTitle')
        options_header.addWidget(options_title)
        options_header.addStretch()
        self.lbl_correct_count = QLabel('Правильных: 0')
        self.lbl_correct_count.setStyleSheet(
            "background-color: #F1F5F9; color: #64748B;"
            "border: 1px solid #E2E8F0; border-radius: 9px;"
            "padding: 3px 9px; font-size: 10px; font-weight: 600;"
        )
        options_header.addWidget(self.lbl_correct_count)
        options_layout.addLayout(options_header)

        options_hint = QLabel(
            'Отметьте ✓ у правильных вариантов. Правильных ответов '
            'может быть несколько.'
        )
        options_hint.setObjectName('SectionHint')
        options_hint.setWordWrap(True)
        options_layout.addWidget(options_hint)

        self.options_container = QWidget()
        self.options_layout = QVBoxLayout(self.options_container)
        self.options_layout.setContentsMargins(0, 2, 0, 0)
        self.options_layout.setSpacing(8)
        options_layout.addWidget(self.options_container)

        add_row = QHBoxLayout()
        add_row.setSpacing(8)
        self.btn_add_option = QPushButton('Добавить вариант')
        self.btn_add_option.setObjectName('SecondaryButton')
        self.btn_add_option.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add_option.setIcon(make_icon('plus', COLORS['primary_dark'], 17))
        self.btn_add_option.setIconSize(QSize(17, 17))
        self.btn_add_option.setFixedHeight(38)
        self.btn_add_option.clicked.connect(self.add_option)
        add_row.addWidget(self.btn_add_option)
        add_row.addStretch()
        options_layout.addLayout(add_row)

        layout.addWidget(options_card)

        self.validation_banner = QFrame()
        self.validation_banner.setObjectName('ValidationBanner')
        validation_layout = QHBoxLayout(self.validation_banner)
        validation_layout.setContentsMargins(13, 10, 13, 10)
        validation_layout.setSpacing(9)
        warning_icon = QLabel()
        warning_icon.setFixedSize(18, 18)
        warning_icon.setPixmap(
            make_icon('warning', COLORS['amber_dark'], 18).pixmap(18, 18)
        )
        warning_icon.setAlignment(Qt.AlignmentFlag.AlignTop)
        validation_layout.addWidget(warning_icon)
        self.validation_text = QLabel()
        self.validation_text.setObjectName('ValidationText')
        self.validation_text.setWordWrap(True)
        validation_layout.addWidget(self.validation_text, 1)
        self.validation_banner.hide()
        layout.addWidget(self.validation_banner)

        layout.addStretch()

    # ------------------------------------------------------------------
    # Загрузка и синхронизация
    # ------------------------------------------------------------------
    def set_question(self, question, index=0, total=1):
        self._loading = True
        try:
            self.question = question
            self.lbl_counter.setText(f'ВОПРОС {index + 1} ИЗ {total}')
            self.text_edit.setPlainText(question.text)
            self.reference_edit.setText(question.reference)
            self._rebuild_options()
        finally:
            self._loading = False
        self._refresh_meta()

    def update_position(self, index, total):
        self.lbl_counter.setText(f'ВОПРОС {index + 1} ИЗ {total}')

    def clear(self):
        self._loading = True
        try:
            self.question = None
            self.text_edit.clear()
            self.reference_edit.clear()
            self._clear_options()
        finally:
            self._loading = False
        self.validation_banner.hide()
        self.lbl_status.clear()

    def sync(self):
        self._sync_model()

    def focus_text(self):
        self.text_edit.setFocus()
        self.text_edit.moveCursor(QTextCursor.MoveOperation.Start)

    def _clear_options(self):
        while self.options_layout.count():
            item = self.options_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.option_rows = []

    def _rebuild_options(self):
        self._clear_options()
        if self.question is None:
            return
        can_remove = len(self.question.options) > 2
        for index, option in enumerate(self.question.options):
            row = OptionRow(
                option_letter(index),
                option,
                index in self.question.correct_indices,
                can_remove=can_remove,
            )
            row.changed.connect(self._on_option_changed)
            row.remove_requested.connect(self._remove_option)
            self.options_layout.addWidget(row)
            self.option_rows.append(row)
        self._update_correct_count()

    def _on_field_changed(self):
        if self._loading:
            return
        self._sync_model()

    def _on_option_changed(self):
        if self._loading:
            return
        self._sync_model()

    def _sync_model(self):
        if self._loading or self.question is None:
            return False

        before = self._question_state(self.question)
        self.question.text = self.text_edit.toPlainText()
        self.question.reference = self.reference_edit.text()
        self.question.options = [row.text_value() for row in self.option_rows]
        self.question.correct_indices = [
            index for index, row in enumerate(self.option_rows)
            if row.is_correct()
        ]
        after = self._question_state(self.question)
        if before == after:
            return False

        self._refresh_meta()
        self.changed.emit()
        return True

    @staticmethod
    def _question_state(question):
        return (
            question.text,
            tuple(question.options),
            tuple(question.correct_indices),
            question.reference,
        )

    def _refresh_meta(self):
        if self.question is None:
            return
        errors = self.question.validation_errors()
        if errors:
            self.lbl_status.setText('● Есть замечания')
            self.lbl_status.setStyleSheet(
                f"background-color: {COLORS['amber_soft']};"
                f"color: {COLORS['amber_dark']};"
                "border: 1px solid #FED7AA; border-radius: 9px;"
                "padding: 3px 9px; font-size: 10px; font-weight: 600;"
            )
            self.lbl_status.setToolTip('\n'.join(errors))
            self.validation_text.setText(
                '\n'.join(f'• {error}' for error in errors)
            )
            self.validation_banner.show()
        else:
            self.lbl_status.setText('✓ Вопрос корректен')
            self.lbl_status.setStyleSheet(
                f"background-color: {COLORS['green_soft']};"
                f"color: {COLORS['green_dark']};"
                "border: 1px solid #A7F3D0; border-radius: 9px;"
                "padding: 3px 9px; font-size: 10px; font-weight: 600;"
            )
            self.lbl_status.setToolTip('')
            self.validation_banner.hide()
        self._update_correct_count()

    def _update_correct_count(self):
        if self.question is None:
            return
        count = len(self.question.correct_indices)
        self.lbl_correct_count.setText(f'Правильных: {count}')
        if count:
            self.lbl_correct_count.setStyleSheet(
                f"background-color: {COLORS['green_soft']};"
                f"color: {COLORS['green_dark']};"
                "border: 1px solid #A7F3D0; border-radius: 9px;"
                "padding: 3px 9px; font-size: 10px; font-weight: 600;"
            )
        else:
            self.lbl_correct_count.setStyleSheet(
                "background-color: #F1F5F9; color: #64748B;"
                "border: 1px solid #E2E8F0; border-radius: 9px;"
                "padding: 3px 9px; font-size: 10px; font-weight: 600;"
            )
        at_limit = len(self.question.options) >= self.MAX_OPTIONS
        self.btn_add_option.setEnabled(not at_limit)
        self.btn_add_option.setToolTip(
            f'Достигнут предел: {self.MAX_OPTIONS} вариантов'
            if at_limit else 'Добавить ещё один вариант ответа'
        )

    # ------------------------------------------------------------------
    # Варианты ответов
    # ------------------------------------------------------------------
    def add_option(self):
        if self.question is None:
            return
        if len(self.option_rows) >= self.MAX_OPTIONS:
            return
        self._sync_model()
        if self._loading:
            return
        self.question.options.append('')
        self._loading = True
        try:
            self._rebuild_options()
        finally:
            self._loading = False
        self._refresh_meta()
        if self.option_rows:
            self.option_rows[-1].edit.setFocus()
        self.changed.emit()

    def _remove_option(self, row):
        if self.question is None or len(self.option_rows) <= 2:
            return
        try:
            index = self.option_rows.index(row)
        except ValueError:
            return

        self._sync_model()
        self.question.options.pop(index)
        self.question.correct_indices = [
            old_index - 1 if old_index > index else old_index
            for old_index in self.question.correct_indices
            if old_index != index
        ]
        self._loading = True
        try:
            self._rebuild_options()
        finally:
            self._loading = False
        self._refresh_meta()
        self.changed.emit()

    def set_enabled(self, enabled):
        self.setEnabled(bool(enabled))


class EmptyState(QWidget):
    """Заглушка, когда в базе нет ни одного вопроса."""

    add_requested = pyqtSignal()
    open_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addStretch()

        row = QHBoxLayout()
        row.addStretch()
        card = QFrame()
        card.setObjectName('Card')
        card.setMaximumWidth(560)
        add_shadow(card, blur=22, y_offset=5, alpha=22)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(34, 30, 34, 30)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon_box = QLabel()
        icon_box.setFixedSize(72, 72)
        icon_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_box.setStyleSheet(
            f"background-color: {COLORS['primary_soft']};"
            "border-radius: 22px;"
        )
        icon_box.setPixmap(
            make_icon('list_alt', COLORS['primary'], 34).pixmap(34, 34)
        )
        layout.addWidget(icon_box, 0, Qt.AlignmentFlag.AlignHCenter)

        title = QLabel('В базе пока нет вопросов')
        title.setObjectName('EmptyTitle')
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        text = QLabel(
            'Добавьте первый вопрос или откройте готовый CSV-файл — '
            'формат полностью совместим с приложением тестирования.'
        )
        text.setObjectName('EmptyText')
        text.setWordWrap(True)
        text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(text)

        buttons = QHBoxLayout()
        buttons.setSpacing(9)
        btn_add = QPushButton('Добавить вопрос')
        btn_add.setObjectName('PrimaryButton')
        btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add.setIcon(make_icon('plus', '#FFFFFF', 17))
        btn_add.setIconSize(QSize(17, 17))
        btn_add.setFixedHeight(42)
        btn_add.clicked.connect(self.add_requested)
        buttons.addWidget(btn_add)

        btn_open = QPushButton('Открыть CSV…')
        btn_open.setObjectName('GhostButton')
        btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_open.setIcon(
            make_icon('folder_open', COLORS['muted'], 17)
        )
        btn_open.setIconSize(QSize(17, 17))
        btn_open.setFixedHeight(42)
        btn_open.clicked.connect(self.open_requested)
        buttons.addWidget(btn_open)
        layout.addSpacing(4)
        layout.addLayout(buttons)

        row.addWidget(card)
        row.addStretch()
        outer.addLayout(row)
        outer.addStretch()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        apply_theme()
        self.setWindowTitle('Редактор баз вопросов')
        self.setWindowIcon(app_icon())
        self.setMinimumSize(1080, 680)
        self._apply_initial_size()

        self.base = QuestionBase()
        self.current_index = -1
        self.dirty = False
        self._refreshing_list = False
        self._row_widgets = {}
        self._fade_done = False

        self.init_ui()
        self._restore_startup()

    def _apply_initial_size(self):
        width, height = 1280, 800
        screen = self.screen()
        if screen is not None:
            available = screen.availableGeometry()
            width = min(width, max(1080, available.width() - 60))
            height = min(height, max(680, available.height() - 60))
        self.resize(width, height)

    # ------------------------------------------------------------------
    # Построение интерфейса
    # ------------------------------------------------------------------
    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(26, 20, 26, 22)
        root.setSpacing(16)

        root.addWidget(self._build_header())

        body = QHBoxLayout()
        body.setSpacing(16)
        body.addWidget(self._build_left_column())
        body.addWidget(self._build_right_area(), 1)
        root.addLayout(body, 1)

        self._install_shortcuts()

    def _build_header(self):
        header = QWidget()
        layout = QHBoxLayout(header)
        layout.setContentsMargins(2, 0, 2, 0)
        layout.setSpacing(11)

        self.logo = QLabel()
        self.logo.setFixedSize(54, 54)
        self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo.setStyleSheet(
            "background: qlineargradient(x1:0, y1:0, x2:1, y2:1,"
            " stop:0 #3B82F6, stop:1 #6366F1);"
            "border-radius: 16px;"
        )
        self.logo.setPixmap(
            make_icon('edit_note', '#FFFFFF', 27).pixmap(27, 27)
        )
        layout.addWidget(self.logo)

        titles = QVBoxLayout()
        titles.setSpacing(1)
        title = QLabel('Редактор баз вопросов')
        title.setObjectName('PageTitle')
        titles.addWidget(title)
        self.lbl_subtitle = ElidedLabel()
        self.lbl_subtitle.setObjectName('PageSubtitle')
        titles.addWidget(self.lbl_subtitle)
        layout.addLayout(titles, 1)

        self.status_chip = StatusChip()
        layout.addWidget(self.status_chip)

        self.btn_new = QPushButton('Новая')
        self.btn_new.setObjectName('GhostButton')
        self.btn_new.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_new.setFixedHeight(44)
        self.btn_new.setMinimumWidth(92)
        self.btn_new.setIcon(make_icon('file_plus', COLORS['muted'], 18))
        self.btn_new.setIconSize(QSize(18, 18))
        self.btn_new.setToolTip('Создать новую базу (Ctrl+N)')
        self.btn_new.clicked.connect(self.new_base)
        layout.addWidget(self.btn_new)

        self.btn_open = QPushButton('Открыть')
        self.btn_open.setObjectName('GhostButton')
        self.btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open.setFixedHeight(44)
        self.btn_open.setMinimumWidth(116)
        self.btn_open.setIcon(
            make_icon('folder_open', COLORS['muted'], 18)
        )
        self.btn_open.setIconSize(QSize(18, 18))
        self.btn_open.setToolTip('Открыть CSV-файл базы вопросов (Ctrl+O)')
        self.btn_open.clicked.connect(self.open_dialog)
        layout.addWidget(self.btn_open)

        self.btn_save_as = QPushButton('Сохранить как…')
        self.btn_save_as.setObjectName('GhostButton')
        self.btn_save_as.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save_as.setFixedHeight(44)
        self.btn_save_as.setMinimumWidth(162)
        self.btn_save_as.setIcon(make_icon('save', COLORS['muted'], 18))
        self.btn_save_as.setIconSize(QSize(18, 18))
        self.btn_save_as.setToolTip(
            'Сохранить базу в другой файл (Ctrl+Shift+S)'
        )
        self.btn_save_as.clicked.connect(self.save_as)
        layout.addWidget(self.btn_save_as)

        self.btn_save = QPushButton('Сохранить')
        self.btn_save.setObjectName('PrimaryButton')
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save.setFixedHeight(44)
        self.btn_save.setMinimumWidth(138)
        self.btn_save.setIcon(make_icon('save', '#FFFFFF', 18))
        self.btn_save.setIconSize(QSize(18, 18))
        self.btn_save.setToolTip('Сохранить изменения (Ctrl+S)')
        self.btn_save.clicked.connect(self.save_current)
        layout.addWidget(self.btn_save)

        return header

    def _build_left_column(self):
        card = QFrame()
        card.setObjectName('Card')
        card.setFixedWidth(372)
        add_shadow(card, blur=20, y_offset=5, alpha=20)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(15, 14, 15, 14)
        layout.setSpacing(9)

        header = QHBoxLayout()
        header.setSpacing(8)
        title = QLabel('Вопросы')
        title.setObjectName('SectionTitle')
        header.addWidget(title)
        header.addStretch()
        self.lbl_count = QLabel('0')
        self.lbl_count.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_count.setStyleSheet(
            f"background-color: {COLORS['primary_soft']};"
            f"color: {COLORS['primary_dark']}; border-radius: 10px;"
            "padding: 2px 9px; font-size: 10px; font-weight: 700;"
        )
        header.addWidget(self.lbl_count)
        layout.addLayout(header)

        self.search_edit = QLineEdit()
        self.search_edit.setObjectName('SearchInput')
        self.search_edit.setPlaceholderText('Поиск по вопросам и ответам')
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.addAction(
            make_icon('search', COLORS['subtle'], 17),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        self.search_edit.textChanged.connect(self._on_search_changed)
        layout.addWidget(self.search_edit)

        self.question_list = QListWidget()
        self.question_list.setObjectName('EditorQuestionList')
        self.question_list.setSpacing(2)
        self.question_list.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.question_list.setVerticalScrollMode(
            QListWidget.ScrollMode.ScrollPerPixel
        )
        self.question_list.setSelectionMode(
            QListWidget.SelectionMode.SingleSelection
        )
        self.question_list.currentRowChanged.connect(
            self._on_list_current_changed
        )
        layout.addWidget(self.question_list, 100)

        self.no_results = QLabel(
            'Ничего не найдено.\nПопробуйте изменить запрос.'
        )
        self.no_results.setObjectName('HistoryEmpty')
        self.no_results.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.no_results.setWordWrap(True)
        self.no_results.hide()
        layout.addWidget(self.no_results, 100)

        # Забирает свободное место, когда и список, и сообщение скрыты,
        # чтобы заголовок и подписи не растягивались по высоте.
        layout.addStretch(1)

        self.btn_add = QPushButton('Добавить вопрос')
        self.btn_add.setObjectName('PrimaryButton')
        self.btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add.setFixedHeight(42)
        self.btn_add.setIcon(make_icon('plus', '#FFFFFF', 18))
        self.btn_add.setIconSize(QSize(18, 18))
        self.btn_add.setToolTip('Создать новый вопрос (Insert)')
        self.btn_add.clicked.connect(self.add_question)
        layout.addWidget(self.btn_add)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.btn_duplicate = QPushButton('Дублировать')
        self.btn_duplicate.setObjectName('CompactGhostButton')
        self.btn_duplicate.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_duplicate.setFixedHeight(34)
        self.btn_duplicate.setIcon(
            make_icon('copy', COLORS['muted'], 15)
        )
        self.btn_duplicate.setIconSize(QSize(15, 15))
        self.btn_duplicate.setToolTip('Дублировать выбранный вопрос (Ctrl+D)')
        self.btn_duplicate.clicked.connect(self.duplicate_question)
        actions.addWidget(self.btn_duplicate, 1)

        self.btn_delete = QPushButton('Удалить')
        self.btn_delete.setObjectName('CompactDangerButton')
        self.btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_delete.setFixedHeight(34)
        self.btn_delete.setIcon(make_icon('trash', COLORS['red'], 15))
        self.btn_delete.setIconSize(QSize(15, 15))
        self.btn_delete.setToolTip('Удалить выбранный вопрос (Delete)')
        self.btn_delete.clicked.connect(self.delete_question)
        actions.addWidget(self.btn_delete, 1)
        layout.addLayout(actions)

        hint = QLabel('База сохраняется в формате CSV')
        hint.setObjectName('SectionHint')
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(hint)
        return card

    def _build_right_area(self):
        self.content_stack = QStackedWidget()

        editor_page = QWidget()
        editor_layout = QVBoxLayout(editor_page)
        editor_layout.setContentsMargins(0, 0, 0, 0)
        editor_layout.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QWidget#ScrollBody { background: transparent; }"
        )

        body = QWidget()
        body.setObjectName('ScrollBody')
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 8, 0)
        body_layout.setSpacing(14)

        self.form = QuestionForm()
        self.form.changed.connect(self._on_form_changed)
        body_layout.addWidget(self.form)
        body_layout.addStretch()
        scroll.setWidget(body)
        self.form_scroll = scroll
        editor_layout.addWidget(scroll)
        self.content_stack.addWidget(editor_page)

        self.empty_state = EmptyState()
        self.empty_state.add_requested.connect(self.add_question)
        self.empty_state.open_requested.connect(self.open_dialog)
        self.content_stack.addWidget(self.empty_state)

        return self.content_stack

    def _install_shortcuts(self):
        QShortcut(
            QKeySequence('Ctrl+N'), self, activated=self.new_base
        )
        QShortcut(
            QKeySequence('Ctrl+O'), self, activated=self.open_dialog
        )
        QShortcut(
            QKeySequence('Ctrl+S'), self, activated=self.save_current
        )
        QShortcut(
            QKeySequence('Ctrl+Shift+S'), self, activated=self.save_as
        )
        QShortcut(
            QKeySequence('Ctrl+D'), self, activated=self.duplicate_question
        )
        QShortcut(
            QKeySequence('Ctrl+F'), self, activated=self._focus_search
        )
        delete_shortcut = QShortcut(
            QKeySequence('Delete'), self.question_list
        )
        delete_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        delete_shortcut.activated.connect(self.delete_question)

        insert_shortcut = QShortcut(
            QKeySequence('Insert'), self.question_list
        )
        insert_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        insert_shortcut.activated.connect(self.add_question)

    def _focus_search(self):
        self.search_edit.setFocus()
        self.search_edit.selectAll()

    # ------------------------------------------------------------------
    # Запуск и файлы
    # ------------------------------------------------------------------
    def _restore_startup(self):
        path = config.startup_file()
        if path:
            try:
                self.open_path(path, remember=False)
                return
            except BaseError:
                pass
        self._reset_to_new()

    def _reset_to_new(self):
        self.base = QuestionBase([Question()])
        self.current_index = -1
        self.dirty = False
        self.search_edit.blockSignals(True)
        self.search_edit.clear()
        self.search_edit.blockSignals(False)
        self.refresh_list(select_index=0)
        self._update_header()

    def new_base(self):
        if not self.maybe_save_changes():
            return
        self._reset_to_new()

    def open_dialog(self):
        if not self.maybe_save_changes():
            return

        if self.base.path:
            start_dir = os.path.dirname(self.base.path)
        else:
            start_dir = config.last_dir()
        path, _ = QFileDialog.getOpenFileName(
            self,
            'Открыть базу вопросов',
            start_dir,
            'CSV-файлы (*.csv);;Все файлы (*.*)',
        )
        if not path:
            return
        self._open_with_message(path)

    def _open_with_message(self, path):
        try:
            self.open_path(path)
        except BaseError as error:
            QMessageBox.critical(
                self, 'Не удалось открыть базу', str(error)
            )
            return False
        return True

    def open_path(self, path, remember=True):
        """Открывает базу без диалогов. Возвращает True или бросает BaseError."""
        base = QuestionBase.load(path)
        self.base = base
        self.current_index = -1
        self.dirty = False
        self.search_edit.blockSignals(True)
        self.search_edit.clear()
        self.search_edit.blockSignals(False)
        self.refresh_list(select_index=0 if base.questions else -1)
        self._update_header()
        if remember:
            config.remember_file(base.path)
        return True

    def save_current(self):
        if not self.base.path:
            return self.save_as()
        return self.save_to_path(self.base.path)

    def save_as(self):
        if self.base.path:
            start_dir = os.path.dirname(self.base.path)
            suggested = os.path.basename(self.base.path)
        else:
            start_dir = config.last_dir()
            suggested = 'новая_база.csv'

        path, _ = QFileDialog.getSaveFileName(
            self,
            'Сохранить базу вопросов',
            os.path.join(start_dir, suggested),
            'CSV-файлы (*.csv)',
        )
        if not path:
            return False
        if not path.lower().endswith('.csv'):
            path += '.csv'
        return self.save_to_path(path)

    def save_to_path(self, path):
        """Проверяет и сохраняет базу по указанному пути."""
        self.form.sync()
        if not self.base.questions:
            QMessageBox.warning(
                self,
                'База не сохранена',
                'В базе нет ни одного вопроса. Добавьте хотя бы один '
                'вопрос — пустой файл тестовое приложение не загрузит.',
            )
            return False

        issues = self.base.validation_issues()
        if issues:
            self._show_validation_issues(issues)
            return False

        try:
            target = self.base.save(path)
        except BaseError as error:
            QMessageBox.critical(
                self, 'Не удалось сохранить базу', str(error)
            )
            return False

        self.dirty = False
        self._update_header()
        config.remember_file(target)
        return True

    def _show_validation_issues(self, issues):
        if issues:
            self.search_edit.blockSignals(True)
            self.search_edit.clear()
            self.search_edit.blockSignals(False)
            self.refresh_list(select_index=issues[0][0], scroll=True)

        lines = []
        for index, errors in issues[:5]:
            lines.append(f'Вопрос {index + 1}: {errors[0]}')
        if len(issues) > 5:
            lines.append(f'…и ещё {len(issues) - 5}.')

        text = (
            'Исправьте замечания, иначе вопросы не загрузятся в тесте:\n\n'
            + '\n'.join(lines)
        )
        if issues:
            text += (
                '\n\nОткрыт первый вопрос с замечаниями.'
            )
        QMessageBox.warning(self, 'База не сохранена', text)

    # ------------------------------------------------------------------
    # Список вопросов
    # ------------------------------------------------------------------
    def _matches(self, question, query):
        if not query:
            return True
        haystack = ' '.join(
            [question.text, question.reference, *question.options]
        ).casefold()
        return all(token in haystack for token in query.split())

    def refresh_list(self, select_index=None, scroll=False):
        if self._refreshing_list:
            return
        self._refreshing_list = True
        try:
            query = self.search_edit.text().strip().casefold()
            questions = self.base.questions
            visible = [
                (index, question)
                for index, question in enumerate(questions)
                if self._matches(question, query)
            ]

            self.question_list.blockSignals(True)
            try:
                self.question_list.clear()
                self._row_widgets = {}
                for index, question in visible:
                    item = QListWidgetItem()
                    item.setData(Qt.ItemDataRole.UserRole, index)
                    item.setSizeHint(QSize(0, 66))
                    item.setFlags(
                        Qt.ItemFlag.ItemIsEnabled
                        | Qt.ItemFlag.ItemIsSelectable
                    )
                    self.question_list.addItem(item)
                    row = QuestionListRow(index, question)
                    row.activated.connect(self._on_row_activated)
                    self.question_list.setItemWidget(item, row)
                    self._row_widgets[index] = row

                target = select_index
                if target is None:
                    target = self.current_index

                if visible:
                    if target not in self._row_widgets:
                        target = visible[0][0]
                else:
                    target = self.current_index if questions else -1

                if not questions:
                    self.question_list.hide()
                    self.no_results.hide()
                elif visible:
                    self.question_list.show()
                    self.no_results.hide()
                else:
                    self.question_list.hide()
                    self.no_results.show()

                self._apply_selection(target, scroll=scroll)
                self._update_count(len(visible), len(questions))
            finally:
                self.question_list.blockSignals(False)
        finally:
            self._refreshing_list = False

    def _apply_selection(self, index, scroll=False):
        if not 0 <= index < len(self.base.questions):
            index = -1

        for row_index, row in self._row_widgets.items():
            row.set_selected(row_index == index)
        self.current_index = index

        self.question_list.blockSignals(True)
        position = self._position_for_index(index)
        if position >= 0:
            self.question_list.setCurrentRow(position)
            if scroll:
                self.question_list.scrollToItem(
                    self.question_list.item(position),
                    QListWidget.ScrollHint.PositionAtCenter,
                )
        else:
            self.question_list.setCurrentRow(-1)
            self.question_list.clearSelection()
        self.question_list.blockSignals(False)

        if index >= 0:
            question = self.base.questions[index]
            if self.form.question is not question:
                self.form.set_question(
                    question, index, len(self.base.questions)
                )
                self.form_scroll.verticalScrollBar().setValue(0)
            else:
                self.form.update_position(index, len(self.base.questions))
            self.content_stack.setCurrentIndex(0)
        else:
            self.form.clear()
            self.content_stack.setCurrentIndex(1)

        self._update_actions()

    def _position_for_index(self, index):
        for position in range(self.question_list.count()):
            item = self.question_list.item(position)
            if item.data(Qt.ItemDataRole.UserRole) == index:
                return position
        return -1

    def _on_list_current_changed(self, position):
        if self._refreshing_list:
            return
        item = self.question_list.item(position)
        if item is None:
            return
        index = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(index, int) or index == self.current_index:
            return
        self._apply_selection(index)

    def _on_row_activated(self, index):
        if index == self.current_index:
            return
        self._apply_selection(index)

    def _on_search_changed(self, _text):
        if self._refreshing_list:
            return
        self.refresh_list()

    def _update_count(self, visible_count=None, total_count=None):
        total = len(self.base.questions)
        if total_count is None:
            total_count = total
        if visible_count is None:
            visible_count = total
        if self.search_edit.text().strip() and total_count:
            self.lbl_count.setText(f'{visible_count} из {total_count}')
        else:
            self.lbl_count.setText(str(total_count))

    # ------------------------------------------------------------------
    # Действия с вопросами
    # ------------------------------------------------------------------
    def add_question(self):
        self.form.sync()
        insert_at = (
            self.current_index + 1
            if 0 <= self.current_index < len(self.base.questions)
            else len(self.base.questions)
        )
        self.base.add_question(Question(), index=insert_at)
        self.dirty = True
        self._clear_search()
        self.refresh_list(select_index=insert_at, scroll=True)
        self._update_header()
        self.form.focus_text()

    def duplicate_question(self):
        if not 0 <= self.current_index < len(self.base.questions):
            return
        self.form.sync()
        new_index = self.base.duplicate_question(self.current_index)
        if new_index is None:
            return
        self.dirty = True
        self._clear_search()
        self.refresh_list(select_index=new_index, scroll=True)
        self._update_header()

    def delete_question(self):
        if not 0 <= self.current_index < len(self.base.questions):
            return
        question = self.base.questions[self.current_index]
        preview = ' '.join((question.text or 'Без текста вопроса').split())
        if len(preview) > 90:
            preview = preview[:90] + '…'

        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle('Удаление вопроса')
        box.setText(f'Удалить вопрос {self.current_index + 1}?')
        box.setInformativeText(preview)
        box.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        box.setDefaultButton(QMessageBox.StandardButton.No)
        box.exec()
        if box.clickedButton() is not box.button(
            QMessageBox.StandardButton.Yes
        ):
            return

        index = self.current_index
        self.base.remove_question(index)
        self.dirty = True
        self._clear_search()
        if self.base.questions:
            next_index = min(index, len(self.base.questions) - 1)
        else:
            next_index = -1
        self.refresh_list(select_index=next_index, scroll=True)
        self._update_header()

    def _clear_search(self):
        if self.search_edit.text():
            self.search_edit.blockSignals(True)
            self.search_edit.clear()
            self.search_edit.blockSignals(False)

    def _update_actions(self):
        has_question = (
            0 <= self.current_index < len(self.base.questions)
        )
        self.btn_duplicate.setEnabled(has_question)
        self.btn_delete.setEnabled(has_question)

    # ------------------------------------------------------------------
    # Изменения и сохранение
    # ------------------------------------------------------------------
    def _on_form_changed(self):
        if self.dirty is False:
            self.dirty = True
        question = self.form.question
        row = self._row_widgets.get(self.current_index)
        if row is not None and question is not None:
            row.update_question(question)
        self._update_header()

    def _update_header(self):
        total = len(self.base.questions)
        issues = len(self.base.validation_issues())
        word = plural_ru(total, ('вопрос', 'вопроса', 'вопросов'))

        if self.base.path:
            name = os.path.basename(self.base.path)
            subtitle = f'{name} · {total} {word}'
        else:
            name = 'Новая база'
            subtitle = f'{name} · {total} {word}'

        if issues:
            subtitle += f' · требуют внимания: {issues}'
        self.lbl_subtitle.setText(subtitle)
        self.lbl_subtitle.setToolTip(
            self.base.path if self.base.path else 'Файл ещё не сохранён'
        )

        suffix = ' *' if self.dirty else ''
        self.setWindowTitle(f'{name}{suffix} — Редактор баз вопросов')

        if self.dirty:
            self.status_chip.set_state('dirty')
        elif self.base.path:
            self.status_chip.set_state('saved')
        else:
            self.status_chip.set_state('new')

        self._update_count()

    def maybe_save_changes(self):
        """Предлагает сохранить изменения. False — действие отменено."""
        self.form.sync()
        if not self.dirty:
            return True

        name = (
            os.path.basename(self.base.path)
            if self.base.path else 'Новая база'
        )
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle('Несохранённые изменения')
        box.setText(f'Сохранить изменения в базе «{name}»?')
        box.setInformativeText(
            'Если не сохранить, внесённые изменения будут потеряны.'
        )
        box.setStandardButtons(
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel
        )
        box.setDefaultButton(QMessageBox.StandardButton.Save)
        box.setEscapeButton(QMessageBox.StandardButton.Cancel)
        box.button(QMessageBox.StandardButton.Save).setText('Сохранить')
        box.button(QMessageBox.StandardButton.Discard).setText('Не сохранять')
        box.button(QMessageBox.StandardButton.Cancel).setText('Отмена')
        box.exec()

        clicked = box.clickedButton()
        if clicked is box.button(QMessageBox.StandardButton.Save):
            return self.save_current()
        if clicked is box.button(QMessageBox.StandardButton.Discard):
            return True
        return False

    # ------------------------------------------------------------------
    # Системные события
    # ------------------------------------------------------------------
    def closeEvent(self, event):
        if self.maybe_save_changes():
            event.accept()
        else:
            event.ignore()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._fade_done:
            self._fade_done = True
            fade_in(self.centralWidget(), duration=360, start=0.0)
