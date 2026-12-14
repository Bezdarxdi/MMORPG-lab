class Health :
    def __init__(self, value, max_value = None):
        if value < 0 :
            raise ValueError("Health can't be negative.")
        self._value = value
        self._max_value = value if max_value is None else max_value 

    @property
    def value(self):
        return self._value

    @property
    def max_value(self):
        return self._max_value
    
    def decrease(self, amount):
        if amount < 0 :
            raise ValueError("Amount can't be negative.")
        self._value = max(0,self._value - amount)

    def increase(self,amount):
        if amount < 0 :
            raise ValueError("Amount can't be negative.")
        self._value = min(self._max_value,self._value + amount)

    def restore(self):
        self._value = self._max_value

    def is_zero(self):
        return self._value == 0

    
class Armor:
    def __init__(self,value):
        if value < 0 :
            raise ValueError("Armor can't be negative.")
        self._value = value

    @property
    def value(self):
        return self._value
    
    def reduce_damage(self,damage):
        return max(0,damage-self._value)

    def increase(self, amount):
        if amount < 0 :
            raise ValueError("Amount can't be negative.")
        self._value = self._value + amount

    
class Attack:
    def __init__(self,value):
        if value < 0 :
            raise ValueError("Attack can't be negative.")
        self._value = value

    @property
    def value(self):
        return self._value
    
    def calculate_damage(self,target_armor):
        return target_armor.reduce_damage(self.value)
    
    def increase(self, amount):
        if amount < 0 :
            raise ValueError("Amount can't be negative.")
        self._value = self._value + amount

    def decrease(self, amount):
        if amount < 0 :
            raise ValueError("Amount can't be negative.")
        self._value = max(0, self._value - amount)
