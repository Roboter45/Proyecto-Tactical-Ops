from collections import deque
import pyxel
from states.base_state import BaseState
from entities.pj_prueba import PjPrueba
from ui.tile_menu import TileMenu
from ui.unit_menu import UnitMenu


class BattleState(BaseState):
    TILE_SIZE = 16
    GRID_COLS = 15
    GRID_ROWS = 10

    def __init__(self, app, selected_class: str = "Medium") -> None:
        super().__init__(app)
        self.cursor_x = 0
        self.cursor_y = 0

        # Lista de unidades en el tablero: unidad aliada elegida y soldado rival de tipo Medium
        self.units = [
            PjPrueba(x=3, y=3, name="Soldado 1", unit_class=selected_class, team="player"),
            PjPrueba(x=11, y=6, name="Rival Medium", unit_class="Medium", team="enemy"),
        ]
        self.selected_unit = None  # Apunta al personaje seleccionado en este momento
        self.moving_unit = None    # Apunta al personaje que está ejecutando su animación de movimiento
        self.pre_move_pos: tuple[int, int] | None = None  # Posición previa por si cancela tras moverse

        self.out_of_range_timer = 0  # Para mostrar aviso temporal si pulsa fuera de rango o en opción pendiente
        self.status_notice = ""      # Mensaje contextual cuando se activa un aviso temporal
        self.obstacles = {
            (5, 0), (5, 1),
            (8, 2), (9, 2), (8, 3),
            (2, 4), (3, 4), (2, 5),
            (6, 7), (6, 8),
        }
        # Diccionario: {(col, row): [(paso1_x, paso1_y), ..., (col, row)]}
        self.reachable_tiles: dict[tuple[int, int], list[tuple[int, int]]] = {}

        # Componentes UI desacoplados para el menú general de mapa y el menú de unidad
        self.tile_menu = TileMenu()
        self.unit_menu = UnitMenu()
        self.turn_count = 1
        self.turn_phase = "player"  # "player" -> "enemy" -> siguiente turno

    def is_tile_free(self, col: int, row: int) -> bool:
        # Comprueba límites del tablero, obstáculos fijos y que no haya otra unidad encima
        if not (0 <= col < self.GRID_COLS and 0 <= row < self.GRID_ROWS):
            return False
        if (col, row) in self.obstacles:
            return False
        if self._get_unit_at(col, row) is not None:
            return False
        return True

    def _get_unit_at(self, col: int, row: int):
        # Devuelve la unidad situada en (col, row), o None si la casilla está vacía
        for unit in self.units:
            if unit.x == col and unit.y == row:
                return unit
        return None

    def _start_new_turn(self) -> None:
        # Incrementa el contador de turno y reactiva el movimiento de todas las unidades
        self.turn_count += 1
        self.turn_phase = "player"
        for unit in self.units:
            unit.has_moved = False
            unit.selected = False
            unit.color = unit.default_color
        self.selected_unit = None
        self.pre_move_pos = None
        self.reachable_tiles.clear()

    def _finish_unit_action(self, unit: PjPrueba) -> None:
        # Confirma la acción de la unidad y avanza de fase ("player" -> "enemy" -> nuevo turno)
        moved_team = unit.team
        unit.selected = False
        unit.has_moved = True
        unit.color = 13  # Color gris/apagado indicando que ya actuó en este turno
        self.selected_unit = None
        self.pre_move_pos = None
        self.reachable_tiles.clear()

        if moved_team == "player":
            self.turn_phase = "enemy"
        else:
            self._start_new_turn()

    def _undo_pending_move(self) -> None:
        # Si abrió el menú tras desplazarse y cancela, devuelve la unidad a su casilla original
        if self.selected_unit is not None and self.pre_move_pos is not None:
            ox, oy = self.pre_move_pos
            self.selected_unit.x = ox
            self.selected_unit.y = oy
            self.selected_unit.visual_x = float(ox)
            self.selected_unit.visual_y = float(oy)
            self.cursor_x = ox
            self.cursor_y = oy
            self.pre_move_pos = None
            self.reachable_tiles = self._get_reachable_tiles(self.selected_unit)

    def _check_auto_end_turn(self) -> None:
        # Si todas las unidades ya han movido (no queda ninguna con has_moved == False), pasa de turno
        if all(unit.has_moved for unit in self.units):
            self._start_new_turn()

    def _get_reachable_tiles(self, unit: PjPrueba) -> dict[tuple[int, int], list[tuple[int, int]]]:
        start = (unit.x, unit.y)
        paths: dict[tuple[int, int], list[tuple[int, int]]] = {start: []}
        queue = deque([start])

        while queue:
            cx, cy = queue.popleft()
            current_path = paths[(cx, cy)]

            if len(current_path) < unit.movement_range:
                for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                    nx, ny = cx + dx, cy + dy
                    if self.is_tile_free(nx, ny) and (nx, ny) not in paths:
                        paths[(nx, ny)] = current_path + [(nx, ny)]
                        queue.append((nx, ny))

        del paths[start]  # Quitamos la casilla actual del personaje
        return paths

    def update(self) -> None:
        if self.out_of_range_timer > 0:
            self.out_of_range_timer -= 1
            if self.out_of_range_timer == 0:
                self.status_notice = ""

        # Si hay una unidad moviéndose, actualizamos su animación y al llegar abrimos su menú de acción
        if self.moving_unit is not None:
            finished = self.moving_unit.update_movement()
            if finished:
                arrived_unit = self.moving_unit
                self.moving_unit = None
                self.selected_unit = arrived_unit
                self.selected_unit.selected = True
                self.selected_unit.color = 11
                self.reachable_tiles.clear()
                self.unit_menu.open(arrived_unit)
            return

        # 0a. Si el menú de unidad está abierto, bloqueamos el mapa y gestionamos su acción
        if self.unit_menu.is_open:
            action = self.unit_menu.update()
            if action == "Esperar" and self.selected_unit is not None:
                self._finish_unit_action(self.selected_unit)
            elif action in ("Inventario", "Datos"):
                # Reabrimos el menú para que el jugador pueda elegir otra acción (como Esperar)
                if self.selected_unit is not None:
                    self.unit_menu.open(self.selected_unit)
                self.status_notice = f"{action}: proximamente"
                self.out_of_range_timer = 45
            elif action in ("CLOSED", "Cerrar"):
                # Si se había movido antes de abrir el menú, deshacemos el desplazamiento
                self._undo_pending_move()
            return

        # 0b. Si la ventana general de estado está abierta, bloqueamos el mapa y delegamos a TileMenu
        if self.tile_menu.is_open:
            action = self.tile_menu.update()
            if action == "Saltar turno":
                self._start_new_turn()  # Paso de turno manual desde el menú general
            elif action in ("Unidades", "Opciones"):
                self.status_notice = f"{action}: proximamente | [Q]"
                self.out_of_range_timer = 45
            elif action == "Briefing":
                from states.briefing_state import BriefingState

                self.app.set_state(BriefingState(self.app))
            return  # Evita que el cursor del tablero se mueva mientras navegamos el menú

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
        if self.selected_unit is not None and (
            pyxel.btnp(pyxel.KEY_Q) or pyxel.btnp(pyxel.KEY_ESCAPE)
        ):
            self.selected_unit.selected = False
            self.selected_unit.color = self.selected_unit.default_color
            self.selected_unit = None
            self.pre_move_pos = None
            self.reachable_tiles.clear()
            self.out_of_range_timer = 0
            self.status_notice = ""

        # 2. Lógica de selección, menú de unidad, movimiento o apertura de menú general
        if pyxel.btnp(pyxel.KEY_E) or pyxel.btnp(pyxel.KEY_SPACE):
            if self.selected_unit is None:
                unit_under_cursor = self._get_unit_at(self.cursor_x, self.cursor_y)

                if unit_under_cursor is not None:
                    # Solo permitimos seleccionarlo si pertenece a la fase activa y no ha actuado
                    if unit_under_cursor.team != self.turn_phase:
                        self.status_notice = ""
                        self.out_of_range_timer = 45
                    elif not unit_under_cursor.has_moved:
                        self.selected_unit = unit_under_cursor
                        self.selected_unit.selected = True
                        self.selected_unit.color = 11  # Color claro al seleccionarlo
                        self.pre_move_pos = None
                        self.reachable_tiles = self._get_reachable_tiles(self.selected_unit)
                else:
                    # Sin unidad seleccionada y sobre casilla libre: abrimos el menú general
                    is_wall = (self.cursor_x, self.cursor_y) in self.obstacles
                    self.tile_menu.open(self.cursor_x, self.cursor_y, is_wall)
            else:
                target = (self.cursor_x, self.cursor_y)
                # Si pulsa sobre la propia casilla de la unidad seleccionada, abre su menú de acciones
                if target == (self.selected_unit.x, self.selected_unit.y):
                    self.pre_move_pos = None
                    self.unit_menu.open(self.selected_unit)
                elif target in self.reachable_tiles:
                    path = self.reachable_tiles[target]
                    self.pre_move_pos = (self.selected_unit.x, self.selected_unit.y)
                    self.selected_unit.selected = False
                    self.selected_unit.start_move(path)
                    self.moving_unit = self.selected_unit

                    self.selected_unit = None
                    self.reachable_tiles.clear()
                    self.out_of_range_timer = 0
                    self.status_notice = ""
                else:
                    self.status_notice = ""
                    self.out_of_range_timer = 45  # Muestra aviso ~1.5s (a 30 FPS)

        # Volver al briefing directamente con [B]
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

        # 1. Dibujamos los obstáculos del mapa
        self._draw_obstacles()

        # 2. Dibujamos el rango de movimiento para que quede debajo de los personajes y cursor
        if self.selected_unit is not None and not self.unit_menu.is_open:
            self._draw_move_range()

        # 3. Dibujamos todas las unidades del escuadrón y el cursor (oculto durante animación)
        for unit in self.units:
            unit.draw(self.TILE_SIZE)
        if self.moving_unit is None:
            self._draw_cursor()

        # 4. Dibujamos las ventanas modales por encima de todo el tablero si están activas
        self.tile_menu.draw(self.turn_count, self.GRID_COLS * self.TILE_SIZE)
        self.unit_menu.draw(self.GRID_COLS * self.TILE_SIZE)

        # 5. Barra inferior de ayuda dinámica según el contexto activo y la fase del turno
        if self.moving_unit is not None:
            msg = f"Moviendo a {self.moving_unit.name}..."
        elif self.unit_menu.is_open:
            if self.status_notice:
                msg = self.status_notice
            elif self.pre_move_pos is not None:
                msg = "W/S: Elegir | [E] Aceptar | [Q] Deshacer mov"
            else:
                msg = "W/S: Elegir | [E] Aceptar | [Q] Volver"
        elif self.tile_menu.is_open:
            msg = "W/S: Elegir | [E] Aceptar | [Q] Cerrar"
        elif self.out_of_range_timer > 0:
            if self.status_notice:
                msg = self.status_notice
            else:
                # Comprobamos si el aviso viene de intentar actuar fuera de la fase actual
                unit_at_cursor = self._get_unit_at(self.cursor_x, self.cursor_y)
                if (
                    self.turn_phase == "enemy"
                    and unit_at_cursor is not None
                    and unit_at_cursor.team == "player"
                ):
                    msg = "Ya movio tu unidad | Toca mover al rival"
                elif (
                    self.turn_phase == "player"
                    and unit_at_cursor is not None
                    and unit_at_cursor.team == "enemy"
                ):
                    msg = "Primero mueve a tu unidad"
                else:
                    msg = "Fuera de rango o bloqueada | [Q]"
        elif self.selected_unit is not None:
            # Marcamos con [RIVAL] cuando la unidad seleccionada pertenece al bando enemigo
            tag = " [RIVAL]" if self.selected_unit.team == "enemy" else ""
            msg = (
                f"{self.selected_unit.name}{tag} [{self.selected_unit.unit_class}]: "
                f"[E] Mover/Accion | [Q] Cancelar"
            )
        else:
            # Mostramos el turno actual y a quién le corresponde actuar en esta fase
            fase_txt = "Turno rival" if self.turn_phase == "enemy" else "Tu turno"
            msg = f"T{self.turn_count} ({fase_txt}) | [E] Accion | [B] Briefing"

        pyxel.text(4, 150, msg, 7)