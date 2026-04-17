# AI Chess Bot (GUI)

This project is a starter AI chess bot with a desktop GUI built in Python.

## Features

- Play as White or Black.
- Adjustable AI depth (1 to 5).
- Click-to-move board controls.
- Legal move highlighting.
- Move history panel (SAN notation).
- Time controls with increment presets and custom mode.
- Opening book toggle for stronger early-game play.
- Save and load games using PGN files.
- Improved AI evaluation (material + piece-square tables + mobility + king safety).
- Game status (check, checkmate, draw).

## Setup

1. Create and activate a Python virtual environment.
2. Install dependencies:

   pip install -r requirements.txt

3. Run the app:

   python main.py

## Roadmap

- Add optional opening book import from external files.
- Add engine analysis panel for best line and score.
- Add game result dialog and rematch flow.
