"""Демонстрационные сценарии ЛР4: подсистема логирования.

Сценарии 1-4 повторяют обязательные примеры ТЗ в грамматике нашей игры
(вместо 'attack unit 1 at goblin' - 'attack unit 1 target 3' и т.п.).
Сценарий 5 показывает смену ландшафта, ошибку открытия файла и ошибку записи.
"""
import os
from .game_facade import GameFacade, reset_ids
from .game_mediator import GameMediator
from .neutral_objects import Chest, EnergySource
from .game_logging import LoggingProxy, read_log_file

JSON_LOG = "game_log.json"


def _title(text):
    print()
    print("=" * 60)
    print(text)
    print("=" * 60)


def _new_game(proxy):
    """Небольшое поле из одной равнины, база в (1,1), журнал - общий proxy."""
    reset_ids()
    mediator = GameMediator(width=12, height=8, max_units=20, seed=4, logger=proxy)
    mediator.create_base(1, 1)
    return GameFacade(mediator)


def _run(facade, commands):
    for line in commands:
        print(f"> {line}")
        result = facade.process_input(line)
        if result:
            print(f"  -> {result}")


def _show_file(path):
    print(f"(содержимое {path}):")
    with open(path, encoding="utf-8") as file:
        for line in file:
            print("  " + line.rstrip("\n"))


def scenario_1_console_text(proxy):
    _title("ЛР4, сценарий 1: логирование в консоль в текстовом формате")
    facade = _new_game(proxy)
    facade.mediator.spawn_enemy("light", 7, 5)          # враг id=1
    _run(facade, [
        "set_logger console",
        "set_format text",
        "create unit swordsman at 4,5",                 # ваш id=2
        "move unit 2 to 5,5",
        "move unit 2 to 6,5",
        "attack unit 2 target 1",
    ])


def scenario_2_file_json(proxy):
    _title("ЛР4, сценарий 2: логирование в файл в формате JSON")
    if os.path.exists(JSON_LOG):
        os.remove(JSON_LOG)
    facade = _new_game(proxy)
    _run(facade, [
        f"set_logger file {JSON_LOG}",
        "set_format json",
        "build barracks at 3,3",
        "research attack_upgrade",
    ])
    print("(в консоль журнал не пишется)")
    _show_file(JSON_LOG)
    events = read_log_file(JSON_LOG, "json")
    print(f"Прочитано обратно функцией read_log_file: {len(events)} событий, "
          f"источники: {sorted({e.source for e in events})}")


def scenario_3_alert_and_null(proxy):
    _title("ЛР4, сценарий 3: гибель юнита (ALERT), отключение и повторное включение")
    facade = _new_game(proxy)
    facade.mediator.spawn_enemy("light", 6, 5)           # враг id=1, 6 hp после пары ударов
    _run(facade, [
        "set_logger console",
        "set_format text",
        "create unit swordsman at 5,5",                  # id=2
        "attack unit 2 target 1",
        "attack unit 2 target 1",
        "attack unit 2 target 1",
        "attack unit 2 target 1",
        "set_logger null",
        "create unit spearman at 3,6",
        "set_logger console",
        "stats resources",
    ])
    print("(создание копейщика в журнал не попало, но юнит есть:",
          facade.mediator.base.unit_count, "юнита у базы)")


def scenario_4_switch_format(proxy):
    _title("ЛР4, сценарий 4: переключение форматов на лету через прокси")
    facade = _new_game(proxy)
    mediator = facade.mediator
    mediator.place_neutral_object(Chest(mediator.base, 40), 6, 5)
    mediator.place_neutral_object(Chest(mediator.base, 25), 4, 6)
    mediator.place_neutral_object(EnergySource(), 5, 6)
    _run(facade, [
        "set_logger console",
        "create unit swordsman at 5,5",                  # id=1
        "set_format csv",
        "collect unit 1 from 1",
        "set_format text",
        "collect unit 1 from 2",
        "set_format json",
        "turn",
    ])


def scenario_5_env_and_errors(proxy):
    _title("ЛР4, сценарий 5: окружение (ENV), ошибки команд и ошибки журнала")
    facade = _new_game(proxy)
    _run(facade, [
        "set_logger console",
        "set_format text",
        "terrain swamp at 7,7",
        "terrain mountains at 1,1",
        "fly to the moon",
        "set_format xml",
        "set_logger file no_such_dir/game.log",
        "stats log",
    ])
    print("Ошибка записи: файл журнала внезапно закрыт извне.")
    path = "lab4_write_error.log"
    _run(facade, [f"set_logger file {path}"])
    proxy.current_logger.close()                         # имитация сбоя
    _run(facade, ["terrain forest at 2,5", "stats log"])
    os.remove(path)


LAB4_SCENARIOS = [
    scenario_1_console_text,
    scenario_2_file_json,
    scenario_3_alert_and_null,
    scenario_4_switch_format,
    scenario_5_env_and_errors,
]


def run_lab4():
    # Один прокси на все сценарии; with закрывает последний логгер при выходе.
    with LoggingProxy() as proxy:
        for scenario in LAB4_SCENARIOS:
            proxy.set_logger_from_string("null")
            scenario(proxy)
