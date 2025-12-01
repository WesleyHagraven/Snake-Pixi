Snake - Pixel Snakes
=====================

A simple Snake game implemented in Python using Tkinter (Canvas).

Features
- Arrow keys or WASD to move
- Eat apples to grow and gain score
- Press P or Space to pause
- Press R to restart after game over
- Esc to quit
 - Play area scales with window size; food spawns across the whole visible grid

Recent enhancements
- Striped python-style body: the snake body shows alternating darker stripes.
- Stripes orient perpendicular to movement: when the snake moves vertically the
	stripes are drawn horizontally so the pattern reads correctly.
- Head details: two black eyes and a forked red tongue that point in the
	current movement direction.
- Tail is an actual snake segment rendered as a full-cell triangle attached to
	the body (not just a small decorative tip).
- Food is now drawn as a red heart instead of a square.
- Toggle edge behavior: press `B` to switch between wrap-around and solid
	walls.

Requirements
- Python 3.8+ (Tkinter is included in the standard library for most installations)

Run & platform notes
- On Windows and macOS Tkinter is usually available by default. On Debian/Ubuntu
	you may need to install the system package: `sudo apt install python3-tk`.

Run (PowerShell)

```powershell
# Run the Tkinter version (no external packages required)
python snake_tk.py
```

Run (PowerShell)

```powershell
# Run the Tkinter version (no external packages required)
python snake_tk.py
```

Notes & Next steps
- If you want sound effects, add small WAV files and play them on eating / game over.
- Consider adding a persistent high-score file or local database.
- Tweak `MOVE_INTERVAL_MS` in `snake_tk.py` to change snake speed or add levels.

Notes on implemented visuals
- The snake body uses two colors `SNAKE_BODY` and `SNAKE_STRIPE` defined in
	`snake_tk.py`. Stripe thickness scales with `CELL_SIZE`.
- The tail triangle is filled with `SNAKE_BODY` to visually integrate with the
	rest of the body. If you prefer stripe-colored or tapered tails, see the
	source and I can update it.

Removed files
- `main.py` (Pygame) removed — this repository now uses the Tkinter implementation to avoid conflicts.

License
- Feel free to use and modify this code for learning and personal projects.

Run the Tkinter app:

```powershell
python snake_tk.py
```

License
- Feel free to use and modify this code for learning and personal projects.