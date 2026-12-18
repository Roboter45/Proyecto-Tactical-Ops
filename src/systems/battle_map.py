from collections import deque
import pyxel


class BattleMap:
    TILE_SIZE = 16
    GRID_COLS = 15
    GRID_ROWS = 10
    HAZARD_DAMAGE = 5

    def __init__(
        self,
        obstacles: set[tuple[int, int]] | None = None,
        hazard_tiles: set[tuple[int, int]] | None = None,
    ) -> None:
        # Conjunto de coordenadas (col, row) bloqueadas por muros u obstáculos fijos
        self.obstacles: set[tuple[int, int]] = (
            set(obstacles)
            if obstacles is not None
            else {
                (5, 0), (5, 1),
                (8, 2), (9, 2), (8, 3),
                (2, 4), (3, 4), (2, 5),
                (6, 7), (6, 8),
            }
        )
        # Casillas rojas de peligro que quitan vida al pasar por encima
        self.hazard_tiles: set[tuple[int, int]] = (
            set(hazard_tiles)
            if hazard_tiles is not None
            else {(4, 3)}
        )

    @property
    def width_px(self) -> int:
        # Ancho total del tablero en píxeles (útil para posicionar menús modales)
        return self.GRID_COLS * self.TILE_SIZE

    def is_wall(self, col: int, row: int) -> bool:
        return (col, row) in self.obstacles
    def is_hazard(self, col: int, row: int) -> bool:
        return (col, row) in self.hazard_tiles

    def get_unit_at(self, units: list, col: int, row: int):
        # Devuelve la unidad situada en (col, row), o None si la casilla está vacía
        for unit in units:
            if unit.x == col and unit.y == row:
                return unit
        return None

    def is_tile_free(self, units: list, col: int, row: int) -> bool:
        # Comprueba límites del tablero, obstáculos fijos y que no haya otra unidad encima
        if not (0 <= col < self.GRID_COLS and 0 <= row < self.GRID_ROWS):
            return False
        if self.is_wall(col, row):
            return False
        if self.get_unit_at(units, col, row) is not None:
            return False
        return True

    def get_reachable_tiles(
        self, unit, units: list
    ) -> dict[tuple[int, int], list[tuple[int, int]]]:
        # Calcula con BFS las casillas alcanzables y el camino paso a paso hasta cada una
        start = (unit.x, unit.y)
        paths: dict[tuple[int, int], list[tuple[int, int]]] = {start: []}
        queue = deque([start])

        while queue:
            cx, cy = queue.popleft()
            current_path = paths[(cx, cy)]

            # Solo seguimos expandiendo si no superamos el rango de movimiento de la unidad
            if len(current_path) < unit.movement_range:
                for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                    nx, ny = cx + dx, cy + dy
                    if self.is_tile_free(units, nx, ny) and (nx, ny) not in paths:
                        paths[(nx, ny)] = current_path + [(nx, ny)]
                        queue.append((nx, ny))

        del paths[start]  # Quitamos la casilla actual del personaje
        return paths

    def draw_obstacles(self) -> None:
        # Dibuja cada muro del mapa con un ligero margen interior de 1 px
        for col, row in self.obstacles:
            px = col * self.TILE_SIZE
            py = row * self.TILE_SIZE
            pyxel.rect(px + 1, py + 1, self.TILE_SIZE - 2, self.TILE_SIZE - 2, 5)
    def draw_hazards(self) -> None:
        # Dibuja cada casilla de peligro en rojo (color 8)
        for col, row in self.hazard_tiles:
            px = col * self.TILE_SIZE
            py = row * self.TILE_SIZE
            pyxel.rect(px + 1, py + 1, self.TILE_SIZE - 2, self.TILE_SIZE - 2, 8)

    def draw_move_range(
        self, reachable_tiles: dict[tuple[int, int], list[tuple[int, int]]]
    ) -> None:
        # Dibuja el área azul de movimiento debajo de las unidades y del cursor
        for col, row in reachable_tiles:
            px = col * self.TILE_SIZE
            py = row * self.TILE_SIZE
            # Recuadro azul claro (12) indicando casilla alcanzable
            pyxel.rectb(px + 1, py + 1, self.TILE_SIZE - 2, self.TILE_SIZE - 2, 12)