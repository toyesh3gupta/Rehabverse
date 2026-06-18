"""All tunable constants for Tide Caller in one place.

ROM thresholds, hold durations, scoring weights, color palette, target ROM tiers.
Keep magic numbers OUT of every other file - they live here.

Conventions:
- Angles are in DEGREES (shoulder abduction: arm-at-side ~= small angle,
  arm-overhead ~= large angle, measured hip-shoulder-elbow).
- Colors are BGR tuples (because all rendering is OpenCV / cv2).
"""

# =============================================================
# WINDOW
# =============================================================
WINDOW_NAME = "RehabVerse - Tide Caller"
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
CAMERA_INDEX = 0

# =============================================================
# POSE / DETECTION
# =============================================================
MIN_DETECTION_CONFIDENCE = 0.5
MIN_TRACKING_CONFIDENCE = 0.5

# Number of raw angle samples kept for the moving-average smoothing.
# Matches the proven 10-frame window used in the SLR engine.
ROM_HISTORY_LEN = 10

# =============================================================
# ROM THRESHOLDS  (shoulder abduction angle, degrees)
# =============================================================
# Arm resting at side -> roughly this angle. Below this = "down".
REST_ANGLE = 25

# Patient must cross this to be considered actively raising (RISING state).
RISE_THRESHOLD = 45

# Hysteresis for the rise/return rep boundary (avoids flicker).
# Going above RISE_UP latches "rising"; dropping below RISE_DOWN latches "down".
RISE_UP = 50
RISE_DOWN = 35

# Peak-ROM tiers: which kind of wave a held peak produces.
#   below WAVE_MIN_ANGLE  -> RIPPLE  (gentle, still clears a patch as 'murky')
#   WAVE_MIN_ANGLE..TSUNAMI_ANGLE -> WAVE / BREAKER (graded by score)
#   >= TSUNAMI_ANGLE      -> TSUNAMI eligible (bonus, if score band also met)
WAVE_MIN_ANGLE = 70
TSUNAMI_ANGLE = 120

# =============================================================
# HOLD / CHARGE
# =============================================================
# Seconds the patient must hold near peak ROM to fully charge a wave.
HOLD_CHARGE_SECONDS = 2.0

# How many degrees of wobble we tolerate at peak before stability drops.
# Used by the hold-quality (stability) metric.
HOLD_STABILITY_TOLERANCE_DEG = 8.0

# Patient is considered "at peak" (charging) when within this many degrees
# of their highest angle reached during the current rise.
PEAK_BAND_DEG = 10.0

# =============================================================
# SCORING WEIGHTS  (must sum to 1.0)
# =============================================================
WEIGHT_ROM = 0.25
WEIGHT_HOLD = 0.20
WEIGHT_ECCENTRIC = 0.25   # lowering smoothness - the clinical differentiator
WEIGHT_CONCENTRIC = 0.15  # lifting smoothness
WEIGHT_SYMMETRY = 0.15    # left vs right balance

# Grade score bands (0-100). TSUNAMI also requires TSUNAMI_ANGLE ROM tier.
GRADE_RIPPLE_MAX = 40
GRADE_WAVE_MAX = 65
GRADE_BREAKER_MAX = 85
# above GRADE_BREAKER_MAX (and tsunami ROM tier) -> TSUNAMI

# =============================================================
# METRIC TOLERANCES
# =============================================================
# Symmetry: mean |left - right| beyond this (deg) scores zero symmetry.
SYMMETRY_TOLERANCE_DEG = 25.0

# Jerk ceilings: mean abs 3rd-difference of the angle signal at/above which
# the smoothness score floors to zero. Eccentric is judged more strictly.
JERK_MAX_ECCENTRIC = 6.0
JERK_MAX_CONCENTRIC = 9.0

# =============================================================
# DISPLAY SMOOTHING
# =============================================================
# Tide surface eases toward its target height each frame (same technique as
# the SLR rocket altitude smoothing: heavy weight on the previous value).
TIDE_SMOOTHING_PREV = 0.92
TIDE_SMOOTHING_TARGET = 0.08

# =============================================================
# SESSION / PROGRESSION
# =============================================================
# Quality waves needed to complete a session (clinical dosage).
WAVE_TARGET = 10

# Soft safety cap: end the session gracefully after this long regardless,
# to protect pain/fatigue patients from overexertion.
SESSION_TIME_CAP_SECONDS = 15 * 60

# Progressive overload: next session target = recorded max * this factor,
# nudged up only after consistently good sessions, capped by PT ceiling.
OVERLOAD_TARGET_FACTOR = 0.90
OVERLOAD_STEP_DEG = 3.0
MAX_SAFE_ROM_DEG = 150.0  # clinical ceiling; never auto-escalate past this

# =============================================================
# COLOR PALETTE  (BGR for cv2)
# Calm coastal: deep blues, teals, sandy gold, foam white, sunset orange.
# =============================================================
COL_DEEP_SEA = (90, 50, 15)      # deep ocean blue
COL_TIDE = (170, 120, 40)        # mid teal water
COL_SHALLOW = (200, 180, 90)     # shallow teal
COL_FOAM = (245, 245, 240)       # foam white
COL_SAND = (130, 200, 235)       # sandy gold
COL_SHORE_SUNSET = (70, 140, 255)  # sunset orange on shore
COL_DARKNESS = (40, 30, 35)      # corrupted / darkness patch
COL_DARKNESS_MURKY = (70, 60, 70)  # patch cleared by a weak ripple
COL_RUNE = (200, 220, 255)       # revealed rune / treasure highlight
COL_HUD_BG = (30, 22, 14)        # HUD panel background
COL_HUD_ACCENT = (220, 180, 90)  # HUD accent (teal-gold)
COL_TEXT = (245, 245, 245)       # primary HUD text

# Grade -> display color (BGR)
GRADE_COLORS = {
    "RIPPLE": (200, 200, 200),
    "WAVE": (200, 180, 90),
    "BREAKER": (90, 220, 120),
    "TSUNAMI": (70, 140, 255),
}
