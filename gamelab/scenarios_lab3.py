from .game_facade import GameFacade, reset_ids
from .game_mediator import GameMediator
from .neutral_objects import Chest, Trap, EnergySource
from .terrain import Forest, Mountains


def _title(text):
    print()
    print("=" * 60)
    print(text)
    print("=" * 60)


def _new_facade(resources=1000):
    reset_ids()
    mediator = GameMediator(width=15, height=8, max_units=20, seed=1)
    mediator.create_base(1, 1, resources=resources)
    return GameFacade(mediator)


def _run(facade, commands):
    for line in commands:
        print(f"> {line}")
        print(facade.process_input(line))


def scenario_1_create():
    _title("ЛР3, сценарий 1: создание юнитов через команды и статистика")
    facade = _new_facade()
    _run(facade, [
        "create unit swordsman at 5,5",
        "create unit light at 6,5",
        "create unit cataphract at 3,3",
        "stats units",
        "stats resources",
        "map",
    ])


def scenario_2_move_attack():
    _title("ЛР3, сценарий 2: перемещение по ландшафту и атака по id")
    facade = _new_facade()
    mediator = facade.mediator
    mediator.field.set_terrain(5, 3, Mountains())
    mediator.field.set_terrain(7, 5, Forest())
    mediator.spawn_enemy("light", 9, 5)
    _run(facade, [
        "create unit swordsman at 5,5",
        "create unit cataphract at 4,4",
        "move unit 3 to 5,3",
        "move unit 2 to 7,5",
        "move unit 2 to 6,5",
        "move unit 2 to 7,5",
        "move unit 2 to 8,5",
        "attack unit 2 target 3",
        "attack unit 2 target 1",
        "attack unit 2 target 1",
        "attack unit 2 target 1",
        "attack unit 2 target 1",
        "attack unit 2 target 1",
        "stats units",
    ])


def scenario_3_buildings():
    _title("ЛР3, сценарий 3: здание, исследование, производство")
    facade = _new_facade()
    _run(facade, [
        "create unit swordsman at 5,5",
        "build barracks at 3,3",
        "research attack_upgrade",
        "produce swordsman in 1",
        "stats research",
        "stats units",
        "stats units",
        "research attack_upgrade",
        "build mine at 6,6",
        "turn",
        "stats buildings",
        "stats resources",
    ])


def scenario_4_resources():
    _title("ЛР3, сценарий 4: сбор, лечение, распределение ресурсов")
    facade = _new_facade()
    mediator = facade.mediator
    mediator.place_neutral_object(Chest(mediator.base, 80), 6, 5)
    mediator.place_neutral_object(EnergySource(), 5, 6)
    mediator.place_neutral_object(Trap(30), 5, 4)
    _run(facade, [
        "stats objects",
        "create unit swordsman at 5,5",
        "collect unit 1 from 1",
        "collect unit 1 from 1",
        "heal unit 1 from 2",
        "move unit 1 to 5,4",
        "stats units",
        "heal unit 1 from 2",
        "move unit 1 to 5,5",
        "heal unit 1 from 2",
        "build barracks at 3,3",
        "distribute 50 to 1",
        "produce spearman in 1",
        "stats buildings",
        "stats resources",
    ])


def scenario_5_errors():
    _title("ЛР3, сценарий 5: ошибки без побочных изменений")
    facade = _new_facade(resources=100)
    _run(facade, [
        "fly to the moon",
        "move unit abc to 1,1",
        "create unit swordsman at 5 5",
        "stats everything",
        "create unit dragon at 2,2",
        "create unit swordsman at 50,50",
        "build barracks at 1,1",
        "stats resources",
        "build barracks at 3,3",
        "stats resources",
        "create unit swordsman at 5,5",
        "create unit swordsman at 5,5",
        "move unit 99 to 2,2",
        "stats units",
    ])


LAB3_SCENARIOS = [
    scenario_1_create,
    scenario_2_move_attack,
    scenario_3_buildings,
    scenario_4_resources,
    scenario_5_errors,
]


def run_lab3():
    for scenario in LAB3_SCENARIOS:
        scenario()
