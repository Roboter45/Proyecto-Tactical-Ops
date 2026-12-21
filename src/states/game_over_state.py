import pyxel
from states.base_state import BaseState
from ui.pixel_font import draw_pixel_text, text_width


class GameOverState(BaseState):
    def __init__(self, app) -> None:
        super().__init__(app)
        self.options = [
            "Volver a seleccion de clase",
            "Cerrar el juego",
        ]
        self.selected_index = 0
        self.title_text = "HAS MUERTO"

    def update(self) -> None:
        if pyxel.btnp(pyxel.KEY_UP) or pyxel.btnp(pyxel.KEY_W):
            self.selected_index = (self.selected_index - 1) % len(self.options)
        elif pyxel.btnp(pyxel.KEY_DOWN) or pyxel.btnp(pyxel.KEY_S):
            self.selected_index = (self.selected_index + 1) % len(self.options)

        if pyxel.btnp(pyxel.KEY_E) or pyxel.btnp(pyxel.KEY_SPACE):
            if self.selected_index == 0:
                from states.briefing_state import BriefingState

                self.app.set_state(BriefingState(self.app))
            else:
                pyxel.quit()

    def draw(self) -> None:
        pyxel.cls(0)

        scale = 3
        title_w = text_width(self.title_text, scale=scale)
        title_x = (pyxel.width - title_w) // 2
        title_y = pyxel.height // 3 - 10
        draw_pixel_text(
            self.title_text,
            title_x,
            title_y,
            color=8,
            scale=scale,
            shadow_color=2,
            scale_shadow=False,
        )

        menu_y = pyxel.height // 2 + 14
        for i, option in enumerate(self.options):
            prefix = "> " if i == self.selected_index else "  "
            text = prefix + option
            color = 10 if i == self.selected_index else 7
            text_x = (pyxel.width - len(text) * 4) // 2
            pyxel.text(text_x, menu_y + i * 12, text, color)

        hint = "W/S: Elegir | [E] Aceptar"
        hint_x = (pyxel.width - len(hint) * 4) // 2
        pyxel.text(hint_x, pyxel.height - 14, hint, 13)