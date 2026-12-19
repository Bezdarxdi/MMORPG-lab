from .errors import SaveFileError
from .game_memento import FORMAT_VERSION, body_checksum

SIGNATURE = "GAME_SAVE_V1"
VERSION_PREFIX = "VERSION "
CHECKSUM_PREFIX = "CRC32 "


def make_save_text(body):
    return (f"{SIGNATURE}\n{VERSION_PREFIX}{FORMAT_VERSION}\n"
            f"{CHECKSUM_PREFIX}{body_checksum(body)}\n{body}")


class FileValidator:
    @staticmethod
    def validate_signature(file):
        line = file.readline().rstrip("\n")
        if line != SIGNATURE:
            raise SaveFileError(f"неверная сигнатура файла: ожидалось {SIGNATURE}")

    @staticmethod
    def validate_version(file):
        line = file.readline().rstrip("\n")
        if not line.startswith(VERSION_PREFIX):
            raise SaveFileError("нет строки с версией формата")
        try:
            version = int(line[len(VERSION_PREFIX):])
        except ValueError:
            raise SaveFileError("версия формата должна быть числом") from None
        if version != FORMAT_VERSION:
            raise SaveFileError(f"версия формата {version} не поддерживается (нужна {FORMAT_VERSION})")

    @staticmethod
    def validate_checksum(file):
        line = file.readline().rstrip("\n")
        if not line.startswith(CHECKSUM_PREFIX):
            raise SaveFileError("нет строки с контрольной суммой")
        expected = line[len(CHECKSUM_PREFIX):].strip().lower()
        body = file.read()
        actual = body_checksum(body)
        if actual != expected:
            raise SaveFileError(f"контрольная сумма не совпадает (в файле {expected}, "
                                f"посчитано {actual}): файл повреждён или изменён")
        return body

    @staticmethod
    def check(filename):
        try:
            with open(filename, encoding="utf-8", newline="") as file:
                FileValidator.validate_signature(file)
                FileValidator.validate_version(file)
                return FileValidator.validate_checksum(file)
        except FileNotFoundError:
            raise SaveFileError(f"файл {filename} не найден") from None
        except UnicodeDecodeError:
            raise SaveFileError(f"файл {filename} не в кодировке UTF-8") from None
        except OSError as error:
            raise SaveFileError(f"не удалось прочитать {filename}: {error.strerror}") from None

    @staticmethod
    def validate(filename):
        try:
            FileValidator.check(filename)
            return True
        except SaveFileError:
            return False
