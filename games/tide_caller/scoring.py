"""Combines metric outputs into a single wave score and grade.

WaveScorer consumes a WaveRecord (the phase buffers captured by the state
machine) plus the current session target ROM, runs the pure functions in
metrics.py, and produces a WaveScore: the five sub-scores, a 0-100 total,
and a grade (RIPPLE / WAVE / BREAKER / TSUNAMI).

Why expose the five sub-scores and not just the total: clinically and
motivationally, "your eccentric control was weak today" is far more useful
than "73/100". The HUD shows the breakdown.

Pure module: depends only on metrics.py and config. No cv2, no state.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import config, metrics
from .state import WaveRecord


@dataclass
class WaveScore:
    """Full breakdown of one wave's quality."""

    rom: float          # 0-1
    hold: float         # 0-1
    eccentric: float    # 0-1
    concentric: float   # 0-1
    symmetry: float     # 0-1
    total: int          # 0-100
    grade: str          # RIPPLE | WAVE | BREAKER | TSUNAMI
    peak_angle: float   # degrees, for HUD / progression

    @property
    def color(self):
        """BGR display color for this wave's grade."""
        return config.GRADE_COLORS.get(self.grade, config.COL_TEXT)


class WaveScorer:
    """Turns a completed WaveRecord into a WaveScore."""

    def __init__(self, session_target_rom: float) -> None:
        # The ROM the patient is being asked to reach this session
        # (set by progression's progressive-overload logic).
        self.session_target_rom = session_target_rom

    def score(self, record: WaveRecord) -> WaveScore:
        # --- ROM achieved (vs this session's target) ---
        rom = metrics.rom_score(record.peak_angle, self.session_target_rom)

        # --- Hold quality: stability at peak, scaled by how long it held ---
        stability = metrics.stability_score(record.hold_angles)
        hold_factor = min(1.0, record.hold_duration / config.HOLD_CHARGE_SECONDS)
        hold = stability * hold_factor

        # --- Eccentric control: smoothness of the lowering phase (strict) ---
        eccentric = metrics.smoothness_score(
            record.crashing_angles, config.JERK_MAX_ECCENTRIC
        )

        # --- Concentric smoothness: smoothness of the lifting phase ---
        concentric = metrics.smoothness_score(
            record.rising_angles, config.JERK_MAX_CONCENTRIC
        )

        # --- Symmetry across the whole rep (rise + lower) ---
        left = list(record.rising_left) + list(record.crashing_left)
        right = list(record.rising_right) + list(record.crashing_right)
        symmetry = metrics.symmetry_score(left, right)

        # --- Weighted total (weights sum to 1.0 in config) ---
        total_f = 100.0 * (
            config.WEIGHT_ROM * rom
            + config.WEIGHT_HOLD * hold
            + config.WEIGHT_ECCENTRIC * eccentric
            + config.WEIGHT_CONCENTRIC * concentric
            + config.WEIGHT_SYMMETRY * symmetry
        )
        total = int(round(total_f))

        grade = self._grade(total, record.peak_angle)

        return WaveScore(
            rom=rom,
            hold=hold,
            eccentric=eccentric,
            concentric=concentric,
            symmetry=symmetry,
            total=total,
            grade=grade,
            peak_angle=record.peak_angle,
        )

    def _grade(self, total: int, peak_angle: float) -> str:
        """Map total score to a grade.

        TSUNAMI is gated on BOTH a high score band AND reaching the tsunami
        ROM tier, so it can't be earned by gaming the smoothness metrics with
        a tiny range of motion. Everything below the wave band is a RIPPLE
        (the gentle floor: a wave still formed and still cleared a patch).
        """
        if total <= config.GRADE_RIPPLE_MAX:
            return "RIPPLE"
        if total <= config.GRADE_WAVE_MAX:
            return "WAVE"
        if total <= config.GRADE_BREAKER_MAX:
            return "BREAKER"
        # top band: tsunami only if the ROM tier was actually reached
        if peak_angle >= config.TSUNAMI_ANGLE:
            return "TSUNAMI"
        return "BREAKER"
