import sys
from .errors import LogConfigError, LogWriteError
from .formatters import ILogFormatter, TextFormatter, create_formatter
from .loggers import ILogger, NullLogger, create_logger


class LoggingProxy(ILogger):
    """Прокси журнала: тот же интерфейс ILogger, что у логгеров.

    Хранит текущего получателя (_current_logger) и адаптер формата (_formatter),
    позволяет менять их на лету. Предметных операций не выполняет: только
    форматирует событие один раз и отдаёт строку получателю.
    Если получатель — тоже прокси, строка проходит через него без повторного
    форматирования, так что одно событие = одна запись.
    """

    def __init__(self, logger=None, formatter=None):
        self._formatter = formatter if formatter is not None else TextFormatter()
        self._current_logger = logger if logger is not None else NullLogger()
        self._current_logger.set_formatter(self._formatter)
        self._last_error = None

    @property
    def current_logger(self):
        return self._current_logger

    @property
    def formatter(self):
        return self._formatter

    @property
    def last_error(self):
        return self._last_error

    @property
    def is_enabled(self):
        return self._current_logger.is_enabled

    def log(self, event):
        if not self.is_enabled:
            return
        self.write(self._formatter.format(event))

    def write(self, line):
        try:
            self._current_logger.write(line)
        except LogWriteError as error:
            self._on_write_error(error)

    def _on_write_error(self, error):
        # Игра не должна падать из-за журнала: сообщаем в stderr и отключаем
        # сломанного получателя (его файл уже закрыт в FileLogger.write).
        self._last_error = error
        print(f"[logging] {error}. Логирование отключено (set_logger ... чтобы включить).",
              file=sys.stderr)
        broken, self._current_logger = self._current_logger, NullLogger(self._formatter)
        broken.close()

    def set_logger(self, logger):
        if logger is self:
            raise LogConfigError("Прокси не может ссылаться сам на себя.")
        if not isinstance(logger, ILogger):
            raise LogConfigError("Logger must implement ILogger.")
        if logger is self._current_logger:
            return
        old, self._current_logger = self._current_logger, logger
        logger.set_formatter(self._formatter)
        old.close()

    def set_formatter(self, formatter):
        if not isinstance(formatter, ILogFormatter):
            raise LogConfigError("Formatter must implement ILogFormatter.")
        self._formatter = formatter
        self._current_logger.set_formatter(formatter)

    def set_logger_from_string(self, kind, path=None):
        # Сначала создаём новый логгер (может упасть, например файл не открылся),
        # и только потом меняем текущий: при ошибке прежний остаётся рабочим.
        self.set_logger(create_logger(kind, path, self._formatter))

    def set_formatter_from_string(self, kind):
        self.set_formatter(create_formatter(kind))

    def close(self):
        self._current_logger.close()

    def __str__(self):
        return f"LoggingProxy(logger={self._current_logger}, format={self._formatter})"
