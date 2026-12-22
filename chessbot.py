import chess
import chess.engine 
import platform
import pygame
import shutil
import sys
from typing import Optional

# Master portrait layout size for the Raspberry Pi 5 5-inch display
DESIGN_W = 720
DESIGN_H = 1280

STOCKFISH = shutil.which("stockfish") or "/usr/games/stockfish"
ELO_OPTIONS = [1350, 1600, 1900, 2200, 2600, None]  # None = Full strength (MAX)

def apply_elo_setting(engine: Optional[chess.engine.SimpleEngine], elo: Optional[int]) -> str:
    """Apply UCI_LimitStrength / UCI_Elo safely; returns a short status label."""
    if engine is None:
        return "MAX (offline)"
    if elo is None:
        try:
            engine.configure({"UCI_LimitStrength": False})
        except Exception:
            pass
        return "MAX"

    target = elo
    elo_opt = engine.options.get("UCI_Elo")
    if elo_opt is not None:
        if elo_opt.min is not None:
            target = max(target, elo_opt.min)
        if elo_opt.max is not None:
            target = min(target, elo_opt.max)

    try:
        engine.configure({"UCI_LimitStrength": True, "UCI_Elo": target})
        return str(target)
    except Exception:
        return "MAX"

def close_engine(engine: Optional[chess.engine.SimpleEngine]) -> None:
    """Safely close the Stockfish engine if it is running."""
    if engine is not None:
        try:
            engine.quit()
        except Exception:
            pass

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

def normalize_san(raw_move: str) -> str:
    """Clean keypad notation so python-chess can parse classic SAN moves."""
    cleaned = raw_move.strip().replace("e.p.", "")
    # Normalize double-plus to single '+' if needed while keeping standard SAN intact
    if cleaned.endswith("++"):
        cleaned = cleaned[:-2] + "+"
    return cleaned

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

def build_action_buttons():
    """Create BACKSPACE and ENTER buttons right below the 3x8 grid."""
    margin_x = 16
    usable_w = DESIGN_W - 2 * margin_x  # 688 px
    y = 308
    h = 62
    gap = 12
    btn_w = (usable_w - gap) // 2

    btn_backspace = Button(pygame.Rect(margin_x, y, btn_w, h), "BACKSPACE", (175, 110, 45))
    btn_enter = Button(pygame.Rect(margin_x + btn_w + gap, y, btn_w, h), "ENTER", (50, 165, 105))
    return btn_backspace, btn_enter

def build_elo_selector():
    """Create - / Elo readout / + controls above New Game in the bottom box."""
    margin_x = 80
    usable_w = DESIGN_W - 2 * margin_x  # 560 px
    y = 748
    h = 74
    step_w = 100
    gap = 12
    readout_w = usable_w - 2 * (step_w + gap)

    btn_elo_down = Button(pygame.Rect(margin_x, y, step_w, h), "-", (60, 72, 94))
    readout_rect = pygame.Rect(margin_x + step_w + gap, y, readout_w, h)
    btn_elo_up = Button(pygame.Rect(margin_x + step_w + gap + readout_w + gap, y, step_w, h), "+", (60, 72, 94))
    return btn_elo_down, btn_elo_up, readout_rect

def build_bottom_buttons():
    """Create New Game, Quit, and Resign buttons inside the bottom 720x560 box."""
    btn_w = 400
    btn_h = 102
    center_x = (DESIGN_W - btn_w) // 2  # 160

    btn_new_game = Button(pygame.Rect(center_x, 845, btn_w, btn_h), "New Game", (52, 168, 95))
    btn_quit = Button(pygame.Rect(center_x, 972, btn_w, btn_h), "Quit", (195, 65, 65))
    btn_resign = Button(pygame.Rect(center_x, 1099, btn_w, btn_h), "Resign", (185, 120, 42))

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

    action_font = pygame.font.SysFont(None, 34)
    key_font = pygame.font.SysFont(None, 36)
    typed_font = pygame.font.SysFont(None, 38)

    piece_buttons = build_piece_buttons()
    grid_buttons = build_grid_buttons()
    btn_backspace, btn_enter = build_action_buttons()

    keypad_buttons = piece_buttons + grid_buttons
    action_buttons = [btn_backspace, btn_enter]

    elo_index = 1  # starts at 1600
    btn_elo_down, btn_elo_up, elo_readout_rect = build_elo_selector()
    elo_buttons = [btn_elo_down, btn_elo_up]

    all_buttons = keypad_buttons + bottom_buttons + action_buttons + elo_buttons

    typed_box = pygame.Rect(16, 382, 688, 60)
    response_band = pygame.Rect(16, 454, 688, 250)

    move_tokens: list[str] = []
    status_message = "Stockfish response area"

    board = chess.Board()
    engine: chess.engine.SimpleEngine | None = None
    try:
        engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH)
    except Exception as exc:
        status_message = f"Stockfish error: {exc}"
    
    pressed_button: Button | None = None

    while True:
        win_size = screen.get_size()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                close_engine(engine)
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                close_engine(engine)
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
                        if len(move_tokens) < 8:
                            move_tokens.append(pressed_button.label)
                    elif pressed_button is btn_backspace:
                        if move_tokens:
                            move_tokens.pop()
                    elif pressed_button is btn_enter:
                        if move_tokens:
                            raw_move = "".join(move_tokens)
                            san_move = normalize_san(raw_move)
                            try:
                                move = board.parse_san(san_move)
                                if move in board.legal_moves:
                                    player_san = board.san(move)
                                    board.push(move)
                                    move_tokens.clear()

                                    if board.is_game_over():
                                        status_message = f"You: {player_san} — Game over ({board.result()})"
                                    elif engine is not None:
                                        result = engine.play(board, chess.engine.Limit(time=0.4))
                                        if result.move is not None:
                                            bot_san = board.san(result.move)
                                            board.push(result.move)
                                            if board.is_game_over():
                                                status_message = (
                                                    f"You: {player_san} | Stockfish: {bot_san} ({board.result()})"
                                                )
                                            else:
                                                status_message = f"You: {player_san} | Stockfish: {bot_san}"
                                        else:
                                            status_message = f"You: {player_san} (no bot move)"
                                    else:
                                        status_message = f"You: {player_san} (Stockfish offline)"
                                else:
                                    status_message = f"Illegal move: {raw_move}"
                            except ValueError:
                                status_message = f"Invalid move: {raw_move}"
                    elif pressed_button is btn_elo_down:
                        elo_index = max(0, elo_index - 1)
                        label = "MAX" if ELO_OPTIONS[elo_index] is None else str(ELO_OPTIONS[elo_index])
                        status_message = f"Next game Elo: {label} (tap New Game)"
                    elif pressed_button is btn_elo_up:
                        elo_index = min(len(ELO_OPTIONS) - 1, elo_index + 1)
                        label = "MAX" if ELO_OPTIONS[elo_index] is None else str(ELO_OPTIONS[elo_index])
                        status_message = f"Next game Elo: {label} (tap New Game)"
                    elif pressed_button is btn_new_game:
                        board = chess.Board()
                        move_tokens.clear()
                        active_label = apply_elo_setting(engine, ELO_OPTIONS[elo_index])
                        status_message = f"New Game (Stockfish Elo: {active_label})"    
                    elif pressed_button is btn_quit:
                        close_engine(engine)
                        pygame.quit()
                        sys.exit()
                    elif pressed_button is btn_resign:
                        move_tokens.clear()
                        status_message = "Resigned"
                pressed_button = None

        # Draw top and bottom sections
        pygame.draw.rect(canvas, (30, 34, 42), top_box)
        pygame.draw.rect(canvas, (18, 20, 24), bottom_box)
        pygame.draw.line(canvas, (90, 150, 240), (0, 720), (720, 720), 4)

        for btn in keypad_buttons:
            btn.draw(canvas, key_font, active=(btn is pressed_button))
        
        btn_backspace.draw(canvas, action_font, active=(btn_backspace is pressed_button))
        btn_enter.draw(canvas, action_font, active=(btn_enter is pressed_button))
        
        pygame.draw.rect(canvas, (44, 50, 62), typed_box, border_radius=8)
        pygame.draw.rect(canvas, (140, 155, 180), typed_box, width=2, border_radius=8)
        typed_str = "".join(move_tokens) if move_tokens else "(tap keys above)"
        typed_color = (255, 255, 255) if move_tokens else (140, 150, 170)
        canvas.blit(typed_font.render(typed_str, True, typed_color), (typed_box.x + 16, typed_box.y + 14))

        pygame.draw.rect(canvas, (38, 44, 56), response_band, border_radius=10)
        pygame.draw.rect(canvas, (90, 150, 240), response_band, width=3, border_radius=10)
        canvas.blit(status_font.render(status_message, True, (220, 230, 245)), (response_band.x + 16, response_band.y + 16))

        for btn in elo_buttons:
            btn.draw(canvas, btn_font, active=(btn is pressed_button))

        pygame.draw.rect(canvas, (36, 42, 54), elo_readout_rect, border_radius=10)
        pygame.draw.rect(canvas, (110, 122, 145), elo_readout_rect, width=2, border_radius=10)
        elo_val = ELO_OPTIONS[elo_index]
        elo_text = "Elo: MAX" if elo_val is None else f"Elo: {elo_val}"
        elo_surf = btn_font.render(elo_text, True, (235, 242, 255))
        canvas.blit(elo_surf, elo_surf.get_rect(center=elo_readout_rect.center))
        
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