SOURCE = "COMBAT"


class CombatSystem:
    def __init__(self, logger):
        self._logger = logger

    def calculate_damage(self, attacker, target, defense_bonus=0):
        damage = attacker.attack_unit(target, defense_bonus)
        if target.is_alive():
            self._logger.info(SOURCE, f"{attacker} deals {damage} damage to {target} "
                                      f"(terrain defense {defense_bonus}), {target} health "
                                      f"{target.health.value}/{target.health.max_value}")
        else:
            self._logger.alert(SOURCE, f"Unit {target} destroyed by {attacker} (damage {damage})!")
        return damage
