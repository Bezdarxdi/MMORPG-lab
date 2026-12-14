"""Получатели журнала: консоль, файл, «никуда».

ILogger.log(event) — общий контракт (его же реализует LoggingProxy).
BaseLogger.write(line) — запись уже отформатированной строки: через него
прокси передаёт строку получателю, не форматируя её второй раз.
"""
import sys
from abc import ABC, abstractmethod
from .errors import LogConfigError, LogWriteError
from .log_event import LogEvent, INFO, WARNING, ERROR, ALERT
from .formatters import ILogFormatter, TextFormatter


class ILogger(ABC):
    @abstractmethod
    def log(self, event):
        """Записать событие LogEvent."""

    @abstractmethod
    def set_formatter(self, formatter):
        """Сменить адаптер формата."""

    @property
    def is_enabled(self):
        return True

    def close(self):
        """Освободить ресурсы. По умолчанию нечего освобождать."""

    # Явное время жизни: with SomeLogger(...) as logger: ... -> close() даже при исключении.
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    # Короткие помощники, чтобы игровой код не собирал LogEvent руками.
    def event(self, level, source, message):
        if self.is_enabled:
            self.log(LogEvent.now(level, source, message))

    def info(self, source, message):
        self.event(INFO, source, message)

    def warning(self, source, message):
        self.event(WARNING, source, message)

    def error(self, source, message):
        self.event(ERROR, source, message)

    def alert(self, source, message):
        self.event(ALERT, source, message)


class BaseLogger(ILogger):
    kind = ""

    def __init__(self, formatter=None):
        self._formatter = formatter if formatter is not None else TextFormatter()

    @property
    def formatter(self):
        return self._formatter

    def set_formatter(self, formatter):
        if not isinstance(formatter, ILogFormatter):
            raise LogConfigError("Formatter must implement ILogFormatter.")
        self._formatter = formatter

    def log(self, event):
        self.write(self._formatter.format(event))

    @abstractmethod
    def write(self, line):
        """Вывести одну готовую строку."""

    def __str__(self):
        return self.kind


class NullLogger(BaseLogger):
    """«Нулевой» логгер: ничего не делает."""
    kind = "null"

    @property
    def is_enabled(self):
        return False

    def log(self, event):
        pass

    def write(self, line):
        pass


class ConsoleLogger(BaseLogger):
    """Пишет в стандартный вывод через print()."""
    kind = "console"

    def __init__(self, formatter=None, stream=None):
        super().__init__(formatter)
        self._stream = stream

    def write(self, line):
        # sys.stdout берётся в момент записи, чтобы работало перенаправление вывода.
        print(line, file=self._stream if self._stream is not None else sys.stdout, flush=True)


class FileLogger(BaseLogger):
    """Пишет в файл (utf-8). Файл открывается в конструкторе и закрывается в close().

    Время жизни задаётся явно: with FileLogger(...) as logger: ... закрывает файл
    и при успехе, и при исключении; LoggingProxy закрывает старый файловый
    логгер при переключении. __del__ для закрытия не используется.
    """
    kind = "file"

    def __init__(self, path, formatter=None, mode="a"):
        super().__init__(formatter)
        if mode not in ("a", "w"):
            raise LogConfigError("File mode must be 'a' (append) or 'w' (overwrite).")
        if not path:
            raise LogConfigError("Не указано имя файла: set_logger file <имя>.")
        self._path = str(path)
        try:
            self._file = open(self._path, mode, encoding="utf-8")
        except OSError as error:
            raise LogConfigError(f"Не удалось открыть файл журнала '{path}': {error.strerror}") from error

    @property
    def path(self):
        return self._path

    @property
    def closed(self):
        return self._file is None

    def write(self, line):
        if self._file is None:
            raise LogWriteError(f"Файл журнала '{self._path}' уже закрыт")
        try:
            self._file.write(line + "\n")
            self._file.flush()
        except (OSError, ValueError) as error:
            self.close()
            raise LogWriteError(f"Ошибка записи в '{self._path}': {error}") from error

    def close(self):
        if self._file is not None:
            file, self._file = self._file, None
            file.close()

    def __str__(self):
        return f"file {self._path}"


NULL_LOGGER = NullLogger()

LOGGER_KINDS = ("console", "file", "null")


def create_logger(kind, path=None, formatter=None):
    """Логгер по строковому имени (console|file <path>|null)."""
    key = str(kind).strip().lower()
    if key == "console":
        return ConsoleLogger(formatter)
    if key == "file":
        return FileLogger(path, formatter)
    if key == "null":
        return NullLogger(formatter)
    raise LogConfigError(f"Неизвестный логгер: {kind}. Доступно: {', '.join(LOGGER_KINDS)}")
