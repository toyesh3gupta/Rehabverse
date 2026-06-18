"""Pure movement-quality math on motion buffers.

Input: lists/arrays of smoothed shoulder-abduction angles (degrees) captured
by the state machine during a wave. Output: plain floats in [0, 1] or raw
metric values. No cv2, no game state, no globals.

This module is intentionally dependency-light (numpy only) so it can move
into the future shared core/ layer unchanged.

Key ideas:
- Smoothness is the inverse of *jerk* (the 3rd difference of the angle
  signal). Jerky, stop-start motion produces large 3rd differences.
- Symmetry compares the left and right arm angle trajectories.
- Stability is how little the angle wobbles while held at peak.
"""

from __future__ import annotations

import numpy as np

from . import config


def _clamp01(x: float) -> float:
    """Clamp a value into [0.0, 1.0]."""
    return float(max(0.0, min(1.0, x)))


def mean_jerk(angles) -> float:
    """Mean absolute 3rd difference of the angle signal.

    Higher = jerkier (worse). Needs at least 4 samples to have a 3rd
    difference; returns 0.0 (treated as perfectly smooth) for short buffers.
    """
    a = np.asarray(angles, dtype=float)
    if a.size < 4:
        return 0.0
    third_diff = np.diff(a, n=3)
    return float(np.mean(np.abs(third_diff)))


def smoothness_score(angles, jerk_max: float) -> float:
    """Convert jerk into a 0-1 smoothness score (1 = perfectly smooth).

    ``jerk_max`` is the ceiling at which smoothness floors to 0; eccentric
    and concentric phases use different ceilings (see config).
    """
    jerk = mean_jerk(angles)
    return _clamp01(1.0 - jerk / (jerk_max + 1e-8))


def velocity_consistency(angles) -> float:
    """How even the angular speed is across a phase (0-1, 1 = very even).

    Penalizes bursts of fast motion followed by stalls. Computed as the
    inverse of the coefficient of variation of |velocity|.
    """
    a = np.asarray(angles, dtype=float)
    if a.size < 3:
        return 1.0
    vel = np.abs(np.diff(a))
    mean_v = float(np.mean(vel))
    if mean_v < 1e-6:
        return 1.0  # essentially no motion -> not penalized here
    cv = float(np.std(vel) / mean_v)
    return _clamp01(1.0 - cv)


def symmetry_score(left, right) -> float:
    """Bilateral balance from paired left/right angle trajectories (0-1).

    Uses the mean absolute difference between the two arms across the phase.
    A mean delta of 0 deg -> 1.0; >= SYMMETRY_TOLERANCE_DEG -> 0.0.
    """
    l = np.asarray(left, dtype=float)
    r = np.asarray(right, dtype=float)
    n = min(l.size, r.size)
    if n == 0:
        return 1.0
    mean_delta = float(np.mean(np.abs(l[:n] - r[:n])))
    return _clamp01(1.0 - mean_delta / config.SYMMETRY_TOLERANCE_DEG)


def stability_score(hold_angles) -> float:
    """Steadiness while holding at peak (0-1, 1 = rock steady).

    Inverse of the standard deviation of the held angle, normalized by the
    tolerated wobble. Few samples (a very short hold) -> treated as steady.
    """
    a = np.asarray(hold_angles, dtype=float)
    if a.size < 2:
        return 1.0
    wobble = float(np.std(a))
    return _clamp01(1.0 - wobble / config.HOLD_STABILITY_TOLERANCE_DEG)


def rom_score(peak_angle: float, target_angle: float) -> float:
    """ROM achieved relative to this session's target (0-1, capped at 1.0).

    Measured against the *session target*, not an absolute max, so the score
    stays meaningful as progressive overload raises the bar. A tiny headroom
    above 1.0 is allowed so tsunami-tier overshoot reads as a clean 1.0.
    """
    if target_angle <= 0:
        return 0.0
    return _clamp01(peak_angle / target_angle)
