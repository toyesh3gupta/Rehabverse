# Phoenix Ascend - Python/OpenCV Prototype

A working prototype of the core gameplay loop described in your design doc:
**Abduct -> Hold -> Adduct -> Reward**, tracked live from a webcam using
MediaPipe Pose, rendered with OpenCV, and logged to SQLite.

This covers the Python / OpenCV / MediaPipe / SQLite parts of your stack.
Unity and the Node.js/Express backend are separate runtimes from Python, so
they aren't included here — see "Where Unity & Node fit in" below for how
to connect this to them later.

## Setup

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Stand a few feet back so your shoulders, elbows, and hips are all visible
in frame. Controls: `q` to quit and save the session, `r` to reset score
without restarting the app.

## How the angle is measured

`pose_tracker.py` uses MediaPipe's **Pose Landmarker** (the current "Tasks"
API — see note below) to get hip, shoulder, and elbow landmarks, then
computes the **shoulder abduction angle** as the angle between two vectors
in the camera's 2D image plane:

- Torso vector: shoulder -> hip (this points the same way a relaxed arm
  hangs, so it's the "zero" reference)
- Upper-arm vector: shoulder -> elbow

`0°` = arm relaxed at your side, `90°` = arm straight out to the side,
`150°+` = arm overhead. This is a **monocular 2D approximation** — accurate
enough for a front-facing gamified exercise, but it's not a clinical
goniometer. Keep the camera roughly perpendicular to the player and at
chest height for the most reliable readings. If you need true 3D angles
later, MediaPipe also exposes a `z` coordinate per landmark you could fold
into the vector math.

### A note on the mediapipe API

Mediapipe restructured its Python API in recent releases: the older
`mp.solutions.pose.Pose(...)` interface (used in a lot of older tutorials)
has been fully removed from `pip install mediapipe` as of version 0.10.18+.
This code uses the current **Tasks API** (`PoseLandmarker`) instead, which
needs a separately downloaded `.task` model file. `pose_tracker.py` handles
that automatically — on first run it downloads a ~5-30MB model file from
Google's servers and caches it locally, so every run after the first is
instant. If your network blocks `storage.googleapis.com` (this happens on
some school/corporate Wi-Fi), the error message will give you a direct
link to download it manually instead.

## File map

| File | Responsibility |
|---|---|
| `config.py` | All tunable constants (tolerances, level thresholds, orb targets, combo tiers) |
| `pose_tracker.py` | MediaPipe wrapper, angle smoothing (EMA filter), visibility checks |
| `game_engine.py` | The phase state machine (`collection -> stability -> banking`), scoring, levels, combos |
| `renderer.py` | Draws the phoenix sprite (wings driven by live angle) and the HUD/overlays |
| `database.py` | SQLite session logging (score, reps, best combo, max ROM per session) |
| `main.py` | Wires webcam capture -> pose tracking -> game engine -> rendering into the main loop |

## Tuning it for a real patient

Everything that affects difficulty and sensitivity lives in `config.py`:

- `GREEN_TOLERANCE_DEG` / `YELLOW_TOLERANCE_DEG` — how forgiving the
  "correct movement" detection is. Widen these for early-stage patients
  with limited control, narrow them as precision improves.
- `STABILITY_HOLD_SECONDS` — length of the isometric hold in Phase 2.
- `ORB_TARGETS` — the angle checkpoints (30/60/90/120° by default, matching
  your spec). Add/remove entries to change which angles are trained.
- `LEVELS` — each level's max angle range and reps-needed-to-advance.
- `ANGLE_SMOOTHING_ALPHA` — raise this if the angle reading feels laggy,
  lower it if it feels jittery/noisy.

## What's implemented vs. what's a stub

Implemented and tested (logic verified with simulated angle sequences,
since this dev sandbox has no webcam):
- Real-time shoulder angle extraction for both arms
- Full collection -> stability -> banking cycle
- 4-level progression system matching your spec's ranges
- Combo system (Flame/Solar/Legendary tiers) with score multipliers
- Green/Yellow/Red real-time feedback aura
- Phoenix sprite whose wings visually mirror live arm angle
- SQLite session logging

Not yet built (flagged so nothing's a surprise):
- Posture-compensation detection (e.g. shoulder hiking, leaning) — feedback
  color currently only checks angle-to-target, not compensatory movement
- Persistent feather-based unlocks (cosmetics/environments) — feathers are
  tracked and stored, but there's no "shop" UI yet
- Unity front-end and the Node/Express API layer

## Where Unity & Node fit in

This Python script is a fully playable standalone prototype, useful for
testing the exercise mechanics and getting clinician feedback fast. If you
do want the Unity version from your original spec:

- Unity can't run MediaPipe-Python directly. The common pattern is to run
  this Python process as a separate pose-tracking server: have it stream
  joint angles over a local WebSocket or UDP socket, and have Unity
  (C#) consume that stream to drive its own phoenix animation/3D scene.
- The Node.js/Express + SQLite layer in your spec would sit between the
  game client (Python prototype or Unity) and a persistent store for
  multi-session history, multi-patient accounts, and clinician dashboards.
  `database.py` already writes to a local SQLite file in the same schema
  you'd want that backend to read from — that's a natural seam to wire in
  an HTTP POST per session instead of (or in addition to) the local write.

Happy to build either of those next — the WebSocket bridge to Unity, or
the Express API + multi-patient schema — whichever you want to tackle
first.

## A practical note

This is a software prototype, not a certified medical device — angles
are camera-plane estimates, not clinical-grade measurements. For real
patient use, it's worth having a physiotherapist review the angle
tolerances and progression thresholds in `config.py` against the specific
patient's prescribed protocol before relying on it for treatment decisions.
