"""Top-level draw coordinator for Tide Caller (basic playable version).

This first pass draws everything itself so the game is playable end to end:
  - a rising tide whose height follows the smoothed arm angle
  - a beach strip with darkness patches that clear as waves complete
  - a HUD panel (telemetry, scores, session progress) in the SLR style
  - state-driven prompts (RAISE / HOLD / RELEASE ...)

Later this will be split into render/ocean.py, render/beach.py,
render/sorcerer.py, render/hud.py and render/particles.py, and TideRenderer
will just orchestrate them. Keeping it monolithic for v1 gets us on-screen
fast; the public method (render) won't change when we refactor.

All colors are BGR (cv2). Owns no game logic.
"""

from __future__ import annotations

import cv2
import numpy as np

from . import config
from .state import TideState


# Prompt text + color shown per state.
_PROMPTS = {
    TideState.CALIBRATING: ("FIND YOUR STANCE", config.COL_FOAM),
    TideState.IDLE_LOW_TIDE: ("RAISE YOUR ARMS TO CALL THE TIDE", config.COL_SHALLOW),
    TideState.RISING: ("RISING...", config.COL_TIDE),
    TideState.CHARGING: ("HOLD AT PEAK - CHARGING", config.COL_HUD_ACCENT),
    TideState.CHARGED: ("RELEASE THE TIDE", config.COL_FOAM),
    TideState.CRASHING: ("CRASHING - CONTROL THE LOWER", config.COL_SHORE_SUNSET),
    TideState.WASHING: ("", config.COL_FOAM),
    TideState.WAVE_SCORED: ("", config.COL_FOAM),
    TideState.PAUSED: ("PAUSED  (r to resume)", config.COL_SHORE_SUNSET),
    TideState.SESSION_COMPLETE: ("THE COAST IS RESTORED", config.COL_FOAM),
}


class TideRenderer:
    """Draws one frame of Tide Caller onto the webcam image."""

    def __init__(self) -> None:
        self.w = config.FRAME_WIDTH
        self.h = config.FRAME_HEIGHT
        # eased tide height (0-1 of usable height); smoothed each frame
        self._tide_display = 0.0
        # horizon line: top of the ocean band when tide is full
        self._sea_top_min = int(self.h * 0.45)
        self._beach_top = int(self.h * 0.78)

    # ------------------------------------------------------------------
    def render(self, frame, *, state, avg_angle, left_angle, right_angle,
               symmetry_pct, session, last_score, charge_fraction):
        """Draw the full scene. Returns the modified frame.

        Args mirror what main.py has on hand each frame; everything is
        plain data so the renderer stays logic-free.
        """
        self._draw_ocean(frame, avg_angle, charge_fraction, state)
        self._draw_beach(frame, session)
        self._draw_hud(frame, avg_angle, left_angle, right_angle,
                       symmetry_pct, session, last_score)
        self._draw_prompt(frame, state, last_score)
        return frame

    # ------------------------------------------------------------------
    # OCEAN
    # ------------------------------------------------------------------
    def _draw_ocean(self, frame, avg_angle, charge_fraction, state):
        # Map arm angle -> target tide fill (0 at rest, 1 at tsunami tier).
        target = np.interp(
            avg_angle,
            [config.REST_ANGLE, config.TSUNAMI_ANGLE],
            [0.0, 1.0],
        )
        target = float(np.clip(target, 0.0, 1.0))
        # Eased rise/fall (same smoothing technique as the SLR rocket).
        self._tide_display = (config.TIDE_SMOOTHING_PREV * self._tide_display
                              + config.TIDE_SMOOTHING_TARGET * target)

        # Sea surface y: higher tide -> smaller y (further up the frame).
        sea_top = int(np.interp(self._tide_display, [0.0, 1.0],
                                [self._beach_top, self._sea_top_min]))

        # Water body (simple vertical gradient deep -> shallow).
        deep = np.array(config.COL_DEEP_SEA, dtype=float)
        shallow = np.array(config.COL_SHALLOW, dtype=float)
        band = max(1, self.h - sea_top)
        for i in range(0, band, 4):  # step 4px for speed
            t = i / band
            color = tuple(int(c) for c in (deep * (1 - t) + shallow * t))
            y = sea_top + i
            cv2.line(frame, (0, y), (self.w, y), color, 4)

        # Foam line on the surface; pulses while charging.
        foam_th = 3 + int(4 * charge_fraction) if state in (
            TideState.CHARGING, TideState.CHARGED) else 2
        cv2.line(frame, (0, sea_top), (self.w, sea_top), config.COL_FOAM, foam_th)

    # ------------------------------------------------------------------
    # BEACH
    # ------------------------------------------------------------------
    def _draw_beach(self, frame, session):
        # Sand strip at the bottom.
        cv2.rectangle(frame, (0, self._beach_top), (self.w, self.h),
                      config.COL_SAND, -1)
        cv2.line(frame, (0, self._beach_top), (self.w, self._beach_top),
                 config.COL_SHORE_SUNSET, 2)

        # Darkness patches across the shore; cleared ones reveal sand/runes.
        total = max(1, session.wave_target)
        cleared = session.patches_cleared
        gap = 14
        pw = (self.w - gap * (total + 1)) // total
        py = self._beach_top + 22
        ph = self.h - py - 20
        for i in range(total):
            x = gap + i * (pw + gap)
            if i < cleared:
                # revealed: a rune marker on clean sand
                cv2.rectangle(frame, (x, py), (x + pw, py + ph),
                              config.COL_SAND, -1)
                cx, cy = x + pw // 2, py + ph // 2
                cv2.circle(frame, (cx, cy), min(pw, ph) // 4,
                           config.COL_RUNE, 2)
            else:
                cv2.rectangle(frame, (x, py), (x + pw, py + ph),
                              config.COL_DARKNESS, -1)
                cv2.rectangle(frame, (x, py), (x + pw, py + ph),
                              config.COL_DARKNESS_MURKY, 1)

    # ------------------------------------------------------------------
    # HUD
    # ------------------------------------------------------------------
    def _draw_hud(self, frame, avg_angle, left_angle, right_angle,
                  symmetry_pct, session, last_score):
        x0, y0, x1, y1 = 10, 10, 320, 250
        cv2.rectangle(frame, (x0, y0), (x1, y1), config.COL_HUD_BG, -1)
        cv2.rectangle(frame, (x0, y0), (x1, y1), config.COL_HUD_ACCENT, 2)

        def txt(s, y, color=config.COL_TEXT, scale=0.5, th=1,
                font=cv2.FONT_HERSHEY_DUPLEX):
            cv2.putText(frame, s, (22, y), font, scale, color, th)

        txt("TIDE CALLER", 40, config.COL_HUD_ACCENT, 0.8, 2)
        txt(f"ROM (avg): {int(avg_angle)}", 72)
        txt(f"L: {int(left_angle)}   R: {int(right_angle)}", 94)
        txt(f"SYMMETRY: {int(symmetry_pct)}%", 116)
        txt(f"WAVES: {session.waves_done} / {session.wave_target}", 144,
            config.COL_FOAM)
        txt(f"BEST: {session.best_score}", 166)

        if last_score is not None:
            txt(f"LAST: {last_score.total}  {last_score.grade}", 192,
                last_score.color)

        # session progress bar
        bx0, bx1, by = 22, x1 - 12, 222
        cv2.rectangle(frame, (bx0, by), (bx1, by + 12), (60, 60, 60), -1)
        fill = int((bx1 - bx0) * session.progress_fraction)
        cv2.rectangle(frame, (bx0, by), (bx0 + fill, by + 12),
                      config.COL_HUD_ACCENT, -1)

    # ------------------------------------------------------------------
    # PROMPT
    # ------------------------------------------------------------------
    def _draw_prompt(self, frame, state, last_score):
        # During the scored pause, show the grade big and centered.
        if state == TideState.WAVE_SCORED and last_score is not None:
            msg, color = f"{last_score.grade}  ({last_score.total})", last_score.color
        else:
            msg, color = _PROMPTS.get(state, ("", config.COL_TEXT))
        if not msg:
            return
        (tw, _), _ = cv2.getTextSize(msg, cv2.FONT_HERSHEY_DUPLEX, 1.0, 2)
        x = (self.w - tw) // 2
        y = self._sea_top_min - 30
        cv2.putText(frame, msg, (x, y), cv2.FONT_HERSHEY_DUPLEX, 1.0, color, 2)
