# Black Hole Surgeon 🕳️
### RehabVerse — Exercise 3: Gomukhasana / Back Reach Challenge

---

## Concept

Two colliding singularities are on a collision course.
You are the surgeon. Your body is the instrument.

One arm reaches **over your shoulder** (elbow up, hand down your back).
The other arm reaches **behind your back** (elbow down, hand up your spine).
The gap between your hands controls the distance between two black holes.

Close the gap → the singularities approach.
Hold at minimum gap → spacetime warps → **MERGER EVENT** triggered.

---

## How to Play

```bash
# Install dependencies
pip install -r requirements.txt

# Run the game
python black_hole_surgeon.py
```

| Key | Action |
|-----|--------|
| `P` | Pause / Resume |
| `E` | End session (see summary) |
| `R` | Restart (on summary screen) |
| `Q` | Quit |

---

## Exercise Instructions

1. Stand or sit facing the camera (your full upper body should be visible)
2. Raise your **left arm** overhead, bend the elbow, and reach your hand **down your back**
3. Reach your **right arm** behind your back (elbow pointing down), hand **up your spine**
4. Try to bring your hands as close together as possible
5. **Hold** when you reach your maximum range — watch the charge arc fill
6. When the arc reaches 100%, a **Singularity Merger** event fires
7. Switch arms for the next rep (right arm overhead)

---

## Clinical Metrics Tracked

| Metric | What it measures |
|--------|-----------------|
| **Reach Gap** | Shoulder flexibility — the smaller the better |
| **Mergers** | Successful maximum-range holds (≥3 seconds at best reach) |
| **Hold Duration** | Isometric hold quality at end-range |
| **Symmetry** | Difference between left-arm-up and right-arm-up best reach |
| **Smoothness** | Movement quality — penalises jerky or compensatory motion |

---

## Visual Mechanics

- **Warp Grid** — the spacetime grid distorts proportionally to your hand gap. Maximum warp = maximum stretch
- **Arc Lightning** — electrical arc appears as hands approach; intensity = proximity
- **Singularity Radius** — the black holes grow as you reach closer
- **Particle Burst** — explosion of particles on every successful merger
- **Hold Charge Arc** — circular progress indicator at bottom centre fills during hold

---

## Warnings

- **"Gravitational Drift"** — trunk is leaning sideways. Keep your spine straight during the reach
- The game uses your elbow height to auto-detect which arm is overhead — no manual switching needed

---

## Project Structure

```
black_hole_surgeon/
├── black_hole_surgeon.py   # Main game (single file, fully self-contained)
├── requirements.txt
└── README.md
```

All audio is synthesised procedurally by NumPy + Pygame — no sound files needed.

---

## RehabVerse Exercise Series

| # | Exercise | Game | Theme |
|---|----------|------|-------|
| 1 | Straight Leg Raise | Space Mission | Rocket altitude |
| 2 | Shoulder Abduction | Tide Caller | Ocean restoration |
| 3 | Gomukhasana | **Black Hole Surgeon** | Singularity merger |
