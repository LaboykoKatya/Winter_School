import pygame
import ollama
import threading
import random
import time

MODEL = "tinyllama"
GRID_SIZE = 4
CELL_SIZE = 120
WINDOW_SIZE = GRID_SIZE * CELL_SIZE
UI_HEIGHT = 120
BG_COLOR = (20, 20, 20)
WHITE = (255, 255, 255)
BLUE = (0, 120, 255)
GOLD = (255, 215, 0)
RED = (200, 50, 50)


class Game:
    def __init__(self):
        self.player = [0, 0]
        self.coin = [GRID_SIZE - 1, GRID_SIZE - 1]
        self.status = "Ready"
        self.raw_llm_response = ""  # Щоб бачити, що саме каже модель
        self.ai_thinking = False

    def get_valid_moves(self):
        moves = []
        r, c = self.player
        if r > 0: moves.append("UP")
        if r < GRID_SIZE - 1: moves.append("DOWN")
        if c > 0: moves.append("LEFT")
        if c < GRID_SIZE - 1: moves.append("RIGHT")
        return moves

    def apply_move(self, move):
        r, c = self.player
        if move == "UP":
            r = max(0, r - 1)
        elif move == "DOWN":
            r = min(GRID_SIZE - 1, r + 1)
        elif move == "LEFT":
            c = max(0, c - 1)
        elif move == "RIGHT":
            c = min(GRID_SIZE - 1, c + 1)
        self.player = [r, c]

def ask_ollama(game):
    game.ai_thinking = True
    game.status = "Generating..."

    prompt = f"""
Grid 4x4. [0,0] is Top-Left.
You are at {game.player}. Coin is at {game.coin}.
Valid moves: {game.get_valid_moves()}.

Examples:
Pos [0,0], Coin [0,2] -> RIGHT
Pos [2,2], Coin [0,2] -> UP

Task:
Pos {game.player}, Coin {game.coin} ->
Answer (one word):
"""
    try:
        response = ollama.chat(model=MODEL,
                               messages=[{'role': 'user', 'content': prompt}],
                               options={'num_predict': 10, 'temperature': 0.1})

        content = response['message']['content'].upper()
        game.raw_llm_response = content.replace('\n', ' ')  # Для дебагу

        move = None
        if "UP" in content:
            move = "UP"
        elif "DOWN" in content:
            move = "DOWN"
        elif "LEFT" in content:
            move = "LEFT"
        elif "RIGHT" in content:
            move = "RIGHT"

        valid_moves = game.get_valid_moves()

        if move in valid_moves:
            game.status = f"LLM Choice: {move}"
            game.apply_move(move)
        else:
            backup_move = random.choice(valid_moves)
            game.status = f"Corrected to: {backup_move}"
            game.apply_move(backup_move)

    except Exception as e:
        game.status = f"Error: {str(e)[:20]}"

    game.ai_thinking = False

def draw(screen, game, font_big, font_small):
    screen.fill(BG_COLOR)


    pygame.draw.rect(screen, (40, 44, 52), (0, 0, WINDOW_SIZE, UI_HEIGHT))

    color = RED if game.ai_thinking else GOLD
    text_st = font_big.render(f"{game.status}", True, color)
    screen.blit(text_st, (10, 10))

    raw_text = f"Raw: {game.raw_llm_response}"[:40]  # Обрізаємо якщо довге
    text_raw = font_small.render(raw_text, True, (150, 150, 150))
    screen.blit(text_raw, (10, 50))

    text_info = font_small.render(f"Pos: {game.player} | Coin: {game.coin}", True, WHITE)
    screen.blit(text_info, (10, 80))

    offset = UI_HEIGHT
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE + offset, CELL_SIZE, CELL_SIZE)
            pygame.draw.rect(screen, (60, 60, 60), rect, 1)

    cx, cy = game.coin[1] * CELL_SIZE + CELL_SIZE // 2, game.coin[0] * CELL_SIZE + CELL_SIZE // 2 + offset
    pygame.draw.circle(screen, GOLD, (cx, cy), 30)

    px, py = game.player[1] * CELL_SIZE + 10, game.player[0] * CELL_SIZE + 10 + offset
    pygame.draw.rect(screen, BLUE, (px, py, CELL_SIZE - 20, CELL_SIZE - 20), border_radius=15)

    if game.player == game.coin:
        win_text = font_big.render("WIN!", True, (0, 255, 0))
        screen.blit(win_text, (WINDOW_SIZE // 2 - 40, WINDOW_SIZE // 2 + 40))

    pygame.display.flip()

def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_SIZE, WINDOW_SIZE + UI_HEIGHT))
    pygame.display.set_caption("LLM Agent (Fixed)")
    font_big = pygame.font.SysFont("Arial", 32, bold=True)
    font_small = pygame.font.SysFont("Consolas", 18)

    game = Game()
    clock = pygame.time.Clock()
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        draw(screen, game, font_big, font_small)

        if not game.ai_thinking and game.player != game.coin:
            t = threading.Thread(target=ask_ollama, args=(game,))
            t.start()

        elif game.player == game.coin:
            pygame.time.delay(2000)
            game.player = [0, 0]  # Restart
            game.raw_llm_response = ""

        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    main()