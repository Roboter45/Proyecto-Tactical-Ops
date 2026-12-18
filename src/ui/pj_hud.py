import pyxel


class pjHUD:
    def __init__(self, status_y: int = 150, right_margin: int = 4) -> None:
        self.status_y = status_y
        self.right_margin = right_margin

    def draw(self, unit) -> None:
        """Dibuja la vida actual de la unidad en la esquina inferior derecha."""
        if unit is None:
            return

        hp_text = f"PV:{unit.hp:02d}/{unit.max_hp:02d}"
        hp_x = pyxel.width - len(hp_text) * 4 - self.right_margin
        pyxel.text(hp_x, self.status_y, hp_text, 10)