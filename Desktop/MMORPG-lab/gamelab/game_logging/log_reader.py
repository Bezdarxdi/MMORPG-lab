"""Десериализация журнала: явное чтение записей обратно в LogEvent.

Отдельные функции, а не оператор ввода. Нужны для проверки, что каждый
форматтер пишет данные без потерь, и для чтения файла журнала.
"""
import csv
import json
import re
from .errors import LogConfigError
from .log_event import LogEvent

_TEXT_RE = re.compile(r"^\[(?P<ts>[^\]]+)\] \[(?P<level>[A-Z]+)\] \[(?P<source>[^\]]*)\] (?P<message>.*)$")


def _iso(timestamp):
    return timestamp.strip().replace(" ", "T", 1)


def parse_log_line(line, kind):
    line = line.rstrip("\r\n")
    if kind == "json":
        data = json.loads(line)
        return LogEvent(data["timestamp"], data["level"], data["source"], data["message"])
    if kind == "csv":
        row = next(csv.reader([line], delimiter=";"))
        if len(row) != 4:
            raise ValueError(f"CSV record must have 4 fields: {line!r}")
        return LogEvent(_iso(row[0]), row[1], row[2], row[3])
    if kind == "text":
        match = _TEXT_RE.match(line)
        if match is None:
            raise ValueError(f"Not a text log record: {line!r}")
        return LogEvent(_iso(match["ts"]), match["level"], match["source"], match["message"])
    raise LogConfigError(f"Unknown log format: {kind}")


def read_log_file(path, kind):
    with open(path, encoding="utf-8") as file:
        return [parse_log_line(line, kind) for line in file if line.strip()]
