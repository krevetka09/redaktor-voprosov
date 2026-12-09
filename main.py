import sys
import traceback

from PyQt6.QtCore import QLibraryInfo, QLocale, QTranslator
from PyQt6.QtWidgets import QApplication, QMessageBox

from app import config
from app.icons import app_icon
from app.styles import apply_theme
from app.ui_editor import MainWindow


def _set_app_user_model_id():
    """Идентификатор для панели задач Windows (иконка и ярлык)."""
    if sys.platform != 'win32':
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            config.APP_USER_MODEL_ID
        )
    except (AttributeError, OSError):
        pass


def _show_unexpected_error(error_type, error, tb):
    """Показывает ошибку вместо тихого завершения собранного exe."""
    details = ''.join(traceback.format_exception(error_type, error, tb))
    try:
        QMessageBox.critical(
            None, 'Непредвиденная ошибка',
            'Программа столкнулась с ошибкой:\n\n'
            f'{error}\n\nПодробности:\n{details[-1500:]}'
        )
    finally:
        sys.__excepthook__(error_type, error, tb)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(config.APP_NAME)
    app.setOrganizationName(config.APP_ORGANIZATION)
    app.setWindowIcon(app_icon())
    _set_app_user_model_id()
    apply_theme(app)

    translator = QTranslator()
    translations_path = QLibraryInfo.path(
        QLibraryInfo.LibraryPath.TranslationsPath
    )
    locale = QLocale(QLocale.Language.Russian, QLocale.Country.Russia)
    if translator.load(locale, 'qtbase', '_', translations_path):
        app.installTranslator(translator)
        app.translator = translator

    sys.excepthook = _show_unexpected_error

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
