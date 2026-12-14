class GameError(Exception):
    ...


class UnknownCommandError(GameError):
    ...


class CommandArgsError(GameError):
    ...
