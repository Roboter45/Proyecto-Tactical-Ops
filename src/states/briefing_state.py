import pyxel
from states.base_state import BaseState
from entities.pj_prueba import UNIT_CLASSES


class BriefingState(BaseState):
    def __init__(self, app) -> None:
        super().__init__(app)
        # Lista ordenada con los nombres de las clases disponibles
        self.class_names = list(UNIT_CLASSES.keys())
        self.selected_index = 1  # Empezamos con "Medium" seleccionada por defecto

    def update(self) -> None:
        # Navegación vertical entre las clases disponibles
        if pyxel.btnp(pyxel.KEY_UP) or pyxel.btnp(pyxel.KEY_W):
            self.selected_index = (self.selected_index - 1) % len(self.class_names)
        elif pyxel.btnp(pyxel.KEY_DOWN) or pyxel.btnp(pyxel.KEY_S):
            self.selected_index = (self.selected_index + 1) % len(self.class_names)

        # Confirmar clase y pasar a BattleState enviando la clase elegida
        if pyxel.btnp(pyxel.KEY_E) or pyxel.btnp(pyxel.KEY_SPACE) or pyxel.btnp(pyxel.KEY_RETURN):
            from states.battle_state import BattleState

            chosen_class = self.class_names[self.selected_index]
            self.app.set_state(BattleState(self.app, selected_class=chosen_class))

    def draw(self) -> None:
        pyxel.cls(1)

        # Cabecera de la pantalla de preparación
        pyxel.text(16, 14, "BRIEFING - SELECCION DE CLASE", 10)
        pyxel.line(16, 23, 224, 23, 5)

        # Listado de clases con vista previa de su rango de movimiento y color
        for i, class_name in enumerate(self.class_names):
            data = UNIT_CLASSES[class_name]
            y = 36 + i * 28
            is_selected = i == self.selected_index

            # Marco de selección si es la opción activa
            if is_selected:
                pyxel.rectb(14, y - 4, 212, 22, 7)
                prefix = "> "
                title_color = 7
            else:
                prefix = "  "
                title_color = 13

            # Muestra de color de la clase + nombre + rango de movimiento
            pyxel.circ(24, y + 3, 3, data["color"])
            pyxel.text(32, y, f"{prefix}{class_name.upper()} (PV:{data['max_hp']} | (Mov: {data['movement_range']})", title_color)
            pyxel.text(32, y + 9, data["desc"], 6)

        # Pie de ayuda
        pyxel.text(16, 146, "W/S: Elegir clase | [E] Iniciar mision", 7)