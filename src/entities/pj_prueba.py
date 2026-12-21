import pyxel

# Catálogo base de clases: preparado para ampliar estadísticas (HP, ataque, etc.) en el futuro
UNIT_CLASSES = {
    "Heavy": {
        "movement_range": 2,
        "max_hp": 35,
        "color": 8,  # Rojo
        "desc": "Alta resistencia, movilidad reducida",
    },
    "Medium": {
        "movement_range": 4,
        "max_hp": 25,
        "color": 9,  # Naranja
        "desc": "Unidad equilibrada estandar",
    },
    "Light": {
        "movement_range": 6,
        "max_hp": 15,
        "color": 12,  # Azul claro
        "desc": "Explorador rapido de largo alcance",
    },
}


class PjPrueba:
    def __init__(
        self,
        x: int,
        y: int,
        name: str = "prueba 1",
        unit_class: str = "Medium",
        team: str = "player",
    ) -> None:
        self.x = x
        self.y = y
        self.name = name
        self.unit_class = unit_class
        self.team = team

        # Coordenadas visuales decimales para interpolar el movimiento suave
        self.visual_x = float(x)
        self.visual_y = float(y)

        # Variables de animación de movimiento
        self.path: list[tuple[int, int]] = []
        self.is_moving = False
        self.move_speed = 0.17  # Casillas por fotograma (menor = más lento)

        # Cargamos estadísticas y color base desde el catálogo de clases
        class_data = UNIT_CLASSES.get(unit_class, UNIT_CLASSES["Medium"])
        self.movement_range = class_data["movement_range"]
        self.max_hp = class_data["max_hp"]
        self.hp = self.max_hp
        self.color = class_data["color"]
        self.default_color = self.color

        # Estados de turno y selección
        self.selected = False
        self.has_moved = False  # Controla si la unidad ya gastó su movimiento en el turno actual

    def interact(self) -> None:
        # Alterna el estado de selección y actualiza su color visual
        self.selected = not self.selected
        self.color = 11 if self.selected else self.default_color

    def start_move(self, path: list[tuple[int, int]]) -> None:
        """Inicia el recorrido paso a paso siguiendo la ruta calculada."""
        if not path:
            return
        self.path = list(path)
        self.is_moving = True

    def update_movement(self) -> bool:
        """Avanza visualmente hacia la siguiente casilla. Devuelve True al terminar toda la ruta."""
        if not self.is_moving or not self.path:
            return False

        target_x, target_y = self.path[0]
        dx = target_x - self.visual_x
        dy = target_y - self.visual_y

        # Si estamos a menos de un paso de distancia del centro de la siguiente casilla, encajamos
        if abs(dx) <= self.move_speed and abs(dy) <= self.move_speed:
            self.visual_x = float(target_x)
            self.visual_y = float(target_y)
            self.x = target_x
            self.y = target_y
            self.path.pop(0)

            if not self.path:
                self.is_moving = False
                return True
        else:
            if dx > 0:
                self.visual_x += self.move_speed
            elif dx < 0:
                self.visual_x -= self.move_speed

            if dy > 0:
                self.visual_y += self.move_speed
            elif dy < 0:
                self.visual_y -= self.move_speed

        return False

    def draw(self, tile_size: int) -> None:
        base_x = int(self.visual_x * tile_size)
        base_y = int(self.visual_y * tile_size)

        # Opción 1: bloque interior más grande y simétrico (recomendada para marcador temporal)
        pad = 4
        size = tile_size - pad * 2
        pyxel.rect(base_x + pad, base_y + pad, size, size, self.color)

        # Marca de rival cuando no está seleccionada
        if self.team == "enemy" and not self.selected:
            pyxel.rectb(base_x + 3, base_y + 3, tile_size - 6, tile_size - 6, 8)

        # Marco exterior de selección
        if self.selected:
            sel_pad = 2
            pyxel.rectb(
                base_x + sel_pad,
                base_y + sel_pad,
                tile_size - sel_pad * 2,
                tile_size - sel_pad * 2,
                7,
            )
    
    def can_move_to(self, target_x: int, target_y: int) -> bool:
        # Distancia Manhattan básica (mantenida como referencia o chequeo rápido sin obstáculos)
        distance = abs(self.x - target_x) + abs(self.y - target_y)
        return 0 < distance <= self.movement_range
    def take_damage(self, amount: int) -> None:
        """Resta puntos de vida sin bajar de 0."""
        self.hp = max(0, self.hp - amount)