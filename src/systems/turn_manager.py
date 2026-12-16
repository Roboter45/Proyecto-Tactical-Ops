class TurnManager:
    def __init__(self) -> None:
        self.turn_count = 1
        # Controla el orden obligatorio dentro de cada turno: "player" -> "enemy" -> nuevo turno
        self.turn_phase = "player"

    def start_new_turn(self, units: list) -> None:
        # Incrementa el contador de turno, devuelve la fase al jugador y reactiva todas las unidades
        self.turn_count += 1
        self.turn_phase = "player"
        for unit in units:
            unit.has_moved = False
            unit.selected = False
            unit.color = unit.default_color

    def finish_unit_action(self, unit, units: list) -> None:
        # Marca la unidad como actuada en este turno y avanza a la siguiente fase
        moved_team = unit.team
        unit.selected = False
        unit.has_moved = True
        unit.color = 13  # Color gris/apagado indicando que ya actuó en este turno

        # Si actuó el jugador pasa el control al rival; si actuó el rival se cierra el turno
        if moved_team == "player":
            self.turn_phase = "enemy"
        else:
            self.start_new_turn(units)