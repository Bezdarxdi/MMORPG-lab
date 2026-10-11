import copy
import random

from gamelab.factories import InfantryFactory, ArcherFactory, CavalryFactory
from gamelab.game_field import GameField
from gamelab.infantry import Infantry

def build_field():                  # просто для упрощения создания демо-сценариев
    field = GameField(12, 6, 20)
    field.fill_with(InfantryFactory(), "swordsman", 3)
    field.fill_with(ArcherFactory(), "light", 2)
    field.fill_with(CavalryFactory(), "cataphract", 2)
    return field

def try_fill():                         #показывает, как работает автозаполнение и фабрики
    field = build_field()
    print(f"Units on the field: {len(field)} from {field.max_units}")
    for unit in field:
        print(unit.get_type(), unit.x, unit.y)

def try_deepcopy():         #показывает, что копирование действительно глубокое
    field = build_field()
    copied = copy.deepcopy(field)
    og_unit = next(iter(field))
    copied_unit = copied.get_unit(og_unit.x, og_unit.y)
    print(f"Og_unit's health = {og_unit.health.value}; Copied_unit's health = {copied_unit.health.value}")
    og_unit.health.decrease(50)
    print(og_unit is copied_unit)
    print(f"Og_unit's health = {og_unit.health.value}; Copied_unit's health = {copied_unit.health.value}")
    print(f"Length ogField = {len(field)}; Length copiedField = {len(copied)}")

def try_move_and_transfer():            #показывает работу перемещения и передачи владения
    field = build_field()
    unit = next(iter(field))
    old_x, old_y = unit.x, unit.y
    print(f"Before move: {unit.get_type()} at ({old_x}, {old_y})")
    field.move_unit(old_x, old_y, 11, 5)
    print(f"After move: ({unit.x}, {unit.y})")
    print(f"Old cell is empty: {field.get_unit(old_x, old_y) is None}")
    print(f"Units on the field: {len(field)}")
    new_field = field.transfer()
    print(f"Old field length = {len(field)}; New field length = {len(new_field)}")
    print(f"Same unit object in new field: {new_field.get_unit(11, 5) is unit}")

def try_iterator():                     #показывает работу удаления и массового действия
    field = build_field()
    first = next(iter(field))
    print(f"Before: {first.get_type()} health = {first.health.value}")
    for unit in field:
        unit.health.decrease(10)
    print(f"After:  {first.get_type()} health = {first.health.value}")
    removed = 0
    for unit in field:
        if isinstance(unit, Infantry):
            field.remove_unit(unit.x, unit.y)
            removed += 1
    print(f"Removed infantry: {removed}")
    print(f"Left on the field: {len(field)}")
    for unit in field:
        print(unit.get_type(), unit.x, unit.y)

if __name__ == "__main__":
    random.seed(42)
    try_fill()
    print("===============\n===============")
    try_deepcopy()
    print("===============\n===============")
    try_move_and_transfer()
    print("===============\n===============")
    try_iterator()