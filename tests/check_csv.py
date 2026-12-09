import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models import (  # noqa: E402
    Question, QuestionBase, parse_text, questions_to_text
)


def fields(question):
    return (
        question.text,
        tuple(question.options),
        tuple(question.correct_indices),
        question.reference,
    )


def check_validation():
    question = Question()
    errors = question.validation_errors()
    assert any('текст вопроса' in error for error in errors)
    assert any('вариант А' in error for error in errors)
    assert any('правильный ответ' in error for error in errors)

    question = Question(
        text='Сколько классов опасности?',
        options=['Пять', 'Четыре', 'Три'],
        correct_indices=[0],
        reference='ст. 2 № 116-ФЗ',
    )
    assert question.validation_errors() == []
    assert question.is_valid()
    assert question.correct_count() == 1

    question.correct_indices = [0, 2]
    assert question.is_valid()
    assert question.correct_count() == 2

    question.options[1] = ''
    assert any('вариант Б' in error for error in question.validation_errors())

    question.options[1] = '_Неверный'
    assert any('зарезервирован' in error for error in question.validation_errors())
    print('PASS validation')


def check_parse():
    text = (
        'Вопрос 1;Неверный;_Верный;__Норматив 1\n'
        'Вопрос 2;А;Б;_В;__Норматив 2\n'
        'Вопрос 3;А;Б\n'
        ';А;Б\n'
        'Вопрос 4;_Один;__Ссылка;Два\n'
    )
    questions = parse_text(text)
    assert len(questions) == 4
    assert questions[0].options == ['Неверный', 'Верный']
    assert questions[0].correct_indices == [1]
    assert questions[0].reference == 'Норматив 1'
    assert questions[1].correct_indices == [2]
    assert questions[2].correct_indices == []
    assert questions[2].validation_errors()
    assert questions[3].reference == 'Ссылка'
    assert questions[3].options == ['Один', 'Два']
    assert questions[3].correct_indices == [0]
    print('PASS parse')


def check_roundtrip():
    source = [
        Question(
            text='Вопрос с ; точкой с запятой и "кавычками"',
            options=['Ответ ; один', 'Ответ "два"', 'Ответ\nс переносом'],
            correct_indices=[0, 2],
            reference='п. 1; ст. 2 "Норматив"',
        ),
        Question(
            text='Второй вопрос',
            options=['Да', 'Нет'],
            correct_indices=[1],
            reference='',
        ),
    ]
    text = questions_to_text(source)
    result = parse_text(text)
    assert [fields(q) for q in result] == [fields(q) for q in source]
    print('PASS roundtrip with special characters')


def check_files():
    tmp = tempfile.mkdtemp(prefix='editor_csv_')
    try:
        source = [
            Question(
                text='Вопрос 1',
                options=['Один', 'Два', 'Три'],
                correct_indices=[0, 2],
                reference='Норматив 1',
            ),
            Question(
                text='Вопрос 2',
                options=['Да', 'Нет'],
                correct_indices=[1],
                reference='',
            ),
        ]
        path = os.path.join(tmp, 'base.csv')
        base = QuestionBase(source)
        saved = base.save(path)
        assert saved == os.path.abspath(path)
        assert os.path.exists(path)
        assert not os.path.exists(path + '.tmp')

        with open(path, 'rb') as file:
            raw = file.read()
        assert not raw.startswith(b'\xef\xbb\xbf')
        raw.decode('utf-8')

        loaded = QuestionBase.load(path)
        assert [fields(q) for q in loaded.questions] == [
            fields(q) for q in source
        ]
        assert loaded.path == os.path.abspath(path)

        # Файл в Windows-1251 читается так же, как в тестовом приложении.
        cp_path = os.path.join(tmp, 'cp1251.csv')
        cp_text = 'Вопрос;Неверный;_Верный;__Норматив\n'
        with open(cp_path, 'wb') as file:
            file.write(cp_text.encode('cp1251'))
        loaded = QuestionBase.load(cp_path)
        assert len(loaded.questions) == 1
        assert loaded.questions[0].options == ['Неверный', 'Верный']
        assert loaded.questions[0].correct_indices == [1]

        # BOM в начале UTF-8 не должен попадать в текст первого вопроса.
        bom_path = os.path.join(tmp, 'bom.csv')
        with open(bom_path, 'wb') as file:
            file.write(('\ufeff' + cp_text).encode('utf-8'))
        loaded = QuestionBase.load(bom_path)
        assert loaded.questions[0].text == 'Вопрос'

        # Пустая база — тоже корректный файл.
        empty_path = os.path.join(tmp, 'empty.csv')
        QuestionBase([]).save(empty_path)
        assert QuestionBase.load(empty_path).questions == []

        assert not os.path.exists(os.path.join(tmp, 'nested', 'base.csv'))
        nested_path = os.path.join(tmp, 'nested', 'base.csv')
        QuestionBase(source).save(nested_path)
        assert os.path.exists(nested_path)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    print('PASS files and encodings')


def check_editing():
    base = QuestionBase([
        Question(text='Первый', options=['А', 'Б'], correct_indices=[0]),
        Question(text='Второй', options=['В', 'Г'], correct_indices=[1]),
    ])
    new = base.add_question(
        Question(text='Вставленный', options=['Д', 'Е'], correct_indices=[]),
        index=1,
    )
    assert new == 1
    assert [q.text for q in base.questions] == [
        'Первый', 'Вставленный', 'Второй'
    ]

    duplicate = base.duplicate_question(0)
    assert duplicate == 1
    assert base.questions[1].text == 'Первый'
    assert base.questions[1].options == ['А', 'Б']
    base.questions[1].options[0] = 'Изменено'
    assert base.questions[0].options[0] == 'А'

    removed = base.remove_question(1)
    assert removed.text == 'Первый'
    assert len(base.questions) == 3

    issues = base.validation_issues()
    assert len(issues) == 1
    assert issues[0][0] == 1
    print('PASS editing operations')


def check_real_base():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    real_path = os.path.abspath(
        os.path.join(root, '..', 'questionsA1.csv')
    )
    if not os.path.exists(real_path):
        print('SKIP real base: ../questionsA1.csv not found')
        return

    base = QuestionBase.load(real_path)
    assert len(base.questions) >= 100, len(base.questions)
    multi = sum(
        1 for question in base.questions
        if len(question.correct_indices) > 1
    )
    assert multi > 0, multi
    assert all(question.options for question in base.questions)

    tmp = tempfile.mkdtemp(prefix='editor_real_')
    try:
        path = os.path.join(tmp, 'roundtrip.csv')
        base.save(path)
        loaded = QuestionBase.load(path)
        assert len(loaded.questions) == len(base.questions)
        for original, copy in zip(base.questions, loaded.questions):
            assert fields(original) == fields(copy)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)

    print(
        f'PASS real base: {len(base.questions)} questions, '
        f'{multi} with multiple correct answers'
    )


if __name__ == '__main__':
    check_validation()
    check_parse()
    check_roundtrip()
    check_files()
    check_editing()
    check_real_base()
    print('ALL CSV TESTS PASSED')
