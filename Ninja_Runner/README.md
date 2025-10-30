# Ninja Runner — README

## Overview
A side-scrolling runner built with **Pygame Zero**. You control a ninja and survive as long as possible while dodging two ground enemies:
- **Blocker** (patrols left↔right in a small band)
- **Snakeslime** (rises/falls slowly near ground, lingers at the top)

The game includes a **start menu**, **music/SFX toggle**, **OOP classes for player and enemies**, **idle + sprite animations**, **jump/duck**, **win/lose**, and **score**.

---

## How to run
1. Install Pygame Zero:
   ```bash
   pip install pgzero
   ```
2. Keep the folder structure like this:
   ```
   game.py
   images/
     idle__000.png
     run__000.png ... run__009.png
     slide_005.png
     blockerbody.png blockermad.png blockersad.png
     snakeslime.png  snakeslime_ani.png
   sounds/
     menu_theme.wav game_theme.wav jump.mp3 hit.wav
   ```
3. Run:
   ```bash
   pgzrun ninja_runner.py or python ninja_runner.py
   ```

---

## Controls
- **Space** — Jump  
  - In the air, press **Space** again (and again) for **boosts** (double-jump / multi-jump up to 3 small boosts).
- **Down Arrow** — **Duck** (uses slide pose). Release to stand.
- **Left / Right** — Small nudge left/right (limited band) to time gaps better.
- **Esc** — Back to **Menu** (from Game or Win screen).
- **R** — Restart after **Game Over** or **Win**.

**Tip:** For the **blocker**, you can **double-jump** over it. For the **snakeslime**, you can **duck under** when it rises (it lingers at the top to give you a clean pass) or jump over it.

---

## Start Menu Options
- **Start Game** — begins a new run.
- **Music/Sound: On/Off** — toggles all audio (BGM + SFX).
- **Exit** — quits the game.

Menu plays **menu_theme.wav**; in-game uses **game_theme.wav**. Both loop by re-triggering when they end (simple “loop if finished” behavior).

---

## Win / Lose Conditions
- **Win:**  
  - Survive **5 seconds** **OR** reach a **score of 2** (enemies passed).  
  - “YOU WIN!” screen shows time survived and score, with **R** to replay or **Esc** to menu.
- **Lose:**  
  - Collide with any enemy (Blocker or Snakeslime).  
  - “Game Over” screen with your score. Press **R** to retry or **Esc** for menu.

---

## Scoring
- +1 point each time an enemy **passes off the left edge** without hitting you.

---

## Enemies (behaviors & animations)
- **Blocker**  
  - Ground-level enemy that **oscillates left↔right** inside a **moving band** (so it doesn’t “blink” at edges).  
  - Uses **move animation** while traveling and **idle** at edges briefly.  
  - Sprites: `blockerbody`, `blockermad`, `blockersad`.

- **Snakeslime (blob)**  
  - Approaches slower than Blocker, **rises/falls** near ground, and **lingers at the top** to allow duck-under timing.  
  - Uses **move animation** (two frames) and **idle** holds at top/bottom.  
  - Sprites: `snakeslime`, `snakeslime_ani`.

---

## Player (movement & animations)
- **Idle** (breathing bob) using `idle__000`.
- **Run** cycle using `run__000` … `run__009`.
- **Jump** pose (uses one of the run frames).
- **Duck** using `slide_005` (locks to ground and cancels vertical motion while held).
- Supports **multi-jump boosts** (up to 3 small boosts in air) for clear, controllable arcs.

---

## Object-Oriented Structure (assignment requirement)
- `Animation` — generic frame cycler with a tick step.
- `Player` — handles states (**IDLE/RUN/JUMP/DUCK**), physics, animations, and collision proxy.
- `EnemyBase` — base class that manages idle/move animations and world drift.
- `GroundPatrol` — horizontal oscillator (Blocker) with moving patrol band + edge idle.
- `GroundBouncer` — Snakeslime’s vertical movement with top/bottom “hold” windows.

Each character (player + both enemies) includes **idle** and **move/sprite animations** implemented via these classes.

---

## Assets (filenames expected)
**Images** (`images/`):
- Player: `idle__000.png`, `run__000.png` … `run__009.png`, `slide_005.png`
- Enemies:  
  - Blocker: `blockerbody.png`, `blockermad.png`, `blockersad.png`  
  - Snakeslime: `snakeslime.png`, `snakeslime_ani.png`

**Sounds** (`sounds/`):
- `menu_theme.wav` (menu BGM)
- `game_theme.wav` (in-game BGM)
- `jump.wav` — jump/boost
- `hit.wav` — collision

> If a file is missing, the game just skips it gracefully.

---

## Notes / Tuning
- Make the game easier/harder by changing:
  - `WORLD_SCROLL` (global approach speed),
  - enemy spawn timers,
  - Snakeslime’s `scroll`, `vy`, and `top_hold_frames`.
- Adjust score/time goals with `TARGET_SCORE` / `TARGET_TIME_S`.
- Tune jump feel with `MAX_AIR_BOOSTS`, `BOOST_POWER`, `MAX_UP_VEL`, or base jump power.

---

## Attribution
Sprites are from **Pygame Zero** sample image packs and classroom-safe assets. Music and SFX are placeholders—replace with your own or royalty-free files.

---

## Requirements
- Python 3.10+
- Pygame Zero 1.2+
