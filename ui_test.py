import platform
import sys
import pygame

DESIGN_W = 720
DESIGN_H = 1280

def make_screen():
    # On Raspberry Pi (Linux), use fullscreen at native size.
    if platform.system() == "Linux":
        info = pygame.display.Info()
        return pygame.display.set_mode((info.current_w, info.current_h), pygame.FULLSCREEN), False

    # On Mac, pick a portrait size that fits comfortably inside the desktop.
    pygame.display.init()
    info = pygame.display.Info()
    max_h = int(info.current_h * 0.82)  # Leave room for menu bar and dock
    win_h = max(480, min(DESIGN_H, max_h))
    win_w = int(round(win_h * (DESIGN_W / DESIGN_H)))
    return pygame.display.set_mode((win_w, win_h)), True

def to_design_pos(pos, win_size):
    """Turn a Mac window click (x, y) into the matching (720, 1280) coordinate."""
    win_w, win_h = win_size
    dx = int(pos[0] * (DESIGN_W / win_w))
    dy = int(pos[1] * (DESIGN_H / win_h))
    return dx, dy

def main():
    pygame.init()
    screen, is_scaled_mac = make_screen()
    canvas = pygame.Surface((DESIGN_W, DESIGN_H))
    clock = pygame.time.Clock()

    font = pygame.font.SysFont(None, 44)

    # All layout math stays in 720x1280 coordinates.
    top_box = pygame.Rect(0, 0, 720, 720,)
    bottom_box = pygame.Rect(0, 0, 720, 560)
    new_game_button = pygame.Rect(160, 920, 400, 110)
    quit_button = pygame.Rect(160, 1050, 400, 100)

    message = ""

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
                # Convert Mac window click to 720x1280 coordinates
                click_pos = to_design_pos(event.pos, win_size) if is_scaled_mac else event.pos
                if new_game_button.collidepoint(click_pos):
                    message = "New Game Started"
                elif quit_button.collidepoint(click_pos):
                    pygame.quit()
                    sys.exit()

        # 1. Draw everything onto the 720x1280 canvas
        pygame.draw.rect(canvas, (35, 40, 50), top_box)
        pygame.draw.rect(canvas, (22, 25, 30), bottom_box)
        pygame.draw.line(canvas, (90, 150, 240), (0, 720), (720, 720), 4)

        pygame.draw.rect(canvas, (55, 175, 110), new_game_button, border_radius=14)
        btn_text = font.render("New Game", True, (255, 255, 255))
        btn_text_pos = btn_text.get_rect(center=new_game_button.center)
        canvas.blit(btn_text, btn_text_pos)

        pygame.draw.rect(canvas, (195, 65, 65), quit_button, border_radius=14)
        quit_text = font.render("Quit", True, (255, 255, 255))
        canvas.blit(quit_text, quit_text.get_rect(center=quit_button.center))

        if message:
            msg_surface = font.render(message, True, (255, 255, 255))
            msg_pos = msg_surface.get_rect(center=top_box.center)
            canvas.blit(msg_surface, msg_pos)

        # 2. Push to screen (scaled smoothly on Mac, direct on Pi)
        if is_scaled_mac:
            scaled = pygame.transform.smoothscale(canvas, win_size)
            screen.blit(scaled, (0, 0))
        else:
            screen.blit(canvas, (0, 0))

        pygame.display.flip()
        clock.tick(30)



if __name__ == "__main__":
    main()