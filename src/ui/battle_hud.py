import pyxel


class BattleHUD:
    def __init__(self, tile_size: int, status_y: int = 150) -> None:
        self.tile_size = tile_size
        self.status_y = status_y  # Coordenada Y donde se pinta la barra inferior de texto

    def draw_cursor(self, cursor_x: int, cursor_y: int, thickness: int = 2) -> None:
        x = cursor_x * self.tile_size
        y = cursor_y * self.tile_size
        s = self.tile_size
        arm = 5
        t = thickness
        character_sheet_open: bool = False,
        col = 10

        # Arriba-izquierda
        pyxel.rect(x, y, arm, t, col)
        pyxel.rect(x, y, t, arm, col)

        # Arriba-derecha
        pyxel.rect(x + s - arm, y, arm, t, col)
        pyxel.rect(x + s - t, y, t, arm, col)

        # Abajo-izquierda
        pyxel.rect(x, y + s - t, arm, t, col)
        pyxel.rect(x, y + s - arm, t, arm, col)

        # Abajo-derecha
        pyxel.rect(x + s - arm, y + s - t, arm, t, col)
        pyxel.rect(x + s - t, y + s - arm, t, arm, col)

    def draw_status_bar(
        self,
        moving_unit,
        unit_menu_open: bool,
        tile_menu_open: bool,
        pre_move_pos: tuple[int, int] | None,
        notice_timer: int,
        status_notice: str,
        selected_unit,
        turn_count: int,
        turn_phase: str,
        unit_at_cursor,
        character_sheet_open: bool = False,
    ) -> None:
        # Selecciona el mensaje de ayuda inferior según la prioridad del estado actual
        if moving_unit is not None:
            msg = f"Moviendo a {moving_unit.name}..."
        elif character_sheet_open:
            msg = status_notice or "W/S: Dato | A/D: Unidad | [Q]/[F] Cerrar"
        elif unit_menu_open:
            # Si venimos de desplazarnos, avisamos que [Q] deshace el movimiento
            if status_notice:
                msg = status_notice
            elif pre_move_pos is not None:
                msg = "W/S: Elegir | [E] Aceptar | [Q] Deshacer mov"
            else:
                msg = "W/S: Elegir | [E] Aceptar | [Q] Volver"
        elif tile_menu_open:
            msg = "W/S: Elegir | [E] Aceptar | [Q] Cerrar"
        elif notice_timer > 0:
            # Avisos temporales por opciones pendientes o acciones fuera de fase/rango
            if status_notice:
                msg = status_notice
            elif (
                turn_phase == "enemy"
                and unit_at_cursor is not None
                and unit_at_cursor.team == "player"
            ):
                msg = "Ya movio tu unidad | Toca mover al rival"
            elif (
                turn_phase == "player"
                and unit_at_cursor is not None
                and unit_at_cursor.team == "enemy"
            ):
                msg = "Primero mueve a tu unidad"
            else:
                msg = "Fuera de rango o bloqueada | [Q]"
        elif selected_unit is not None:
            # Textos compactos para dejar despejada la esquina donde dibuja HealthHUD
            if selected_unit.team == "enemy":
                msg = f"{selected_unit.name} [RIVAL]: [E] Mov/Acc | [Q] Canc"
            else:
                msg = f"{selected_unit.name} [{selected_unit.unit_class}]: [E] Mov/Acc | [Q] Canc"
        else:
            # Vista libre del tablero: indica turno, fase y atajo [F] si hay unidad bajo el cursor
            if unit_at_cursor is not None:
                fase_short = "Rival" if turn_phase == "enemy" else "Aliado"
                msg = f"T{turn_count} ({fase_short}) | [E] Acc | [F] Datos | [B] Brief"
            else:
                fase_txt = "Turno rival" if turn_phase == "enemy" else "Tu turno"
                msg = f"T{turn_count} ({fase_txt}) | [E] Accion | [B] Briefing"

        pyxel.text(4, self.status_y, msg, 7)