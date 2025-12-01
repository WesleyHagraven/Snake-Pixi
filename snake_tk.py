"""
Snake game implemented with Tkinter (canvas-based).
- Arrow keys / WASD to move
- P or Space to pause, R to restart, Esc to quit
- Wrap-around edges
"""

import random
import sys
import os
import json
import tkinter as tk
from tkinter import messagebox, simpledialog

# Game configuration
CELL_SIZE = 20
GRID_WIDTH = 30
GRID_HEIGHT = 20
CANVAS_WIDTH = CELL_SIZE * GRID_WIDTH
CANVAS_HEIGHT = CELL_SIZE * GRID_HEIGHT
MOVE_INTERVAL_MS = 110

# Colors
BG = "#000000"
GRID_COLOR = "#262626"
SNAKE_HEAD = "#083c08"
SNAKE_BODY = "#10a010"
SNAKE_STRIPE = "#074a07"
FOOD_COLOR = "#c81e1e"
TEXT_COLOR = "#ffffff"
EYE_COLOR = "#000000"
TONGUE_COLOR = "#ff0040"

# Behavior: wrap at edges (True) or treat edges as walls (False)
WRAP_EDGES = True
HIGHSCORE_FILE = os.path.join(os.path.dirname(__file__), 'scores.json')
MAX_HIGH_SCORES = 10


# clamp_pos is implemented as an instance method below so it can use the
# dynamic grid size when the window is resized.


class SnakeTk:
    def __init__(self, root):
        self.root = root
        root.title("Pixi Snake")

        # UI
        self.score_var = tk.IntVar(value=0)
        top_frame = tk.Frame(root)
        top_frame.pack(side=tk.TOP, fill=tk.X)
        score_label = tk.Label(top_frame, textvariable=self.score_var, fg=TEXT_COLOR, bg=BG, font=(None, 12))
        score_label.pack(side=tk.LEFT, padx=8, pady=4)

        instr = tk.Label(top_frame, text="Arrows/WASD: move  P/Space: pause  B: wrap/walls  R: restart  Esc: quit", fg=TEXT_COLOR, bg=BG)
        instr.pack(side=tk.RIGHT, padx=8)

        self.canvas = tk.Canvas(root, width=CANVAS_WIDTH, height=CANVAS_HEIGHT, bg=BG, highlightthickness=0)
        # Make the canvas expand to use available window size so play area scales
        self.canvas.pack(fill=tk.BOTH, expand=True)
        # Handle canvas resize so game logic adapts to new pixel size -> grid size
        self.canvas.bind('<Configure>', self.on_resize)
        # Ensure geometry is realized so winfo_width/height return useful values
        self.root.update_idletasks()
        # Initialize grid size from actual canvas size, with a sensible fallback
        c_w = max(self.canvas.winfo_width(), CANVAS_WIDTH)
        c_h = max(self.canvas.winfo_height(), CANVAS_HEIGHT)
        self.grid_w = max(1, c_w // CELL_SIZE)
        self.grid_h = max(1, c_h // CELL_SIZE)

        # Edge behavior
        self.wrap = WRAP_EDGES

        # Game state
        self.move_job = None
        self.reset()

        # Key bindings
        root.bind('<Key>', self.on_key)
        # For arrow keys on some platforms
        root.bind('<Up>', lambda e: self.set_direction((0, -1)))
        root.bind('<Down>', lambda e: self.set_direction((0, 1)))
        root.bind('<Left>', lambda e: self.set_direction((-1, 0)))
        root.bind('<Right>', lambda e: self.set_direction((1, 0)))

        # Initial draw
        self.draw()

    def reset(self):
        if self.move_job:
            self.root.after_cancel(self.move_job)
            self.move_job = None
        # Compute current grid dimensions from canvas size so logic adapts to window.
        # If the canvas hasn't been properly realized yet, fall back to previously
        # calculated values or the default CANVAS_* constants.
        c_w = self.canvas.winfo_width()
        c_h = self.canvas.winfo_height()
        if c_w >= CELL_SIZE and c_h >= CELL_SIZE:
            self.grid_w = max(1, c_w // CELL_SIZE)
            self.grid_h = max(1, c_h // CELL_SIZE)

        mid_x = self.grid_w // 2
        mid_y = self.grid_h // 2
        # initialize with an extra tail segment so the tail occupies its own cell
        # (the tail will be drawn as a triangle in the last segment)
        self.snake = [
            (mid_x, mid_y),
            (max(0, mid_x - 1), mid_y),
            (max(0, mid_x - 2), mid_y),
            (max(0, mid_x - 3), mid_y),
        ]
        self.direction = (1, 0)
        self.next_direction = self.direction
        self.score_var.set(0)
        self.score = 0
        self.game_over = False
        self.paused = False
        self.spawn_food()
        self.schedule_move()
        # Compute pixel offsets to center grid inside canvas (if there's extra space)
        cw = max(self.canvas.winfo_width(), self.grid_w * CELL_SIZE)
        ch = max(self.canvas.winfo_height(), self.grid_h * CELL_SIZE)
        self.pixel_offset_x = (cw - (self.grid_w * CELL_SIZE)) // 2
        self.pixel_offset_y = (ch - (self.grid_h * CELL_SIZE)) // 2

        # clear any game-over prompt flag so a new game can prompt again
        self._game_over_prompted = False

    # High score persistence
    def load_scores(self):
        try:
            with open(HIGHSCORE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except Exception:
            pass
        return []

    def save_scores(self, scores):
        try:
            with open(HIGHSCORE_FILE, 'w', encoding='utf-8') as f:
                json.dump(scores, f, ensure_ascii=False, indent=2)
        except Exception as e:
            # non-fatal: show message
            messagebox.showerror('Error', f'Could not save high scores: {e}')

    def add_score(self, name, score):
        scores = self.load_scores()
        from datetime import datetime
        entry = {'name': name, 'score': int(score), 'date': datetime.utcnow().isoformat()}
        scores.append(entry)
        # sort desc and trim
        scores = sorted(scores, key=lambda e: e['score'], reverse=True)[:MAX_HIGH_SCORES]
        self.save_scores(scores)

    def show_high_scores(self):
        scores = self.load_scores()
        if not scores:
            messagebox.showinfo('High Scores', 'No high scores yet.')
            return
        lines = [f"{i+1}. {s['name']} — {s['score']}" for i, s in enumerate(scores)]
        messagebox.showinfo('High Scores', '\n'.join(lines))

    def on_game_over(self):
        # only prompt once per game over
        if getattr(self, '_game_over_prompted', False):
            return
        self._game_over_prompted = True

        # Ask whether to save
        try:
            save = messagebox.askyesno('Save score?', f'Your score: {self.score}\nSave to high scores?')
        except Exception:
            # if dialogs fail for any reason, just reset
            self.reset()
            return

        if save:
            name = simpledialog.askstring('Name', 'Enter your name:', parent=self.root)
            if not name:
                name = 'Anonymous'
            self.add_score(name, self.score)
            messagebox.showinfo('Saved', 'Score saved to highscores.')
            # Optionally show the list
            self.show_high_scores()
        # Restart game (without saving if they chose not to)
        self.reset()

    def spawn_food(self):
        free = [(x, y) for x in range(self.grid_w) for y in range(self.grid_h) if (x, y) not in self.snake]
        self.food = random.choice(free) if free else None

    def on_key(self, event):
        key = event.keysym.lower()
        if key in ('escape',):
            self.root.quit()
        if key in ('p', 'space'):
            if not self.game_over:
                self.paused = not self.paused
                if not self.paused and not self.game_over and not self.move_job:
                    self.schedule_move()
        if key == 'r':
            self.reset()
        if key == 'b':
            # Toggle wrap vs walls
            self.wrap = not getattr(self, 'wrap', True)

        if not self.paused and not self.game_over:
            if key in ('left', 'a'):
                self.set_direction((-1, 0))
            elif key in ('right', 'd'):
                self.set_direction((1, 0))
            elif key in ('up', 'w'):
                self.set_direction((0, -1))
            elif key in ('down', 's'):
                self.set_direction((0, 1))

    def set_direction(self, new_dir):
        dx, dy = new_dir
        cdx, cdy = self.direction
        # Prevent immediate reverse when snake longer than 1
        if (dx, dy) == (-cdx, -cdy) and len(self.snake) > 1:
            return
        self.next_direction = (dx, dy)

    def schedule_move(self):
        if self.move_job:
            self.root.after_cancel(self.move_job)
        self.move_job = self.root.after(MOVE_INTERVAL_MS, self.move_snake)

    def move_snake(self):
        if self.paused or self.game_over:
            self.move_job = None
            return

        self.direction = self.next_direction
        dx, dy = self.direction
        head_x, head_y = self.snake[0]
        nx, ny = (head_x + dx, head_y + dy)

        if getattr(self, 'wrap', True):
            new_head = self.clamp_pos((nx, ny))
        else:
            # Solid walls: hitting the boundary ends the game
            if nx < 0 or ny < 0 or nx >= self.grid_w or ny >= self.grid_h:
                self.game_over = True
                self.draw()
                self.move_job = None
                # prompt to save / restart
                self.on_game_over()
                return
            new_head = (nx, ny)

        if new_head in self.snake:
            self.game_over = True
            self.draw()  # show game over
            self.move_job = None
            # prompt to save / restart
            self.on_game_over()
            return

        self.snake.insert(0, new_head)
        if self.food and new_head == self.food:
            self.score += 1
            self.score_var.set(self.score)
            self.spawn_food()
        else:
            self.snake.pop()

        self.draw()
        self.schedule_move()

    def draw_grid(self):
        # optional subtle grid; skipped for performance (commented out)
        pass

    def on_resize(self, event):
        # Recompute the number of grid cells that fit in the canvas
        new_w = max(1, event.width // CELL_SIZE)
        new_h = max(1, event.height // CELL_SIZE)

        # If nothing changed, just return
        if getattr(self, 'grid_w', None) == new_w and getattr(self, 'grid_h', None) == new_h:
            return

        old_w = getattr(self, 'grid_w', None)
        old_h = getattr(self, 'grid_h', None)

        # If we have previous grid dimensions, handle grow vs shrink.
        if old_w is not None and old_h is not None and (old_w > 0 and old_h > 0):
            grew_width = new_w > old_w
            grew_height = new_h > old_h
            shrank = (new_w < old_w) or (new_h < old_h)

            # If the canvas grew (only), keep snake positions unchanged (no remap).
            # This makes the playable area expand while the snake stays where it is.
            if (grew_width or grew_height) and not shrank:
                self.grid_w = new_w
                self.grid_h = new_h
                # Food outside new bounds? respawn it
                if self.food and (self.food[0] >= new_w or self.food[1] >= new_h):
                    self.spawn_food()
            else:
                # Shrink (or mixed grow+shrink): map proportionally and ensure validity
                def map_pos(p):
                    x, y = p
                    # scale proportionally and clamp
                    nx = int(x * new_w / old_w)
                    ny = int(y * new_h / old_h)
                    nx = max(0, min(new_w - 1, nx))
                    ny = max(0, min(new_h - 1, ny))
                    return (nx, ny)

                mapped_snake = [map_pos(p) for p in self.snake]

                # If mapping produced collisions (multiple segments collapsing to same
                # cell), it's safer to reset the game to avoid instant game-over.
                if len(set(mapped_snake)) != len(mapped_snake):
                    self.grid_w = new_w
                    self.grid_h = new_h
                    self.reset()
                    return

                # Map food and respawn if it collides with snake or falls outside
                mapped_food = map_pos(self.food) if self.food else None
                if mapped_food and mapped_food in mapped_snake:
                    mapped_food = None

                # Commit mapped positions
                self.grid_w = new_w
                self.grid_h = new_h
                self.snake = mapped_snake
                self.food = mapped_food or None
        else:
            # No previous grid recorded; just update sizes and respawn entities
            self.grid_w = new_w
            self.grid_h = new_h
            if self.food and (self.food[0] >= new_w or self.food[1] >= new_h):
                self.spawn_food()

        # Recompute pixel offsets to center the grid
        cw = max(event.width, self.grid_w * CELL_SIZE)
        ch = max(event.height, self.grid_h * CELL_SIZE)
        self.pixel_offset_x = (cw - (self.grid_w * CELL_SIZE)) // 2
        self.pixel_offset_y = (ch - (self.grid_h * CELL_SIZE)) // 2

        # Redraw to reflect the new canvas size
        self.draw()

    def clamp_pos(self, pos):
        x, y = pos
        return (x % self.grid_w, y % self.grid_h)

    def draw(self):
        self.canvas.delete('all')

        # Draw food
        if self.food:
            x, y = self.food
            self.draw_heart(x, y, FOOD_COLOR)

        # Draw snake
        snake_len = len(self.snake)
        for i, (x, y) in enumerate(self.snake):
            if i == 0:
                # head
                self.draw_cell(x, y, SNAKE_HEAD)
                # draw eyes and forked tongue using current movement direction
                self.draw_head_details(x, y, self.direction)
            else:
                # determine local direction using the previous segment (towards head)
                prev_x, prev_y = self.snake[i - 1]
                dx = prev_x - x
                dy = prev_y - y
                # handle wrap-around differences so direction is the short way around
                if getattr(self, 'wrap', True):
                    if dx > self.grid_w // 2:
                        dx -= self.grid_w
                    elif dx < -self.grid_w // 2:
                        dx += self.grid_w
                    if dy > self.grid_h // 2:
                        dy -= self.grid_h
                    elif dy < -self.grid_h // 2:
                        dy += self.grid_h

                # normalize to -1/0/1
                ndx = 0 if dx == 0 else (1 if dx > 0 else -1)
                ndy = 0 if dy == 0 else (1 if dy > 0 else -1)

                # if this is the last segment, draw the tail triangle pointing away
                if i == snake_len - 1:
                    tail_dir = (-ndx, -ndy)
                    # draw only the triangle for the tail (no square cell)
                    self.draw_tail_triangle(x, y, tail_dir)
                else:
                    # draw stripes perpendicular to the local direction for body segments
                    self.draw_striped_cell(x, y, i, (ndx, ndy))

        # Use actual canvas size for HUD centering
        cw = max(self.canvas.winfo_width(), self.grid_w * CELL_SIZE)
        ch = max(self.canvas.winfo_height(), self.grid_h * CELL_SIZE)
        cx = cw // 2
        cy = ch // 2

        if self.paused and not self.game_over:
            self.canvas.create_text(cx, cy, text='PAUSED', fill=TEXT_COLOR, font=(None, 24))

        if self.game_over:
            self.canvas.create_text(cx, cy - 10, text='GAME OVER', fill=FOOD_COLOR, font=(None, 28, 'bold'))
            self.canvas.create_text(cx, cy + 18, text='Press R to restart', fill=TEXT_COLOR, font=(None, 14))

    def draw_cell(self, gx, gy, color):
        # Draw cell using pixel offsets so the logical grid is centered in canvas
        px = getattr(self, 'pixel_offset_x', 0)
        py = getattr(self, 'pixel_offset_y', 0)
        x1 = px + gx * CELL_SIZE
        y1 = py + gy * CELL_SIZE
        x2 = x1 + CELL_SIZE
        y2 = y1 + CELL_SIZE
        self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline='')

    def draw_striped_cell(self, gx, gy, index, dir_vec):
        """Draw a snake body cell with a simple striped pattern to mimic python bands.

        The pattern is created by first filling the cell with the base body color
        and then overlaying vertical stripes of a darker stripe color. The
        pattern offset varies with the segment index and cell coordinates so
        the stripes stagger along the snake.
        """
        px = getattr(self, 'pixel_offset_x', 0)
        py = getattr(self, 'pixel_offset_y', 0)
        x1 = px + gx * CELL_SIZE
        y1 = py + gy * CELL_SIZE
        x2 = x1 + CELL_SIZE
        y2 = y1 + CELL_SIZE

        # base fill
        self.canvas.create_rectangle(x1, y1, x2, y2, fill=SNAKE_BODY, outline='')

        # stripe configuration
        stripe_color = SNAKE_STRIPE
        stripe_w = max(2, CELL_SIZE // 4)
        stripe_h = stripe_w

        # vary offset so stripes appear to shift along the snake and across the grid
        offset = (index + gx + gy) % 2

        ndx, ndy = dir_vec

        if ndx == 0 and ndy != 0:
            # segment is vertical -> draw horizontal stripes
            py_off = 0
            while py_off < CELL_SIZE:
                band_index = py_off // stripe_h
                if (band_index + offset) % 2 == 0:
                    sy1 = y1 + py_off
                    sy2 = min(y2, sy1 + stripe_h)
                    self.canvas.create_rectangle(x1, sy1, x2, sy2, fill=stripe_color, outline='')
                py_off += stripe_h
        else:
            # default: draw vertical stripes (for horizontal segments and corners)
            px_off = 0
            while px_off < CELL_SIZE:
                band_index = px_off // stripe_w
                if (band_index + offset) % 2 == 0:
                    sx1 = x1 + px_off
                    sx2 = min(x2, sx1 + stripe_w)
                    self.canvas.create_rectangle(sx1, y1, sx2, y2, fill=stripe_color, outline='')
                px_off += stripe_w

    def cell_bbox(self, gx, gy):
        px = getattr(self, 'pixel_offset_x', 0)
        py = getattr(self, 'pixel_offset_y', 0)
        x1 = px + gx * CELL_SIZE
        y1 = py + gy * CELL_SIZE
        x2 = x1 + CELL_SIZE
        y2 = y1 + CELL_SIZE
        return x1, y1, x2, y2

    def draw_head_details(self, gx, gy, dir_vec):
        """Draw two eyes and a forked tongue on the head. dir_vec is (dx,dy).

        Eyes are small black ovals placed slightly forward and to the sides.
        The forked tongue is two short red lines projecting in the movement
        direction and slightly diverging.
        """
        x1, y1, x2, y2 = self.cell_bbox(gx, gy)
        cx = (x1 + x2) / 2
        cy = (y1 + y2) / 2

        dx, dy = dir_vec
        # normalize to -1/0/1
        ndx = 0 if dx == 0 else (1 if dx > 0 else -1)
        ndy = 0 if dy == 0 else (1 if dy > 0 else -1)

        eye_r = max(1, CELL_SIZE // 8)
        # offsets relative to center
        forward = CELL_SIZE * 0.25
        side = CELL_SIZE * 0.22

        if ndx == 1 and ndy == 0:
            # facing right
            e1 = (cx + forward, cy - side)
            e2 = (cx + forward, cy + side)
            t_base = (cx + CELL_SIZE * 0.5, cy)
            t_dir = (1, 0)
        elif ndx == -1 and ndy == 0:
            # facing left
            e1 = (cx - forward, cy - side)
            e2 = (cx - forward, cy + side)
            t_base = (cx - CELL_SIZE * 0.5, cy)
            t_dir = (-1, 0)
        elif ndx == 0 and ndy == -1:
            # facing up
            e1 = (cx - side, cy - forward)
            e2 = (cx + side, cy - forward)
            t_base = (cx, cy - CELL_SIZE * 0.5)
            t_dir = (0, -1)
        else:
            # facing down (ndx==0 and ndy==1) or default
            e1 = (cx - side, cy + forward)
            e2 = (cx + side, cy + forward)
            t_base = (cx, cy + CELL_SIZE * 0.5)
            t_dir = (0, 1)

        # draw eyes
        self.canvas.create_oval(e1[0] - eye_r, e1[1] - eye_r, e1[0] + eye_r, e1[1] + eye_r, fill=EYE_COLOR, outline='')
        self.canvas.create_oval(e2[0] - eye_r, e2[1] - eye_r, e2[0] + eye_r, e2[1] + eye_r, fill=EYE_COLOR, outline='')

        # draw forked tongue: two short lines diverging from base in t_dir
        tx_len = CELL_SIZE * 0.45
        spread = CELL_SIZE * 0.18
        # left fork endpoint
        ldx = t_dir[0] * tx_len - t_dir[1] * spread
        ldy = t_dir[1] * tx_len + t_dir[0] * spread
        # right fork endpoint
        rdx = t_dir[0] * tx_len + t_dir[1] * spread
        rdy = t_dir[1] * tx_len - t_dir[0] * spread

        self.canvas.create_line(t_base[0], t_base[1], t_base[0] + ldx, t_base[1] + ldy, fill=TONGUE_COLOR, width=max(1, CELL_SIZE // 10))
        self.canvas.create_line(t_base[0], t_base[1], t_base[0] + rdx, t_base[1] + rdy, fill=TONGUE_COLOR, width=max(1, CELL_SIZE // 10))

    def draw_tail_triangle(self, gx, gy, tail_dir):
        """Draw a small triangle at the end of the last segment pointing away from the body.

        tail_dir is a tuple (dx,dy) indicating the direction the tail tip should point.
        """
        # Make the tail triangle occupy the full cell and have its base flush
        # against the adjacent body edge so it visually attaches to the body.
        x1, y1, x2, y2 = self.cell_bbox(gx, gy)
        cx = (x1 + x2) / 2
        cy = (y1 + y2) / 2

        dx, dy = tail_dir
        # normalize to -1/0/1
        ndx = 0 if dx == 0 else (1 if dx > 0 else -1)
        ndy = 0 if dy == 0 else (1 if dy > 0 else -1)

        # Vertices depend on direction. The base occupies the entire cell edge
        # adjacent to the body, the tip is at the center of the opposite edge.
        if ndx == 1 and ndy == 0:
            # pointing right: base is left edge, tip at right center
            v1 = (x1, y1)
            v2 = (x1, y2)
            tip = (x2, cy)
        elif ndx == -1 and ndy == 0:
            # pointing left: base is right edge, tip at left center
            v1 = (x2, y1)
            v2 = (x2, y2)
            tip = (x1, cy)
        elif ndx == 0 and ndy == 1:
            # pointing down: base is top edge, tip at bottom center
            v1 = (x1, y1)
            v2 = (x2, y1)
            tip = (cx, y2)
        elif ndx == 0 and ndy == -1:
            # pointing up: base is bottom edge, tip at top center
            v1 = (x1, y2)
            v2 = (x2, y2)
            tip = (cx, y1)
        else:
            # fallback: small centered triangle
            tip = (cx, cy - CELL_SIZE * 0.4)
            v1 = (cx - CELL_SIZE * 0.25, cy + CELL_SIZE * 0.25)
            v2 = (cx + CELL_SIZE * 0.25, cy + CELL_SIZE * 0.25)

        # Fill with the body color so the tail visually reads as part of the snake.
        self.canvas.create_polygon(tip[0], tip[1], v1[0], v1[1], v2[0], v2[1], fill=SNAKE_BODY, outline='')

    def draw_heart(self, gx, gy, color):
        """Draw a simple heart shape inside the given grid cell.

        The heart is composed from two filled ovals (lobes) and a filled
        triangle for the lower point. This keeps it fast and looks good at
        small pixel sizes.
        """
        x1, y1, x2, y2 = self.cell_bbox(gx, gy)
        w = x2 - x1
        h = y2 - y1

        # lobe size relative to cell
        l_w = w * 0.5
        l_h = h * 0.5

        # left lobe center
        lx = x1 + w * 0.3
        ly = y1 + h * 0.35
        # right lobe center
        rx = x1 + w * 0.7
        ry = ly

        # draw lobes
        self.canvas.create_oval(lx - l_w / 2, ly - l_h / 2, lx + l_w / 2, ly + l_h / 2, fill=color, outline='')
        self.canvas.create_oval(rx - l_w / 2, ry - l_h / 2, rx + l_w / 2, ry + l_h / 2, fill=color, outline='')

        # triangle tip: top point is roughly middle of lobes bottom, tip is at bottom center
        top_x = (lx + rx) / 2
        top_y = ly + l_h / 4
        tip_x = x1 + w / 2
        tip_y = y2 - h * 0.1

        # left and right base points just under lobes
        left_base_x = x1 + w * 0.15
        left_base_y = y1 + h * 0.6
        right_base_x = x1 + w * 0.85
        right_base_y = left_base_y

        self.canvas.create_polygon(top_x, top_y, left_base_x, left_base_y, tip_x, tip_y, right_base_x, right_base_y, fill=color, outline='')


def main():
    root = tk.Tk()
    # set a dark background for frames
    root.configure(bg=BG)
    app = SnakeTk(root)
    root.mainloop()


if __name__ == '__main__':
    main()
