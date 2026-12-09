import os
import shutil
import sys
import tempfile
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

TMP = tempfile.mkdtemp(prefix='editor_ui_')
os.environ['EDITOR_STATE_FILE'] = os.path.join(TMP, 'state.json')

from PyQt6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from app import config  # noqa: E402
from app.models import Question, QuestionBase  # noqa: E402
from app.styles import apply_theme  # noqa: E402
from app.ui_editor import MainWindow  # noqa: E402


def fill_question(window, text, options, correct, reference=''):
    window.form.text_edit.setPlainText(text)
    while len(window.form.option_rows) < len(options):
        window.form.add_option()
    for row, value in zip(window.form.option_rows, options):
        row.edit.setText(value)
    for index, row in enumerate(window.form.option_rows):
        row.toggle.setChecked(index in correct)
    window.form.reference_edit.setText(reference)


def main():
    app = QApplication.instance() or QApplication([])
    apply_theme(app)

    window = MainWindow()
    assert len(window.base.questions) == 1
    assert window.current_index == 0
    assert window.dirty is False
    assert window.status_chip.text() == 'Новая база'
    assert window.content_stack.currentIndex() == 0
    assert len(window.form.option_rows) == 2
    print('PASS initial window')

    fill_question(
        window,
        'Вопрос для проверки редактора',
        ['Первый вариант', 'Второй вариант', 'Третий вариант'],
        {0, 2},
        'п. 1; ст. 2',
    )
    assert window.dirty is True
    assert window.form.question.correct_indices == [0, 2]
    assert window.status_chip.text().startswith('●')
    assert '*' in window.windowTitle()
    assert window.form.validation_banner.isHidden()
    print('PASS editing and multiple correct answers')

    path = os.path.join(TMP, 'base.csv')
    assert window.save_to_path(path) is True
    assert os.path.exists(path)
    assert window.dirty is False
    assert window.status_chip.text().startswith('✓')
    assert window.base.path == os.path.abspath(path)
    assert config.load_state().get('last_file') == os.path.abspath(path)

    with open(path, 'r', encoding='utf-8') as file:
        raw = file.read()
    assert '_Первый вариант' in raw
    assert '_Третий вариант' in raw
    assert '__п. 1; ст. 2' in raw
    assert not raw.startswith('\ufeff')
    print('PASS save to CSV')

    window.open_path(path)
    assert len(window.base.questions) == 1
    assert window.dirty is False
    assert window.form.question.correct_indices == [0, 2]
    assert window.form.reference_edit.text() == 'п. 1; ст. 2'
    assert len(window.form.option_rows) == 3
    assert [row.toggle.isChecked() for row in window.form.option_rows] == [
        True, False, True
    ]
    print('PASS open saved CSV')

    window.add_question()
    assert len(window.base.questions) == 2
    assert window.current_index == 1
    assert window.dirty is True
    fill_question(
        window,
        'Уникальный вопрос про поиск',
        ['Да', 'Нет'],
        {0},
        '',
    )
    assert window.base.questions[1].is_valid()
    print('PASS add question')

    window.search_edit.setText('уникальный')
    assert window.question_list.count() == 1
    assert window.current_index == 1
    assert window.lbl_count.text() == '1 из 2'

    window.search_edit.setText('нет такого')
    assert window.question_list.count() == 0
    assert window.no_results.isHidden() is False
    assert window.current_index == 1

    window.search_edit.clear()
    assert window.question_list.count() == 2
    assert window.no_results.isHidden() is True
    print('PASS search and filter')

    window._apply_selection(0)
    window.duplicate_question()
    assert len(window.base.questions) == 3
    assert window.current_index == 1
    assert window.base.questions[1].text == 'Вопрос для проверки редактора'
    assert window.base.questions[1].correct_indices == [0, 2]
    assert window.dirty is True
    print('PASS duplicate question')

    window.base.remove_question(1)
    window.refresh_list(select_index=0)
    assert len(window.base.questions) == 2
    assert window.save_to_path(path) is True
    assert window.dirty is False
    assert len(QuestionBase.load(path).questions) == 2
    print('PASS final save')

    second = MainWindow()
    assert second.base.path == os.path.abspath(path)
    assert len(second.base.questions) == 2
    assert second.dirty is False
    assert second.content_stack.currentIndex() == 0
    second.close()
    print('PASS last file restored on startup')

    invalid_path = os.path.join(TMP, 'invalid.csv')
    window.dirty = False
    window.base = QuestionBase([
        Question(
            text='Корректный вопрос',
            options=['Да', 'Нет'],
            correct_indices=[0],
        ),
        Question(
            text='Вопрос без правильного ответа',
            options=['Первый', 'Второй'],
            correct_indices=[],
        ),
    ])
    window.current_index = -1
    window.refresh_list(select_index=0)
    window._update_header()
    with patch.object(
        QMessageBox, 'warning',
        return_value=QMessageBox.StandardButton.Ok,
    ) as warning:
        assert window.save_to_path(invalid_path) is False
    assert os.path.exists(invalid_path) is False
    assert warning.called
    message = warning.call_args.args[2]
    assert 'Вопрос 2' in message
    assert window.current_index == 1
    print('PASS validation blocks saving and opens first issue')

    window.dirty = False
    window.base = QuestionBase([])
    window.current_index = -1
    window.refresh_list()
    window._update_header()
    assert window.content_stack.currentIndex() == 1
    assert window.lbl_count.text() == '0'
    assert window.btn_duplicate.isEnabled() is False
    assert window.btn_delete.isEnabled() is False
    with patch.object(
        QMessageBox, 'warning',
        return_value=QMessageBox.StandardButton.Ok,
    ) as warning:
        assert window.save_to_path(invalid_path) is False
    assert os.path.exists(invalid_path) is False
    assert warning.called
    assert 'нет ни одного вопроса' in warning.call_args.args[2]
    print('PASS empty state and empty base protection')

    window.dirty = False
    window.close()
    app.processEvents()
    print('ALL UI TESTS PASSED')


if __name__ == '__main__':
    try:
        main()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
