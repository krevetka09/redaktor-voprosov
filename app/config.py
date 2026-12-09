"""Пути приложения и запоминание последнего открытого файла."""

import json
import os
import sys

APP_NAME = 'Редактор баз вопросов'
APP_ORGANIZATION = 'Редактор баз вопросов'
APP_USER_MODEL_ID = 'redaktor.baz.voprosov'

ICON_FILENAME = 'app_icon.ico'
SVG_ICON_FILENAME = 'editor_icon.svg'
STATE_FILENAME = 'state.json'


def _application_dir():
    """Папка с программой: корень проекта или папка с exe-файлом."""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(os.path.abspath(sys.executable))
    package_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(package_dir)


BASE_DIR = _application_dir()


def _find_file(filename, subdirs=('',)):
    """Ищет файл рядом с программой и во встроенных ресурсах exe."""
    roots = [BASE_DIR]
    bundle_dir = getattr(sys, '_MEIPASS', None)
    if bundle_dir:
        roots.append(bundle_dir)

    for root in roots:
        for subdir in subdirs:
            path = os.path.join(root, subdir, filename) if subdir else (
                os.path.join(root, filename)
            )
            if os.path.exists(path):
                return path

    fallback_dir = subdirs[-1] if subdirs else ''
    return os.path.join(BASE_DIR, fallback_dir, filename) if fallback_dir else (
        os.path.join(BASE_DIR, filename)
    )


def icon_path():
    """Путь к иконке приложения (ICO)."""
    return _find_file(ICON_FILENAME, ('', 'assets'))


def svg_icon_path():
    """Путь к исходной SVG-иконке."""
    return _find_file(SVG_ICON_FILENAME, ('', 'assets'))


def documents_dir():
    """Папка «Документы» текущего пользователя."""
    try:
        from PyQt6.QtCore import QStandardPaths
        path = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DocumentsLocation
        )
    except Exception:
        path = ''
    if not path:
        path = os.path.join(os.path.expanduser('~'), 'Documents')
    return path


def _default_state_path():
    """Файл с последним открытым файлом и папкой диалогов."""
    override = os.environ.get('EDITOR_STATE_FILE', '').strip()
    if override:
        return os.path.abspath(os.path.expanduser(override))

    appdata = os.environ.get('APPDATA', '').strip()
    if not appdata:
        appdata = os.path.join(os.path.expanduser('~'), '.config')
    return os.path.join(appdata, 'RedaktorBazVoprosov', STATE_FILENAME)


STATE_FILE = _default_state_path()


def load_state():
    """Читает состояние приложения. При ошибке возвращает пустой словарь."""
    try:
        with open(STATE_FILE, 'r', encoding='utf-8-sig') as file:
            data = json.load(file)
    except (OSError, ValueError, TypeError):
        return {}
    return data if isinstance(data, dict) else {}


def save_state(state):
    """Атомарно сохраняет состояние приложения."""
    path = STATE_FILE
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    tmp_path = path + '.tmp'
    try:
        with open(tmp_path, 'w', encoding='utf-8') as file:
            json.dump(state, file, ensure_ascii=False, indent=2)
            file.write('\n')
        os.replace(tmp_path, path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
    return path


def remember_file(path):
    """Запоминает последний успешно открытый или сохранённый файл."""
    path = os.path.abspath(os.fspath(path))
    state = load_state()
    state['last_file'] = path
    state['last_dir'] = os.path.dirname(path)
    try:
        save_state(state)
    except OSError:
        pass
    return state


def startup_file():
    """Файл, который нужно открыть при запуске, или пустая строка."""
    path = load_state().get('last_file')
    if isinstance(path, str) and path.strip():
        path = os.path.abspath(os.path.expanduser(path.strip()))
        if os.path.exists(path):
            return path
    return ''


def last_dir():
    """Папка для диалогов открытия и сохранения."""
    state = load_state()
    path = state.get('last_dir')
    if isinstance(path, str) and path.strip() and os.path.isdir(path):
        return path
    return documents_dir()
