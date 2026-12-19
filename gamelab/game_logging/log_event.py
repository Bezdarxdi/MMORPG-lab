from dataclasses import dataclass
from datetime import datetime

INFO = "INFO"
WARNING = "WARNING"
ERROR = "ERROR"
ALERT = "ALERT"
LEVELS = (INFO, WARNING, ERROR, ALERT)


@dataclass(frozen=True)
class LogEvent:
    timestamp: str
    level: str
    source: str
    message: str

    def __post_init__(self):
        if self.level not in LEVELS:
            raise ValueError(f"Unknown log level: {self.level}. Allowed: {', '.join(LEVELS)}")
        if not self.source:
            raise ValueError("Log source can't be empty.")

    @staticmethod
    def get_current_timestamp():
        return datetime.now().replace(microsecond=0).isoformat()

    @classmethod
    def now(cls, level, source, message):
        return cls(cls.get_current_timestamp(), level, source, str(message))

    @property
    def readable_timestamp(self):
        return self.timestamp.replace("T", " ")

    def __str__(self):
        return f"[{self.readable_timestamp}] [{self.level}] [{self.source}] {self.message}"
