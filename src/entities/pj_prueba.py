import pyxel


class PjPrueba:
    def __init__(self, x: int, y: int, name: str = "prueba 1", color: int = 8) -> None:
        self.x = x
        self.y = y
        self.name = name

        # Coordenadas visuales decimales para interpolar el movimiento suave
        self.visual_x = float(x)
        self.visual_y = float(y)

        # Variables de animación de movimiento
        self.path: list[tuple[int, int]] = []
        self.is_moving = False
        self.move_speed = 0.17  # Casillas por fotograma (menor = más lento)

        # Gestión de color: guardamos el color original para restaurarlo al cancelar o iniciar turno
        self.color = color
        self.default_color = color

        # Estados de turno y selección
        self.selected = False
        self.has_moved = False  # Controla si la unidad ya gastó su movimiento en el turno actual

        # Estadística de alcance (usada por el algoritmo BFS de BattleState)
        self.movement_range = 4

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
        # Usamos visual_x y visual_y para dibujar la transición suave entre casillas
        draw_x = int(self.visual_x * tile_size + tile_size // 2)
        draw_y = int(self.visual_y * tile_size + tile_size // 2)
        radius = tile_size // 3

        # Dibujamos el cuerpo circular de la unidad con su color de estado actual
        pyxel.circ(draw_x, draw_y, radius, self.color)

        # Si está seleccionada, añadimos un aro exterior blanco (7) para destacarla
        if self.selected:
            pyxel.circb(draw_x, draw_y, radius + 2, 7)

    def can_move_to(self, target_x: int, target_y: int) -> bool:
        # Distancia Manhattan básica (mantenida como referencia o chequeo rápido sin obstáculos)
        distance = abs(self.x - target_x) + abs(self.y - target_y)
        return 0 < distance <= self.movement_range