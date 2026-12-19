BUILDING_COSTS = {
    "barracks": 120,
    "mine": 100,
}

BUILDING_SYMBOLS = {
    "barracks": "K",
    "mine": "M",
}

MINE_INCOME = 25


class Building:
    _next_id = 1

    def __init__(self, kind, x, y):
        if kind not in BUILDING_COSTS:
            raise ValueError(f"Неизвестное здание: {kind}. Доступно: {', '.join(BUILDING_COSTS)}")
        self._id = Building._next_id
        Building._next_id += 1
        self._kind = kind
        self._x = x
        self._y = y

    @staticmethod
    def reset_ids():
        Building._next_id = 1

    @staticmethod
    def next_id():
        return Building._next_id

    @staticmethod
    def set_next_id(value):
        Building._next_id = value

    def restore_id(self, building_id):
        self._id = building_id

    @property
    def id(self):
        return self._id

    @property
    def kind(self):
        return self._kind

    @property
    def x(self):
        return self._x

    @property
    def y(self):
        return self._y

    def __str__(self):
        return f"{self._kind.capitalize()} (ID={self._id})"

    def symbol(self):
        return BUILDING_SYMBOLS[self._kind]
