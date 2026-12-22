import textwrap
import pyxel
from entities.pj_prueba import UNIT_CLASSES
from systems.battle_map import BattleMap


class CharacterSheet:
    FIELD_KEYS = (
        "Clase",
        "PV",
        "Movimiento",
        "PV max",
        "Bando",
        "Posicion",
        "Estado",
    )

    def __init__(self) -> None:
        self.is_open = False
        self.index = 0
        self.units: list = []
        self.unit_index = 0

    @property
    def current_unit(self):
        if not self.units:
            return None
        return self.units[self.unit_index]

    def open(self, units: list, selected_unit=None) -> None:
        self.is_open = True
        self.index = 0
        self.units = list(units)
        self.unit_index = 0

        if selected_unit is not None:
            for i, unit in enumerate(self.units):
                if unit is selected_unit:
                    self.unit_index = i
                    break

    def close(self) -> None:
        self.is_open = False

    def update(self) -> str | None:
        """Navega por la guia de datos y entre unidades. Devuelve 'CLOSED' al cerrar o None."""
        if pyxel.btnp(pyxel.KEY_UP) or pyxel.btnp(pyxel.KEY_W):
            self.index = (self.index - 1) % len(self.FIELD_KEYS)
        elif pyxel.btnp(pyxel.KEY_DOWN) or pyxel.btnp(pyxel.KEY_S):
            self.index = (self.index + 1) % len(self.FIELD_KEYS)
        elif (pyxel.btnp(pyxel.KEY_LEFT) or pyxel.btnp(pyxel.KEY_A)) and len(self.units) > 1:
            self.unit_index = (self.unit_index - 1) % len(self.units)
        elif (pyxel.btnp(pyxel.KEY_RIGHT) or pyxel.btnp(pyxel.KEY_D)) and len(self.units) > 1:
            self.unit_index = (self.unit_index + 1) % len(self.units)
        elif (
            pyxel.btnp(pyxel.KEY_Q)
            or pyxel.btnp(pyxel.KEY_ESCAPE)
            or pyxel.btnp(pyxel.KEY_F)
        ):
            self.close()
            return "CLOSED"
        return None

    def _get_field_info(self, unit) -> dict[str, tuple[str, str]]:
        """Devuelve (valor_resumen, explicacion) para cada campo real de la unidad."""
        class_desc = UNIT_CLASSES.get(unit.unit_class, {}).get("desc", "Sin descripcion")
        team_txt = "Rival" if unit.team == "enemy" else "Aliado"
        turn_status = "Actuado" if unit.has_moved else "Listo"
        dmg = BattleMap.HAZARD_DAMAGE
        cols, rows = BattleMap.GRID_COLS, BattleMap.GRID_ROWS

        return {
            "Clase": (
                unit.unit_class,
                f"Tipo de unidad: {class_desc}. Define su movilidad, PV maximos y color en el tablero.",
            ),
            "PV": (
                f"{unit.hp:02d}/{unit.max_hp:02d}",
                f"Vida actual. Las casillas rojas quitan {dmg} PV. Si un aliado llega a 0 PV, es derrota.",
            ),
            "Movimiento": (
                str(unit.movement_range),
                "Casillas maximas que avanza por turno en 4 direcciones (rodeando muros y unidades).",
            ),
            "PV max": (
                str(unit.max_hp),
                "Tope de vida segun la clase. Sirve de referencia para el color de la barra de PV.",
            ),
            "Bando": (
                team_txt,
                "Equipo (Aliado o Rival). Solo pueden seleccionarse las unidades del bando en fase activa.",
            ),
            "Posicion": (
                f"({unit.x}, {unit.y})",
                f"Coordenadas (col, fila) en el tablero de {cols}x{rows}. La esquina superior izquierda es (0, 0).",
            ),
            "Estado": (
                turn_status,
                "Indica si aun puede actuar este turno (Listo) o si ya completo su accion (Actuado).",
            ),
        }

    def _draw_rounded_box(
        self, x: int, y: int, w: int, h: int, fill_col: int, border_col: int
    ) -> None:
        """Dibuja un recuadro con esquinas redondeadas de radio 2 px."""
        pyxel.rect(x + 1, y + 2, w - 2, h - 4, fill_col)
        pyxel.rect(x + 2, y + 1, w - 4, h - 2, fill_col)

        pyxel.line(x + 2, y, x + w - 3, y, border_col)
        pyxel.line(x + 2, y + h - 1, x + w - 3, y + h - 1, border_col)
        pyxel.line(x, y + 2, x, y + h - 3, border_col)
        pyxel.line(x + w - 1, y + 2, x + w - 1, y + h - 3, border_col)

        pyxel.pset(x + 1, y + 1, border_col)
        pyxel.pset(x + w - 2, y + 1, border_col)
        pyxel.pset(x + 1, y + h - 2, border_col)
        pyxel.pset(x + w - 2, y + h - 2, border_col)

    def _draw_portrait(self, unit, fx: int, fy: int, fw: int, fh: int) -> None:
        """Cuadro negro provisional; sustituir por el sprite (p. ej. pyxel.blt) cuando haya diseno."""
        border_col = 8 if unit.team == "enemy" else 7
        self._draw_rounded_box(fx, fy, fw, fh, fill_col=0, border_col=border_col)

    def draw(self) -> None:
        if not self.is_open:
            return
        unit = self.current_unit
        if unit is None:
            return

        active_key = self.FIELD_KEYS[self.index]
        field_info = self._get_field_info(unit)

        # Geometria ajustada a 240x160 dejando libre la barra inferior (status_y=150)
        main_x, main_y, main_w, main_h = 4, 4, 172, 101
        menu_x, menu_y, menu_w, menu_h = 175, 4, 61, 101
        desc_x, desc_y, desc_w, desc_h = 4, 109, 232, 37

        # 1. Sombras primero para no solapar el interior de los paneles vecinos
        pyxel.rect(main_x + 2, main_y + 2, main_w, main_h, 0)
        pyxel.rect(menu_x + 2, menu_y + 2, menu_w, menu_h, 0)
        pyxel.rect(desc_x + 2, desc_y + 2, desc_w, desc_h, 0)

        # 2. Fondos y marcos en estilo Pyxel
        pyxel.rect(main_x, main_y, main_w, main_h, 1)
        pyxel.rectb(main_x, main_y, main_w, main_h, 7)
        pyxel.rect(menu_x, menu_y, menu_w, menu_h, 1)
        pyxel.rectb(menu_x, menu_y, menu_w, menu_h, 7)
        pyxel.rect(desc_x, desc_y, desc_w, desc_h, 1)
        pyxel.rectb(desc_x, desc_y, desc_w, desc_h, 7)

        # 3. Retrato negro provisional (izquierda arriba)
        self._draw_portrait(unit, fx=10, fy=10, fw=48, fh=48)

        # 4. Identidad y PV (izquierda abajo) con resaltado al seleccionarlos en NAVEGAR
        hp_color = (
            8 if unit.hp * 4 <= unit.max_hp
            else 10 if unit.hp * 2 <= unit.max_hp
            else 11
        )
        pyxel.text(10, 63, unit.name[:13], 10)

        if active_key == "Clase":
            pyxel.rectb(8, 72, 55, 9, 10)
        pyxel.text(10, 74, f"Clase: {unit.unit_class[:6]}", unit.default_color)

        if active_key == "PV":
            pyxel.rectb(8, 82, 55, 17, 10)
        pyxel.text(10, 84, f"PV: {unit.hp:02d}/{unit.max_hp:02d}", hp_color)

        bar_x, bar_y, bar_w, bar_h = 10, 92, 48, 5
        pyxel.rect(bar_x, bar_y, bar_w, bar_h, 5)
        if unit.max_hp > 0 and unit.hp > 0:
            fill_w = max(1, int((bar_w - 2) * unit.hp / unit.max_hp))
            pyxel.rect(bar_x + 1, bar_y + 1, fill_w, bar_h - 2, hp_color)

        # 5. Cabecera de la ficha
        title = "< Datos Personaje >" if len(self.units) > 1 else "Datos Personaje"
        title_w = len(title) * 4 - 1
        title_x = 66 + (106 - title_w) // 2
        pyxel.text(title_x, 11, title, 10)
        pyxel.line(66, 19, 171, 19, 5)

        # 6. Filas de datos con resaltado vinculado al indice derecho
        team_txt = "Rival" if unit.team == "enemy" else "Aliado"
        team_col = 8 if unit.team == "enemy" else 11
        turn_status = "Actuado" if unit.has_moved else "Listo"
        status_col = 13 if unit.has_moved else 11

        rows = (
            ("Movimiento", str(unit.movement_range), 7),
            ("PV max", str(unit.max_hp), 7),
            ("Bando", team_txt, team_col),
            ("Posicion", f"({unit.x}, {unit.y})", 7),
            ("Estado", turn_status, status_col),
        )
        for i, (key, value, val_col) in enumerate(rows):
            ry = 28 + i * 14
            is_active = key == active_key
            if is_active:
                pyxel.rectb(65, ry - 3, 107, 11, 10)
            pyxel.text(68, ry, f"{key}:", 10 if is_active else 6)
            pyxel.text(116, ry, value, val_col)

        # 7. Menu derecho: guia navegable de los propios datos
        nav_title = "NAVEGAR"
        nav_title_x = menu_x + (menu_w - (len(nav_title) * 4 - 1)) // 2
        pyxel.text(nav_title_x, 11, nav_title, 10)
        pyxel.line(menu_x + 4, 19, menu_x + menu_w - 5, 19, 5)

        for i, key in enumerate(self.FIELD_KEYS):
            oy = 26 + i * 11
            if i == self.index:
                pyxel.text(menu_x + 4, oy, f"> {key}", 10)
            else:
                pyxel.text(menu_x + 12, oy, key, 13)

        # 8. Panel inferior de explicacion del dato seleccionado
        value_text, desc_text = field_info[active_key]
        pyxel.text(desc_x + 6, desc_y + 5, f"{active_key.upper()}: {value_text}", 10)
        counter = f"{self.index + 1}/{len(self.FIELD_KEYS)}"
        counter_x = desc_x + desc_w - len(counter) * 4 - 5
        pyxel.text(counter_x, desc_y + 5, counter, 13)
        pyxel.line(desc_x + 6, desc_y + 12, desc_x + desc_w - 7, desc_y + 12, 5)

        for i, line in enumerate(textwrap.wrap(desc_text, width=54)[:3]):
            pyxel.text(desc_x + 6, desc_y + 15 + i * 7, line, 7)