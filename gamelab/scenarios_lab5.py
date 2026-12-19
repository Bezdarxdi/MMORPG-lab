import os
from .game_facade import GameFacade, reset_ids
from .game_mediator import GameMediator
from .neutral_objects import Chest, Altar
from .terrain import Forest, Swamp
from .game_logging import LoggingProxy, ConsoleLogger, TextFormatter

SAVE_DIR = "saves"


def _path(name):
    return os.path.join(SAVE_DIR, name)


def _title(text):
    print()
    print("=" * 60)
    print(text)
    print("=" * 60)


def _new_game(proxy):
    reset_ids()
    mediator = GameMediator(width=12, height=8, max_units=20, seed=5, logger=proxy)
    mediator.field.set_terrain(7, 2, Forest())
    mediator.field.set_terrain(8, 2, Swamp())
    mediator.create_base(1, 1)
    mediator.place_neutral_object(Chest(mediator.base, 60), 9, 6)
    mediator.place_neutral_object(Altar(), 2, 6)
    return GameFacade(mediator)


def _run(facade, commands):
    for line in commands:
        print(f"> {line}")
        result = facade.process_input(line)
        if result:
            print("  " + result.replace("\n", "\n  "))


def scenario_1_save(facade):
    _title("ЛР5, сценарий 1: сохранение текущего состояния")
    _run(facade, [
        "create unit swordsman at 5,5",
        "move unit 1 to 6,6",
        "move unit 1 to 7,7",
        "build barracks at 3,2",
        "research attack_upgrade",
        "distribute 40 to 1",
        "spawn enemy light at 8,7",
        "turn",
        f"save {_path('game1.sav')}",
    ])
    with open(_path("game1.sav"), encoding="utf-8") as file:
        print("(первые строки файла):")
        for _ in range(4):
            print("  " + file.readline().rstrip("\n"))


def scenario_2_load(facade):
    _title("ЛР5, сценарий 2: загрузка сохранённого состояния")
    _run(facade, [
        "move unit 1 to 7,6",
        "create unit spearman at 4,4",
        "stats units",
        f"load {_path('game1.sav')}",
        "stats",
    ])


def scenario_3_corrupted(facade):
    _title("ЛР5, сценарий 3: загрузка повреждённого файла")
    with open(_path("game1.sav"), "rb") as file:
        data = bytearray(file.read())
    position = data.index(b'"gold"')
    data[position + 1] = ord("G")
    with open(_path("broken.sav"), "wb") as file:
        file.write(bytes(data))
    print("(в broken.sav изменён один байт: \"gold\" -> \"Gold\")")
    _run(facade, [
        "stats resources",
        f"load {_path('broken.sav')}",
        "stats resources",
    ])
    with open(_path("bad_signature.sav"), "w", encoding="utf-8") as file:
        file.write("NOT_A_SAVE\nVERSION 1\nCRC32 00000000\n{}")
    with open(_path("game1.sav"), encoding="utf-8", newline="") as file:
        text = file.read()
    with open(_path("future.sav"), "w", encoding="utf-8", newline="") as file:
        file.write(text.replace("VERSION 1", "VERSION 2", 1))
    _run(facade, [
        f"load {_path('bad_signature.sav')}",
        f"load {_path('future.sav')}",
        f"load {_path('missing.sav')}",
        "load",
    ])


def scenario_4_mid_game(facade):
    _title("ЛР5, сценарий 4: сохранение во время игры и продолжение без перезапуска")
    _run(facade, [
        f"save {_path('mid.sav')}",
        "attack unit 1 target 2",
        "attack unit 1 target 2",
        "stats units",
        f"load {_path('mid.sav')}",
        "stats units",
        "attack unit 1 target 2",
    ])


def scenario_5_links(facade):
    _title("ЛР5, сценарий 5: связи после загрузки (Observer, id, независимость снимка)")
    engine = facade.engine
    memento = engine.create_memento()
    alias = memento
    print(f"alias is memento: {alias is memento} (присваивание - та же ссылка)")
    unit = facade.mediator.find_unit(1)
    unit.take_damage(1000)
    print(f"Юнит 1 погиб, у базы юнитов: {facade.mediator.base.unit_count}")
    print(f"В снимке юнит 1 по-прежнему жив: hp {memento.units_data[0].health}")
    engine.restore(memento)
    print(f"После restore у базы юнитов: {facade.mediator.base.unit_count}, "
          f"подписчиков у юнита 1: {facade.mediator.find_unit(1).observers_count}")
    facade.mediator.find_unit(1).take_damage(1000)
    print(f"Восстановленный юнит снова погиб, у базы юнитов: {facade.mediator.base.unit_count}")
    _run(facade, ["create unit light at 5,5"])


LAB5_SCENARIOS = [
    scenario_1_save,
    scenario_2_load,
    scenario_3_corrupted,
    scenario_4_mid_game,
    scenario_5_links,
]


def run_lab5():
    os.makedirs(SAVE_DIR, exist_ok=True)
    with LoggingProxy(ConsoleLogger(), TextFormatter()) as proxy:
        facade = _new_game(proxy)
        for scenario in LAB5_SCENARIOS:
            scenario(facade)
