"""
Simple Snake game using Pygame
- Arrow keys / WASD to move
- Eat apples (red) to grow and increase score
- Press P to pause, R to restart after game over, Esc or close window to quit
"""

import random
import sys
import pygame

# Game configuration
CELL_SIZE = 20  # size of each grid cell in pixels
GRID_WIDTH = 30  # number of cells horizontally
GRID_HEIGHT = 20  # number of cells vertically
SCREEN_WIDTH = CELL_SIZE * GRID_WIDTH
SCREEN_HEIGHT = CELL_SIZE * GRID_HEIGHT
FPS = 60
MOVE_EVENT = pygame.USEREVENT + 1
MOVE_INTERVAL_MS = 110  # snake moves every 110ms (adjust for speed)

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (16, 160, 16)
DARK_GREEN = (8, 100, 8)
RED = (200, 30, 30)
GRAY = (40, 40, 40)


def clamp_pos(pos):
    x, y = pos
    return (x % GRID_WIDTH, y % GRID_HEIGHT)


class SnakeGame:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Snake - Pixel Snakes")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont(None, 24)

        self.reset()

    def reset(self):
        # Start snake in the middle, length 3
        mid_x = GRID_WIDTH // 2
        mid_y = GRID_HEIGHT // 2
        self.snake = [(mid_x, mid_y), (mid_x - 1, mid_y), (mid_x - 2, mid_y)]
        self.direction = (1, 0)  # moving right
        self.next_direction = self.direction
        self.spawn_food()
        self.score = 0
        self.game_over = False
        self.paused = False
        pygame.time.set_timer(MOVE_EVENT, MOVE_INTERVAL_MS)

    def spawn_food(self):
        # Pick a random free cell
        free_cells = [(x, y) for x in range(GRID_WIDTH) for y in range(GRID_HEIGHT) if (x, y) not in self.snake]
        self.food = random.choice(free_cells) if free_cells else None

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()

            if event.key in (pygame.K_p, pygame.K_SPACE):
                # Toggle pause
                if not self.game_over:
                    self.paused = not self.paused

            if event.key == pygame.K_r:
                # Restart
                self.reset()

            # Direction keys
            if not self.paused and not self.game_over:
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    self.set_direction((-1, 0))
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self.set_direction((1, 0))
                elif event.key in (pygame.K_UP, pygame.K_w):
                    self.set_direction((0, -1))
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    self.set_direction((0, 1))

        if event.type == MOVE_EVENT and not self.paused and not self.game_over:
            self.move_snake()

    def set_direction(self, new_dir):
        # Prevent reversing directly
        dx, dy = new_dir
        cdx, cdy = self.direction
        if (dx, dy) == (-cdx, -cdy) and len(self.snake) > 1:
            return
        # Accept as the next direction (applies on next move)
        self.next_direction = (dx, dy)

    def move_snake(self):
        # Apply next direction
        self.direction = self.next_direction
        dx, dy = self.direction
        head_x, head_y = self.snake[0]
        new_head = clamp_pos((head_x + dx, head_y + dy))

        # Check collisions with self
        if new_head in self.snake:
            self.game_over = True
            return

        # Move snake
        self.snake.insert(0, new_head)

        # Check food
        if self.food and new_head == self.food:
            self.score += 1
            self.spawn_food()
        else:
            # Remove tail
            self.snake.pop()

    def draw_cell(self, pos, color):
        x, y = pos
        rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        pygame.draw.rect(self.screen, color, rect)

    def draw_grid(self):
        for x in range(0, SCREEN_WIDTH, CELL_SIZE):
            pygame.draw.line(self.screen, GRAY, (x, 0), (x, SCREEN_HEIGHT))
        for y in range(0, SCREEN_HEIGHT, CELL_SIZE):
            pygame.draw.line(self.screen, GRAY, (0, y), (SCREEN_WIDTH, y))

    def draw(self):
        self.screen.fill(BLACK)

        # Draw food
        if self.food:
            self.draw_cell(self.food, RED)

        # Draw snake body
        for i, segment in enumerate(self.snake):
            color = DARK_GREEN if i == 0 else GREEN
            self.draw_cell(segment, color)

        # HUD
        score_surf = self.font.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_surf, (10, 10))

        if self.paused and not self.game_over:
            pause_surf = self.font.render("PAUSED - Press P or Space to resume", True, WHITE)
            self.screen.blit(pause_surf, (SCREEN_WIDTH // 2 - pause_surf.get_width() // 2, SCREEN_HEIGHT // 2))

        if self.game_over:
            over_surf = self.font.render("GAME OVER - Press R to restart", True, RED)
            self.screen.blit(over_surf, (SCREEN_WIDTH // 2 - over_surf.get_width() // 2, SCREEN_HEIGHT // 2))

        pygame.display.flip()

    def run(self):
        while True:
            for event in pygame.event.get():
                self.handle_event(event)

            # Render at screen refresh rate. Movement is handled by timer events.
            self.draw()
            self.clock.tick(FPS)


def main():
    game = SnakeGame()
    game.run()


if __name__ == "__main__":
    main()
