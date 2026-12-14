"""Адаптер: приводит LogEvent к строке нужного формата.

Логгеры и прокси знают только интерфейс ILogFormatter.format(event) -> str,
а каждый адаптер внутри пользуется своим средством: f-строкой, модулем json,
модулем csv.
"""
import csv
import io
import json
from abc import ABC, abstractmethod
from .errors import LogConfigError


def _one_line(text):
    return str(text).replace("\r\n", " ").replace("\n", " ").replace("\r", " ")


class ILogFormatter(ABC):
    name = ""

    @abstractmethod
    def format(self, event):
        """Вернуть одну строку (без перевода строки в конце)."""

    def __str__(self):
        return self.name


class TextFormatter(ILogFormatter):
    """[2025-05-08 14:23:01] [INFO] [USER] move unit 1 to 5,5"""
    name = "text"

    def format(self, event):
        return (f"[{event.readable_timestamp}] [{event.level}] "
                f"[{_one_line(event.source)}] {_one_line(event.message)}")


class JsonFormatter(ILogFormatter):
    """{"timestamp":"2025-05-08T14:23:01","level":"INFO","source":"USER","message":"..."}

    Экранирование кавычек, обратных слэшей и переводов строк делает json.dumps,
    поэтому строка всегда валидный JSON и одна запись = одна строка файла.
    """
    name = "json"

    def format(self, event):
        record = {
            "timestamp": event.timestamp,
            "level": event.level,
            "source": event.source,
            "message": event.message,
        }
        return json.dumps(record, ensure_ascii=False, separators=(",", ":"))


class CsvFormatter(ILogFormatter):
    """2025-05-08 14:23:01;INFO;USER;move unit 1 to 5,5

    В полях ';' и переводы строк заменяются пробелами (требование задания),
    остальное (кавычки) экранирует csv.writer.
    """
    name = "csv"
    delimiter = ";"

    def _clean(self, value):
        return _one_line(value).replace(self.delimiter, " ")

    def format(self, event):
        buffer = io.StringIO()
        writer = csv.writer(buffer, delimiter=self.delimiter, lineterminator="")
        writer.writerow([
            self._clean(event.readable_timestamp),
            self._clean(event.level),
            self._clean(event.source),
            self._clean(event.message),
        ])
        return buffer.getvalue()


_FORMATTERS = {
    "text": TextFormatter,
    "json": JsonFormatter,
    "csv": CsvFormatter,
}

FORMATTER_KINDS = tuple(_FORMATTERS)


def create_formatter(kind):
    """Фабричный метод: форматтер по строковому имени (text|json|csv)."""
    key = str(kind).strip().lower()
    if key not in _FORMATTERS:
        raise LogConfigError(f"Неизвестный формат: {kind}. Доступно: {', '.join(FORMATTER_KINDS)}")
    return _FORMATTERS[key]()
