Snake - Pixel Snakes
=====================

A simple Snake game implemented in Python using Pygame.

Features
- Arrow keys or WASD to move
- Eat apples to grow and gain score
- Press P or Space to pause
- Press R to restart after game over
- Esc to quit

Requirements
- Python 3.8+ (Windows supported)
- Pygame (see `requirements.txt`)

Install and run (PowerShell)

```powershell
# create virtual environment (optional but recommended)
python -m venv .venv; .\.venv\Scripts\Activate.ps1

# install dependencies
python -m pip install -r requirements.txt

# run the game
python main.py
```

Notes & Next steps
- If you want sound effects, add small WAV files and play them on eating / game over.
- Consider adding a persistent high-score file or local database.
- Tweak `MOVE_INTERVAL_MS` in `main.py` to change snake speed or add levels.

License
- Feel free to use and modify this code for learning and personal projects.