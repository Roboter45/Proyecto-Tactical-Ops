import pyxel


class PjPrueba:
    def __init__(self, x: int, y: int, name: str = "prueba 1", color: int = 8) -> None:
        self.x = x
        self.y = y
        self.name = name

        # Gestión de color: guardamos el color original para restaurarlo al cancelar o iniciar turno
        self.color = color
        self.default_color = color

        # Estados de turno y selección
        self.selected = False
        self.has_moved = False  # Controla si la unidad ya gastó su movimiento en el turno actual

        # Estadística de alcance (usada por el algoritmo BFS de BattleState)
        self.movement_range = 4

    def interact(self) -> None:
        # Alterna el estado de selección y actualiza su color visual
        self.selected = not self.selected
        self.color = 11 if self.selected else self.default_color

    def draw(self, tile_size: int) -> None:
        # Calculamos el centro exacto de la celda en píxeles
        draw_x = self.x * tile_size + tile_size // 2
        draw_y = self.y * tile_size + tile_size // 2
        radius = tile_size // 3

        # Dibujamos el cuerpo circular de la unidad con su color de estado actual
        pyxel.circ(draw_x, draw_y, radius, self.color)

        # Si está seleccionada, añadimos un aro exterior blanco (7) para destacarla
        if self.selected:
            pyxel.circb(draw_x, draw_y, radius + 2, 7)

    def can_move_to(self, target_x: int, target_y: int) -> bool:
        # Distancia Manhattan básica (mantenida como referencia o chequeo rápido sin obstáculos)
        distance = abs(self.x - target_x) + abs(self.y - target_y)
        return 0 < distance <= self.movement_range