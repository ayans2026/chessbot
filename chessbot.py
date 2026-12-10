import platform
import sys
import pygame

# Master portrait layout size for the Raspberry Pi 5 5-inch display
DESIGN_W = 720
DESIGN_H = 1280


class Button:
    def __init__(self, rect: pygame.Rect, label: str, color: tuple[int, int, int]):
        self.rect = rect
        self.label = label
        self.color = color

    def draw(self, surface: pygame.Surface, font: pygame.font.Font, active: bool = False) -> None:
        fill = tuple(min(255, c + 25) for c in self.color) if active else self.color
        pygame.draw.rect(surface, fill, self.rect, border_radius=10)
        pygame.draw.rect(surface, (110, 122, 145), self.rect, width=2, border_radius=10)
        txt = font.render(self.label, True, (255, 255, 255))
        surface.blit(txt, txt.get_rect(center=self.rect.center))

    def hit(self, pos: tuple[int, int]) -> bool:
        return self.rect.collidepoint(pos)


def make_screen():
    """Open fullscreen on Raspberry Pi (Linux), or a scaled portrait window on macOS."""
    pygame.display.init()
    info = pygame.display.Info()

    if platform.system() == "Linux":
        screen = pygame.display.set_mode((info.current_w, info.current_h), pygame.FULLSCREEN)
        return screen, False

    max_h = int(info.current_h * 0.82)
    win_h = max(480, min(DESIGN_H, max_h))
    win_w = int(round(win_h * (DESIGN_W / DESIGN_H)))
    screen = pygame.display.set_mode((win_w, win_h))
    return screen, True


def to_design_pos(pos: tuple[int, int], win_size: tuple[int, int]) -> tuple[int, int]:
    """Translate scaled Mac click coordinates back to 720x1280 canvas coordinates."""
    win_w, win_h = win_size
    if win_w <= 0 or win_h <= 0:
        return 0, 0
    return int(pos[0] * (DESIGN_W / win_w)), int(pos[1] * (DESIGN_H / win_h))

def build_piece_buttons():
    """Create the R, N, B, Q, K piece row at the top of the 720x720 section."""
    margin_x = 16
    usable_w = DESIGN_W - 2 * margin_x  # 688 px
    pieces = ["R", "N", "B", "Q", "K"]
    gap = 10
    btn_h = 68
    btn_w = (usable_w - gap * (len(pieces) - 1)) // len(pieces)

    buttons = []
    for i, label in enumerate(pieces):
        x = margin_x + i * (btn_w + gap)
        buttons.append(Button(pygame.Rect(x, 16, btn_w, btn_h), label, (52, 74, 112)))
    return buttons

def build_grid_buttons():
    """Create the 3x8 grid: files (a-h), ranks (1-8), and special symbols."""
    margin_x = 16
    usable_w = DESIGN_W - 2 * margin_x  # 688 px

    grid_rows = [
        ["a", "b", "c", "d", "e", "f", "g", "h"],
        ["1", "2", "3", "4", "5", "6", "7", "8"],
        ["x", "+", "++", "#", "O-O", "O-O-O", "=", "e.p."],
    ]
    start_y = 94
    cell_h = 62
    gap_x = 6
    gap_y = 8
    cell_w = (usable_w - gap_x * 7) // 8

    buttons = []
    for r_idx, row in enumerate(grid_rows):
        y = start_y + r_idx * (cell_h + gap_y)
        for c_idx, label in enumerate(row):
            x = margin_x + c_idx * (cell_w + gap_x)
            color = (48, 55, 68) if r_idx < 2 else (68, 56, 86)
            buttons.append(Button(pygame.Rect(x, y, cell_w, cell_h), label, color))
    return buttons

def build_bottom_buttons():
    """Create New Game, Quit, and Resign buttons inside the bottom 720x560 box."""
    btn_w = 400
    btn_h = 110
    center_x = (DESIGN_W - btn_w) // 2  # 160

    btn_new_game = Button(pygame.Rect(center_x, 765, btn_w, btn_h), "New Game", (52, 168, 95))
    btn_quit = Button(pygame.Rect(center_x, 915, btn_w, btn_h), "Quit", (195, 65, 65))
    btn_resign = Button(pygame.Rect(center_x, 1065, btn_w, btn_h), "Resign", (185, 120, 42))

    return btn_new_game, btn_quit, btn_resign


def main():
    pygame.init()
    screen, is_scaled_mac = make_screen()
    canvas = pygame.Surface((DESIGN_W, DESIGN_H))
    clock = pygame.time.Clock()

    btn_font = pygame.font.SysFont(None, 40)
    status_font = pygame.font.SysFont(None, 28)

    top_box = pygame.Rect(0, 0, 720, 720)
    bottom_box = pygame.Rect(0, 720, 720, 560)

    btn_new_game, btn_quit, btn_resign = build_bottom_buttons()
    bottom_buttons = [btn_new_game, btn_quit, btn_resign]

    key_font = pygame.font.SysFont(None, 36)
    typed_font = pygame.font.SysFont(None, 38)

    typed_box = pygame.Rect(16, 310, 688, 58)
    piece_buttons = build_piece_buttons()
    grid_buttons = build_grid_buttons()
    keypad_buttons = piece_buttons + grid_buttons
    all_buttons = keypad_buttons + bottom_buttons

    typed_move = ""

    status_message = "Ready"
    pressed_button: Button | None = None

    while True:
        win_size = screen.get_size()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = to_design_pos(event.pos, win_size) if is_scaled_mac else event.pos
                for btn in all_buttons:
                    if btn.hit(pos):
                        pressed_button = btn
                        break

            if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                pos = to_design_pos(event.pos, win_size) if is_scaled_mac else event.pos
                if pressed_button and pressed_button.hit(pos):
                    if pressed_button in keypad_buttons:
                        typed_move += pressed_button.label
                    elif pressed_button is btn_new_game:
                        typed_move = ""
                        status_message = "New Game"
                    elif pressed_button is btn_quit:
                        pygame.quit()
                        sys.exit()
                    elif pressed_button is btn_resign:
                        typed_move = ""
                        status_message = "Resigned"
                pressed_button = None

        # Draw top and bottom sections
        pygame.draw.rect(canvas, (30, 34, 42), top_box)
        pygame.draw.rect(canvas, (18, 20, 24), bottom_box)
        pygame.draw.line(canvas, (90, 150, 240), (0, 720), (720, 720), 4)

        for btn in keypad_buttons:
            btn.draw(canvas, key_font, active=(btn is pressed_button))

        pygame.draw.rect(canvas, (44, 50, 62), typed_box, border_radius=8)
        pygame.draw.rect(canvas, (140, 155, 180), typed_box, width=2, border_radius=8)
        display_txt = typed_move if typed_move else "(tap R, N, B, Q, K)"
        txt_color = (255, 255, 255) if typed_move else (140, 150, 170)
        canvas.blit(typed_font.render(display_txt, True, txt_color), (typed_box.x + 16, typed_box.y + 14))

        note = status_font.render(status_message, True, (210, 220, 235))
        canvas.blit(note, (24, 384))

        # Draw New Game, Quit, and Resign buttons
        for btn in bottom_buttons:
            btn.draw(canvas, btn_font, active=(btn is pressed_button))

        if is_scaled_mac:
            scaled = pygame.transform.smoothscale(canvas, win_size)
            screen.blit(scaled, (0, 0))
        else:
            screen.blit(canvas, (0, 0))

        pygame.display.flip()
        clock.tick(30)


if __name__ == "__main__":
    main()