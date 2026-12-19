import os
from .errors import SaveFileError
from .file_validator import make_save_text


class GameSaver:
    def save(self, engine, filename):
        memento = engine.create_memento()
        text = make_save_text(memento.to_json())
        temp = filename + ".tmp"
        try:
            with open(temp, "w", encoding="utf-8", newline="\n") as file:
                file.write(text)
            os.replace(temp, filename)
        except OSError as error:
            if os.path.exists(temp):
                os.remove(temp)
            raise SaveFileError(f"не удалось записать {filename}: {error.strerror}") from None
        return memento
