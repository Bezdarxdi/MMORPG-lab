import sys
from gamelab.scenarios import run_all
from gamelab.scenarios_lab3 import run_lab3
from gamelab.scenarios_lab4 import run_lab4
from gamelab.game_facade import create_game, default_game_logger


def run_game(facade):
    print("Игра началась. help - список команд, exit - выход.")
    print("Журнал пишется в game.log (текст). Переключение: set_logger console, set_format json.")
    print(facade.show_map())
    while True:
        try:
            line = input("> ")
        except EOFError:
            break
        if line.strip().lower() in ("exit", "quit"):
            break
        result = facade.process_input(line)
        if result:
            print(result)
    print("Игра окончена.")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "play"
    if mode == "demo":
        run_all()
        run_lab3()
        run_lab4()
    elif mode == "demo4":
        run_lab4()
    else:
        # with задаёт время жизни журнала: текущий логгер (в том числе файл,
        # выбранный командой set_logger file ...) закрывается и при выходе,
        # и при исключении (например, Ctrl+C).
        with default_game_logger() as logger:
            run_game(create_game(logger=logger))


if __name__ == "__main__":
    main()
