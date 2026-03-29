# Frogger

A Python remake of the classic **Frogger** arcade game, built with [Pygame](https://www.pygame.org/).

## Requirements

- Python 3.10+
- Pygame 2.5+

## Installation

```bash
pip install -r requirements.txt
```

## Running the game

```bash
python frogger.py
```

## Controls

| Key | Action |
|-----|--------|
| ↑ / W | Move up |
| ↓ / S | Move down |
| ← / A | Move left |
| → / D | Move right |
| R | Restart (after Game Over or Level Complete) |
| ESC / Q | Quit |

## Objective

Guide the frog from the bottom of the screen up to one of the **five homes** at
the top.

1. **Road** – dodge the cars driving across the five road lanes.
2. **River** – hop onto logs and turtles to cross the water without falling in.
3. Fill **all five homes** to complete the level and advance to the next (faster)
   one.
4. You have **3 lives** and a **30-second timer** per frog.  Score bonus points
   for finishing quickly!

## Scoring

| Event | Points |
|-------|--------|
| Move forward one row | 10 |
| Reach a home | 200 + time bonus |
| Complete all five homes | 500 bonus |
