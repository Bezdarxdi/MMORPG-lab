class GameFieldIterator:
    def __init__(self, field):
        self._field = field
        self._position = 0

    def __iter__(self):
        return self

    def __next__(self):
        total_cells = self._field.width * self._field.height
        while self._position < total_cells:
            y, x = divmod(self._position, self._field.width)
            self._position += 1
            unit = self._field.get_unit(x, y)
            if unit is not None:
                return unit
        raise StopIteration 
        
