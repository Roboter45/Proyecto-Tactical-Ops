import pyxel


class TileMenu:
    def __init__(self) -> None:
        self.is_open = False
        self.options = ["Unidades", "Opciones", "Saltar turno", "Briefing", "Cerrar"]
        self.index = 0
        self.col = 0
        self.row = 0
        self.is_wall = False

    def open(self, col: int, row: int, is_wall: bool) -> None:
        self.is_open = True
        self.index = 0
        self.col = col
        self.row = row
        self.is_wall = is_wall

    def close(self) -> None:
        self.is_open = False

    def update(self) -> str | None:
        """Devuelve la opción elegida ('Unidades', 'Opciones', 'Saltar turno', 'Briefing'), 'CLOSED' o None."""
        if pyxel.btnp(pyxel.KEY_UP) or pyxel.btnp(pyxel.KEY_W):
            self.index = (self.index - 1) % len(self.options)
        elif pyxel.btnp(pyxel.KEY_DOWN) or pyxel.btnp(pyxel.KEY_S):
            self.index = (self.index + 1) % len(self.options)
        elif pyxel.btnp(pyxel.KEY_Q) or pyxel.btnp(pyxel.KEY_ESCAPE):
            self.close()
            return "CLOSED"
        elif pyxel.btnp(pyxel.KEY_E) or pyxel.btnp(pyxel.KEY_SPACE):
            choice = self.options[self.index]
            self.close()
            return choice
        return None

    def draw(self, turn_count: int, screen_width: int) -> None:
        if not self.is_open:
            return

        box_w = 108
        box_h = 96
        # Si el cursor está en la mitad derecha, abre el panel a la izquierda
        box_x = 8 if self.col >= 8 else screen_width - box_w - 8
        box_y = 12

        pyxel.rect(box_x, box_y, box_w, box_h, 1)
        pyxel.rectb(box_x, box_y, box_w, box_h, 7)

        terrain_name = "Muro (Bloqueado)" if self.is_wall else "Suelo (Transitable)"
        pyxel.text(box_x + 6, box_y + 6, f"TURNO {turn_count} | ({self.col},{self.row})", 10)
        pyxel.text(box_x + 6, box_y + 15, terrain_name, 6 if self.is_wall else 11)
        pyxel.line(box_x + 4, box_y + 24, box_x + box_w - 5, box_y + 24, 5)

        for i, option in enumerate(self.options):
            oy = box_y + 30 + (i * 12)
            if i == self.index:
                pyxel.text(box_x + 6, oy, f"> {option}", 7)
            else:
                pyxel.text(box_x + 14, oy, option, 13)