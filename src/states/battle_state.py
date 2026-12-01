from collections import deque
import pyxel
from states.base_state import BaseState
from entities.pj_prueba import PjPrueba


class BattleState(BaseState):
    TILE_SIZE = 16
    GRID_COLS = 15
    GRID_ROWS = 10

    def __init__(self, app) -> None:
        super().__init__(app)
        self.cursor_x = 0
        self.cursor_y = 0
        self.character = PjPrueba(x=3, y=3, name="Soldado 1")
        self.out_of_range_timer = 0  # Para mostrar aviso temporal si pulsa fuera de rango
        self.obstacles = {
            (5, 0), (5, 1),
            (8, 2), (9, 2), (8, 3),
            (2, 4), (3, 4), (2, 5),
            (6, 7), (6, 8),
        }
        self.reachable_tiles = set()

    def is_tile_free(self, col: int, row: int) -> bool:
        return (
            0 <= col < self.GRID_COLS
            and 0 <= row < self.GRID_ROWS
            and (col, row) not in self.obstacles
        )

    def _get_reachable_tiles(self) -> set:
        start = (self.character.x, self.character.y)
        visited = {start: 0}
        queue = deque([start])

        while queue:
            cx, cy = queue.popleft()
            steps = visited[(cx, cy)]

            if steps < self.character.movement_range:
                for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                    nx, ny = cx + dx, cy + dy
                    if self.is_tile_free(nx, ny) and (nx, ny) not in visited:
                        visited[(nx, ny)] = steps + 1
                        queue.append((nx, ny))

        del visited[start]  # Quitamos la casilla actual del personaje
        return set(visited.keys())

    def update(self) -> None:
        if self.out_of_range_timer > 0:
            self.out_of_range_timer -= 1

        # 1. Movimiento libre del cursor con WASD o flechas
        if pyxel.btnp(pyxel.KEY_LEFT) or pyxel.btnp(pyxel.KEY_A):
            self.cursor_x = max(0, self.cursor_x - 1)
        elif pyxel.btnp(pyxel.KEY_RIGHT) or pyxel.btnp(pyxel.KEY_D):
            self.cursor_x = min(self.GRID_COLS - 1, self.cursor_x + 1)
        elif pyxel.btnp(pyxel.KEY_UP) or pyxel.btnp(pyxel.KEY_W):
            self.cursor_y = max(0, self.cursor_y - 1)
        elif pyxel.btnp(pyxel.KEY_DOWN) or pyxel.btnp(pyxel.KEY_S):
            self.cursor_y = min(self.GRID_ROWS - 1, self.cursor_y + 1)

        # Cancelar selección con [Q] o ESC
        if self.character.selected and (
            pyxel.btnp(pyxel.KEY_Q) or pyxel.btnp(pyxel.KEY_ESCAPE)
        ):
            self.character.selected = False
            self.character.color = 8
            self.reachable_tiles.clear()
            self.out_of_range_timer = 0

        # 2. Lógica de selección y colocación con [E] o ESPACIO
        if pyxel.btnp(pyxel.KEY_E) or pyxel.btnp(pyxel.KEY_SPACE):
            if not self.character.selected:
                # Si el personaje no está seleccionado, comprobamos si el cursor está sobre él
                if (
                    self.cursor_x == self.character.x
                    and self.cursor_y == self.character.y
                ):
                    self.character.selected = True
                    self.character.color = 11  # Cambia a color claro al seleccionarlo
                    self.reachable_tiles = self._get_reachable_tiles()
            else:
                # Solo movemos si la casilla destino está en las alcanzables dando rodeo
                if (self.cursor_x, self.cursor_y) in self.reachable_tiles:
                    self.character.x = self.cursor_x
                    self.character.y = self.cursor_y
                    self.character.selected = False
                    self.character.color = 8  # Vuelve a su color normal
                    self.reachable_tiles.clear()
                    self.out_of_range_timer = 0
                else:
                    self.out_of_range_timer = 45  # Muestra aviso ~1.5s (a 30 FPS)

        # Volver al briefing
        if pyxel.btnp(pyxel.KEY_B):
            from states.briefing_state import BriefingState

            self.app.set_state(BriefingState(self.app))

    def _draw_obstacles(self) -> None:
        for col, row in self.obstacles:
            px = col * self.TILE_SIZE
            py = row * self.TILE_SIZE
            pyxel.rect(px + 1, py + 1, self.TILE_SIZE - 2, self.TILE_SIZE - 2, 5)

    def _draw_move_range(self) -> None:
        for col, row in self.reachable_tiles:
            px = col * self.TILE_SIZE
            py = row * self.TILE_SIZE
            # Recuadro azul claro (12) indicando casilla alcanzable
            pyxel.rectb(px + 1, py + 1, self.TILE_SIZE - 2, self.TILE_SIZE - 2, 12)

    def _draw_cursor(self) -> None:
        x = self.cursor_x * self.TILE_SIZE
        y = self.cursor_y * self.TILE_SIZE
        s = self.TILE_SIZE - 1
        arm = 4

        pyxel.line(x, y, x + arm, y, 10)
        pyxel.line(x, y, x, y + arm, 10)
        pyxel.line(x + s - arm, y, x + s, y, 10)
        pyxel.line(x + s, y, x + s, y + arm, 10)
        pyxel.line(x, y + s - arm, x, y + s, 10)
        pyxel.line(x, y + s, x + arm, y + s, 10)
        pyxel.line(x + s - arm, y + s, x + s, y + s, 10)
        pyxel.line(x + s, y + s - arm, x + s, y + s, 10)

    def draw(self) -> None:
        pyxel.cls(3)

        # Dibujamos los obstáculos del mapa
        self._draw_obstacles()

        # Dibujamos el rango de movimiento para que quede debajo del personaje y cursor
        if self.character.selected:
            self._draw_move_range()

        self.character.draw(self.TILE_SIZE)
        self._draw_cursor()

        # Texto de ayuda dinámico según estado
        if self.out_of_range_timer > 0:
            msg = "Fuera de rango o bloqueada | [Q]"
        elif self.character.selected:
            msg = "WASD: Cursor | [E] Mover | [Q] Cancelar"
        else:
            msg = "WASD: Mover cursor | [E] Seleccionar | [B] Briefing"
        pyxel.text(4, 150, msg, 7)