"""Модель базы вопросов и чтение/запись CSV.

Формат полностью совместим с приложением тестирования:
- разделитель полей — точка с запятой;
- правильный вариант начинается с одного символа «_»;
- пояснение к ответу начинается с двух символов «__»;
- правильных вариантов может быть несколько.
"""

import csv
import io
import os
from dataclasses import dataclass, field

LETTERS = 'АБВГДЕЖЗИКЛМНОПРСТУФХЦЧШЩЭЮЯ'
MIN_OPTIONS = 2


class BaseError(Exception):
    """Ошибка чтения или записи базы вопросов."""


def option_letter(index):
    """Буква варианта ответа: А, Б, В…"""
    if 0 <= index < len(LETTERS):
        return LETTERS[index]
    return str(index + 1)


def plural_ru(number, forms):
    """Склонение русских существительных: forms = ('ответ', 'ответа', 'ответов')."""
    number = abs(int(number))
    if number % 10 == 1 and number % 100 != 11:
        return forms[0]
    if 2 <= number % 10 <= 4 and not 12 <= number % 100 <= 14:
        return forms[1]
    return forms[2]


@dataclass
class Question:
    """Один вопрос базы."""

    text: str = ''
    options: list = field(default_factory=lambda: ['', ''])
    correct_indices: list = field(default_factory=list)
    reference: str = ''

    def __post_init__(self):
        self.text = str(self.text or '')
        self.options = [str(option or '') for option in self.options]
        # В тестовом приложении вопрос без двух вариантов не загружается.
        # В редакторе такие строки удобнее сразу показывать с пустыми полями.
        while len(self.options) < MIN_OPTIONS:
            self.options.append('')
        self.correct_indices = self._unique_indices(self.correct_indices)
        self.reference = str(self.reference or '')

    def _unique_indices(self, indices):
        result = []
        for index in indices or []:
            try:
                index = int(index)
            except (TypeError, ValueError):
                continue
            if 0 <= index < len(self.options) and index not in result:
                result.append(index)
        return sorted(result)

    def clone(self):
        return Question(
            text=self.text,
            options=list(self.options),
            correct_indices=list(self.correct_indices),
            reference=self.reference,
        )

    def is_correct(self, index):
        return index in self.correct_indices

    def set_correct(self, index, correct):
        if correct and index not in self.correct_indices:
            self.correct_indices.append(index)
            self.correct_indices.sort()
        elif not correct and index in self.correct_indices:
            self.correct_indices.remove(index)

    def correct_count(self):
        return len(self.correct_indices)

    def validation_errors(self):
        """Список замечаний, из-за которых вопрос не попадёт в тест."""
        errors = []

        if not self.text.strip():
            errors.append('Не заполнен текст вопроса.')

        if len(self.options) < MIN_OPTIONS:
            errors.append('Добавьте минимум два варианта ответа.')

        for index, option in enumerate(self.options):
            letter = option_letter(index)
            if not option.strip():
                errors.append(f'Заполните вариант {letter}.')
            elif option.strip().startswith('_'):
                errors.append(
                    f'Вариант {letter} начинается с «_» — этот символ '
                    'зарезервирован для правильных ответов.'
                )

        if not self.correct_indices:
            errors.append('Отметьте хотя бы один правильный ответ.')

        return errors

    def is_valid(self):
        return not self.validation_errors()

    def summary(self):
        """Короткая строка для списка вопросов."""
        options = len(self.options)
        correct = self.correct_count()
        return (
            f"{options} {plural_ru(options, ('вариант', 'варианта', 'вариантов'))}"
            f" · {correct} "
            f"{plural_ru(correct, ('правильный', 'правильных', 'правильных'))}"
        )


def decode_csv(raw):
    """Декодирует CSV так же, как приложение тестирования."""
    for encoding in ('utf-8-sig', 'cp1251'):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise BaseError(
        'Не удалось прочитать файл: неизвестная кодировка. '
        'Сохраните CSV в UTF-8 или Windows-1251.'
    )


def parse_text(text):
    """Разбирает CSV-текст в список вопросов, не отбрасывая некорректные."""
    questions = []
    try:
        reader = csv.reader(io.StringIO(text), delimiter=';')
        rows = list(reader)
    except csv.Error as error:
        raise BaseError(f'Не удалось разобрать CSV: {error}') from error

    for row_number, row in enumerate(rows, start=1):
        if not row:
            continue

        question_text = (row[0] or '').strip()
        if not question_text:
            continue

        options = []
        correct_indices = []
        reference = ''

        for raw_field in row[1:]:
            field = (raw_field or '').strip()
            if not field:
                continue

            if field.startswith('__'):
                reference = field[2:].strip()
            elif field.startswith('_'):
                correct_indices.append(len(options))
                options.append(field[1:].strip())
            else:
                options.append(field)

        questions.append(Question(
            text=question_text,
            options=options,
            correct_indices=correct_indices,
            reference=reference,
        ))

    return questions


def questions_to_rows(questions):
    """Превращает вопросы в строки CSV с префиксами формата."""
    rows = []
    for question in questions:
        row = [question.text.strip()]
        for index, option in enumerate(question.options):
            prefix = '_' if index in question.correct_indices else ''
            row.append(prefix + option.strip())
        reference = question.reference.strip()
        if reference:
            row.append('__' + reference)
        rows.append(row)
    return rows


def questions_to_text(questions):
    """Сериализует вопросы в CSV-текст."""
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, delimiter=';')
    writer.writerows(questions_to_rows(questions))
    return stream.getvalue()


class QuestionBase:
    """База вопросов вместе с путём к файлу."""

    def __init__(self, questions=None, path=None):
        self.questions = list(questions or [])
        self.path = os.path.abspath(path) if path else None

    @classmethod
    def from_text(cls, text, path=None):
        return cls(parse_text(text), path=path)

    @classmethod
    def load(cls, path):
        path = os.path.abspath(os.fspath(path))
        try:
            with open(path, 'rb') as file:
                raw = file.read()
        except OSError as error:
            raise BaseError(f'Не удалось открыть файл:\n{error}') from error

        return cls.from_text(decode_csv(raw), path=path)

    def add_question(self, question=None, index=None):
        question = question or Question()
        if index is None:
            index = len(self.questions)
        index = max(0, min(int(index), len(self.questions)))
        self.questions.insert(index, question)
        return index

    def remove_question(self, index):
        if 0 <= index < len(self.questions):
            return self.questions.pop(index)
        return None

    def duplicate_question(self, index):
        if not 0 <= index < len(self.questions):
            return None
        clone = self.questions[index].clone()
        self.questions.insert(index + 1, clone)
        return index + 1

    def validation_issues(self):
        """[(индекс, [ошибки])] для всех некорректных вопросов."""
        issues = []
        for index, question in enumerate(self.questions):
            errors = question.validation_errors()
            if errors:
                issues.append((index, errors))
        return issues

    def save(self, path):
        """Атомарно записывает базу в CSV в кодировке UTF-8."""
        target = os.path.abspath(os.fspath(path))
        parent = os.path.dirname(target)
        if parent:
            try:
                os.makedirs(parent, exist_ok=True)
            except OSError as error:
                raise BaseError(
                    'Не удалось создать папку для сохранения:\n'
                    f'{parent}\n\n{error}'
                ) from error

        tmp_path = target + '.tmp'
        try:
            with open(tmp_path, 'w', encoding='utf-8', newline='') as file:
                writer = csv.writer(file, delimiter=';')
                writer.writerows(questions_to_rows(self.questions))
            os.replace(tmp_path, target)
        except OSError as error:
            raise BaseError(
                'Не удалось сохранить файл:\n'
                f'{target}\n\n{error}'
            ) from error
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

        self.path = target
        return target
