from .errors import SaveFileError
from .file_validator import FileValidator
from .game_memento import GameMemento


class GameLoader:
    def load(self, filename):
        body = FileValidator.check(filename)
        try:
            return GameMemento.from_json(body)
        except ValueError as error:
            raise SaveFileError(f"файл {filename} повреждён: {error}") from None
