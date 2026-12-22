import pyxel
from states.base_state import BaseState
from entities.pj_prueba import PjPrueba
from systems.battle_map import BattleMap
from systems.turn_manager import TurnManager
from ui.battle_hud import BattleHUD
from ui.pj_hud import pjHUD
from ui.tile_menu import TileMenu
from ui.unit_menu import UnitMenu
from ui.character_sheet import CharacterSheet

class BattleState(BaseState):
    TILE_SIZE = BattleMap.TILE_SIZE
    GRID_COLS = BattleMap.GRID_COLS
    GRID_ROWS = BattleMap.GRID_ROWS
    IMMEDIATE_HAZARD_PREVIEW = True

    def __init__(self, app, selected_class: str = "Medium") -> None:
        super().__init__(app)
        self.cursor_x = 0
        self.cursor_y = 0

        # Lista de unidades en el tablero: unidad aliada elegida y soldado rival de tipo Medium
        self.units = [
            PjPrueba(x=3, y=3, name="Soldado 1", unit_class=selected_class, team="player"),
            PjPrueba(x=11, y=6, name="Rival Medium", unit_class="Medium", team="enemy"),
        ]
        self.selected_unit = None   # Apunta al personaje seleccionado en este momento
        self.moving_unit = None     # Apunta al personaje que está ejecutando su animación de movimiento
        self.pre_move_pos: tuple[int, int] | None = None  # Casilla previa por si deshace el movimiento
        self.pre_move_hp: int | None = None               # PV previos para restaurar al cancelar
        self.pending_hazard_tiles: list[tuple[int, int]] = []  # Entradas a casillas rojas pendientes

        self.notice_timer = 0       # Para mostrar aviso temporal si pulsa fuera de rango o en opción pendiente
        self.status_notice = ""       # Mensaje contextual cuando se activa un aviso temporal
        # Diccionario: {(col, row): [(paso1_x, paso1_y), ..., (col, row)]}
        self.reachable_tiles: dict[tuple[int, int], list[tuple[int, int]]] = {}

        # Submódulos desacoplados de mapa, turnos y UI
        self.battle_map = BattleMap()
        self.turn_manager = TurnManager()
        self.hud = BattleHUD(tile_size=self.TILE_SIZE, status_y=150)
        self.health_hud = pjHUD(status_y=self.hud.status_y)
        self.tile_menu = TileMenu()
        self.unit_menu = UnitMenu()
        self.character_sheet = CharacterSheet()

    def _show_notice(self, message: str = "", duration: int = 45) -> None:
        self.status_notice = message
        self.notice_timer = duration

    def _clear_selection(self) -> None:
        if self.selected_unit is not None:
            self.selected_unit.selected = False
            self.selected_unit.color = self.selected_unit.default_color
        self.selected_unit = None
        self.pre_move_pos = None
        self.pre_move_hp = None
        self.pending_hazard_tiles.clear()
        self.reachable_tiles.clear()
        self.notice_timer = 0
        self.status_notice = ""

    def _apply_pending_hazard_damage(self, unit: PjPrueba, include_steps: bool = True) -> int:
        """Aplica el daño pendiente o por terminar encima al confirmar el turno."""
        hazard_steps = list(self.pending_hazard_tiles) if include_steps else []
        self.pending_hazard_tiles.clear()

        if unit.team != "player":
            return 0

        end_tile = (unit.x, unit.y)
        if self.battle_map.is_hazard(*end_tile) and (
            not hazard_steps or hazard_steps[-1] != end_tile
        ):
            hazard_steps.append(end_tile)

        total_damage = len(hazard_steps) * self.battle_map.HAZARD_DAMAGE
        if total_damage > 0:
            unit.take_damage(total_damage)
            self._show_notice(f"-{total_damage} PV!", 60)
        return total_damage

    def _check_player_defeat(self) -> bool:
        """Devuelve True y muestra GameOverState si alguna unidad aliada llega a 0 PV."""
        if any(u.team == "player" and u.hp <= 0 for u in self.units):
            from states.game_over_state import GameOverState

            self.moving_unit = None
            self.selected_unit = None
            self.pre_move_pos = None
            self.pre_move_hp = None
            self.pending_hazard_tiles.clear()
            self.app.set_state(GameOverState(self.app))
            return True
        return False

    def _complete_unit_action(self, unit: PjPrueba) -> bool:
        """Confirma la acción de la unidad, cierra daño de peligro y evalúa derrota."""
        if self.IMMEDIATE_HAZARD_PREVIEW:
            # En modo prototipo, los pasos ya descontaron PV al cruzar; limpia el buffer
            self.pending_hazard_tiles.clear()
        else:
            self._apply_pending_hazard_damage(unit, include_steps=True)

        self.selected_unit = None
        self.pre_move_pos = None
        self.pre_move_hp = None
        self.reachable_tiles.clear()

        if self._check_player_defeat():
            return False

        self.turn_manager.finish_unit_action(unit, self.units)
        return True

    def _undo_pending_move(self) -> None:
        """Devuelve la unidad a su casilla previa y restaura PV/daño pendiente al cancelar."""
        self.pending_hazard_tiles.clear()
        if self.selected_unit is not None and self.pre_move_pos is not None:
            ox, oy = self.pre_move_pos
            self.selected_unit.x = ox
            self.selected_unit.y = oy
            self.selected_unit.visual_x = float(ox)
            self.selected_unit.visual_y = float(oy)
            if self.pre_move_hp is not None:
                self.selected_unit.hp = self.pre_move_hp
            self.cursor_x = ox
            self.cursor_y = oy
            self.pre_move_pos = None
            self.pre_move_hp = None
            self.reachable_tiles = self.battle_map.get_reachable_tiles(
                self.selected_unit, self.units
            )

    def _update_cursor(self) -> None:
        # Movimiento libre del cursor con WASD o flechas
        if pyxel.btnp(pyxel.KEY_LEFT) or pyxel.btnp(pyxel.KEY_A):
            self.cursor_x = max(0, self.cursor_x - 1)
        elif pyxel.btnp(pyxel.KEY_RIGHT) or pyxel.btnp(pyxel.KEY_D):
            self.cursor_x = min(self.GRID_COLS - 1, self.cursor_x + 1)
        elif pyxel.btnp(pyxel.KEY_UP) or pyxel.btnp(pyxel.KEY_W):
            self.cursor_y = max(0, self.cursor_y - 1)
        elif pyxel.btnp(pyxel.KEY_DOWN) or pyxel.btnp(pyxel.KEY_S):
            self.cursor_y = min(self.GRID_ROWS - 1, self.cursor_y + 1)

    def _handle_confirm_action(self) -> None:
        # Lógica de selección, menú de unidad, movimiento o apertura de menú general con [E] o ESPACIO
        if self.selected_unit is None:
            unit_under_cursor = self.battle_map.get_unit_at(
                self.units, self.cursor_x, self.cursor_y
            )
            if unit_under_cursor is not None:
                # Solo permitimos seleccionarlo si pertenece a la fase activa y aún no ha actuado
                if unit_under_cursor.team != self.turn_manager.turn_phase:
                    self._show_notice("", 45)
                elif not unit_under_cursor.has_moved:
                    self.selected_unit = unit_under_cursor
                    self.selected_unit.selected = True
                    self.selected_unit.color = 11  # Color claro al seleccionarlo
                    self.pre_move_pos = None
                    self.pre_move_hp = None
                    self.pending_hazard_tiles.clear()
                    self.reachable_tiles = self.battle_map.get_reachable_tiles(
                        self.selected_unit, self.units
                    )
            else:
                # Sin unidad seleccionada y sobre casilla libre: abrimos el menú general
                self.tile_menu.open(
                    self.cursor_x,
                    self.cursor_y,
                    self.battle_map.is_wall(self.cursor_x, self.cursor_y),
                )
            return

        target = (self.cursor_x, self.cursor_y)
        # Si pulsa sobre la propia casilla de la unidad seleccionada, abre su menú de acciones
        if target == (self.selected_unit.x, self.selected_unit.y):
            self.pre_move_pos = None
            self.pre_move_hp = None
            self.unit_menu.open(self.selected_unit)
        elif target in self.reachable_tiles:
            # Iniciamos la animación si la casilla destino está en las alcanzables
            path = self.reachable_tiles[target]
            self.pre_move_pos = (self.selected_unit.x, self.selected_unit.y)
            self.pre_move_hp = self.selected_unit.hp
            self.pending_hazard_tiles.clear()
            self.selected_unit.selected = False
            self.selected_unit.start_move(path)
            self.moving_unit = self.selected_unit

            self.selected_unit = None
            self.reachable_tiles.clear()
            self.notice_timer = 0
            self.status_notice = ""
        else:
            self._show_notice("", 45)  # Muestra aviso ~1.5s (a 30 FPS)

    def update(self) -> None:
        if self.notice_timer > 0:
            self.notice_timer -= 1
            if self.notice_timer == 0:
                self.status_notice = ""

        # Si hay una unidad moviéndose, actualizamos su animación
        if self.moving_unit is not None:
            prev_tile = (self.moving_unit.x, self.moving_unit.y)
            finished = self.moving_unit.update_movement()
            new_tile = (self.moving_unit.x, self.moving_unit.y)

            if (
                new_tile != prev_tile
                and self.moving_unit.team == "player"
                and self.battle_map.is_hazard(*new_tile)
            ):
                if self.IMMEDIATE_HAZARD_PREVIEW:
                    self.moving_unit.take_damage(self.battle_map.HAZARD_DAMAGE)
                    self._show_notice(f"-{self.battle_map.HAZARD_DAMAGE} PV!", 45)
                else:
                    self.pending_hazard_tiles.append(new_tile)

            if finished:
                arrived_unit = self.moving_unit
                self.moving_unit = None
                self.selected_unit = arrived_unit
                self.selected_unit.selected = True
                self.selected_unit.color = 11
                self.reachable_tiles.clear()
                self.unit_menu.open(arrived_unit)
            return

        # 0. Si la tabla de datos está abierta, navegamos su guia y cerramos con [Q], [ESC] o [F]
        if self.character_sheet.is_open:
            action = self.character_sheet.update()
            if action == "CLOSED":
                self._show_notice("", 0)
            return

        # 0a. Si el menú de unidad está abierto, bloqueamos el mapa y gestionamos su acción
        if self.unit_menu.is_open:
            action = self.unit_menu.update()
            if action == "Esperar" and self.selected_unit is not None:
                self._complete_unit_action(self.selected_unit)
            elif action == "Inventario":
                if self.selected_unit is not None:
                    self.unit_menu.open(self.selected_unit)
                self._show_notice(f"{action}: proximamente", 45)
            elif action in ("CLOSED", "Cerrar"):
                self._undo_pending_move()
            return

        # 0b. Si la ventana general de estado está abierta, bloqueamos el mapa y delegamos a TileMenu
        if self.tile_menu.is_open:
            action = self.tile_menu.update()
            if action == "Saltar turno":
                self._clear_selection()
                total_hazard_damage = 0
                for unit in self.units:
                    if unit.team == "player":
                        total_hazard_damage += self._apply_pending_hazard_damage(
                            unit, include_steps=False
                        )
                if total_hazard_damage > 0:
                    self._show_notice(f"-{total_hazard_damage} PV!", 60)
                if self._check_player_defeat():
                    return
                self.turn_manager.start_new_turn(self.units)  # Paso de turno manual desde el menú general
            elif action in ("Unidades", "Opciones"):
                self._show_notice(f"{action}: proximamente | [Q]", 45)
            elif action == "Briefing":
                from states.briefing_state import BriefingState

                self.app.set_state(BriefingState(self.app))
            return  # Evita que el cursor del tablero se mueva mientras navegamos el menú

        self._update_cursor()

        # Cancelar selección con [Q] o ESC
        if self.selected_unit is not None and (
            pyxel.btnp(pyxel.KEY_Q) or pyxel.btnp(pyxel.KEY_ESCAPE)
        ):
            self._clear_selection()

        if pyxel.btnp(pyxel.KEY_E) or pyxel.btnp(pyxel.KEY_SPACE):
            self._handle_confirm_action()
        elif pyxel.btnp(pyxel.KEY_F):
            unit_under_cursor = self.battle_map.get_unit_at(
                self.units, self.cursor_x, self.cursor_y
            )
            if unit_under_cursor is not None:
                self._show_notice("", 0)
                self.character_sheet.open(self.units, unit_under_cursor)
            else:
                self._show_notice("Situa el cursor sobre una unidad", 45)

        # Volver al briefing directamente con [B]
        if pyxel.btnp(pyxel.KEY_B):
            from states.briefing_state import BriefingState

            self.app.set_state(BriefingState(self.app))

    def draw(self) -> None:
        pyxel.cls(3)

        # 1. Dibujamos los obstáculos y las casillas de peligro del mapa
        self.battle_map.draw_obstacles()
        self.battle_map.draw_hazards()

        # 2. Dibujamos el rango de movimiento para que quede debajo de los personajes y cursor
        if (
            self.selected_unit is not None
            and not self.unit_menu.is_open
            and not self.character_sheet.is_open
        ):
            self.battle_map.draw_move_range(self.reachable_tiles)

        # 3. Dibujamos todas las unidades del escuadrón y el cursor (oculto durante animación)
        for unit in self.units:
            unit.draw(self.TILE_SIZE)
        if self.moving_unit is None and not self.character_sheet.is_open:
            self.hud.draw_cursor(self.cursor_x, self.cursor_y, thickness=2)

        # 4. Dibujamos las ventanas modales por encima de todo el tablero si están activas
        self.tile_menu.draw(self.turn_manager.turn_count, self.battle_map.width_px)
        self.unit_menu.draw(self.battle_map.width_px)
        self.character_sheet.draw()

        # 5. Barra inferior de ayuda dinámica según el contexto activo y la fase del turno
        unit_at_cursor = self.battle_map.get_unit_at(
            self.units, self.cursor_x, self.cursor_y
        )
        self.hud.draw_status_bar(
            moving_unit=self.moving_unit,
            unit_menu_open=self.unit_menu.is_open,
            tile_menu_open=self.tile_menu.is_open,
            pre_move_pos=self.pre_move_pos,
            notice_timer=self.notice_timer,
            status_notice=self.status_notice,
            selected_unit=self.selected_unit,
            turn_count=self.turn_manager.turn_count,
            turn_phase=self.turn_manager.turn_phase,
            unit_at_cursor=unit_at_cursor,
            character_sheet_open=self.character_sheet.is_open,
        )

        # 6. HUD independiente de vida del jugador principal
        if not self.character_sheet.is_open:
            player_unit = next((u for u in self.units if u.team == "player"), None)
            self.health_hud.draw(player_unit)