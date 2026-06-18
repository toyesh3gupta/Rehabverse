"""Game phase definitions and the state machine for Tide Caller.

Pure state logic + timers. No rendering, no cv2, no biomechanics math.
The machine consumes a small immutable snapshot of the current frame
(smoothed bilateral angle + derived flags) and decides the next phase.

Gentle-ripple design:
  A rise that never reaches WAVE_MIN_ANGLE still produces a wave (a RIPPLE)
  on the way down, instead of aborting. Only a rise that never leaves the
  rest band returns to IDLE_LOW_TIDE without forming anything. Failure
  should never feel like "nothing happened" - this game targets pain and
  anxiety patients.

The state machine does NOT compute the score. It records the phase
boundaries (frame buffers / timestamps) that scoring.py later consumes.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum, auto

from . import config


class TideState(Enum):
    """All phases of a Tide Caller session."""

    CALIBRATING = auto()      # finding the patient / neutral stance
    IDLE_LOW_TIDE = auto()    # arms at side, waiting to begin a wave
    RISING = auto()           # concentric: raising both arms, tide rising
    CHARGING = auto()         # holding near peak, wave swelling
    CHARGED = auto()          # hold complete, wave fully formed
    CRASHING = auto()         # eccentric: lowering arms, wave crashing
    WASHING = auto()          # foam sweeps the beach, clears a patch
    WAVE_SCORED = auto()      # score/grade shown briefly
    PAUSED = auto()           # manual pause / patient stepped away
    SESSION_COMPLETE = auto() # target met or time cap reached


@dataclass
class FrameInput:
    """Immutable per-frame snapshot handed to the state machine.

    Angles are smoothed shoulder-abduction values in degrees. ``avg_angle``
    is the mean of left and right; the raw sides are kept for symmetry and
    so a side that drops out (low visibility) can be handled upstream.
    """

    pose_visible: bool
    left_angle: float
    right_angle: float
    avg_angle: float
    now: float  # time.time() captured once per frame


@dataclass
class WaveRecord:
    """Buffers captured across one wave, consumed by scoring.py.

    Each list collects the smoothed avg angle during that phase so metrics
    (jerk, stability, symmetry) can be computed without re-tracking state.
    """

    rising_angles: list[float] = field(default_factory=list)
    rising_left: list[float] = field(default_factory=list)
    rising_right: list[float] = field(default_factory=list)
    hold_angles: list[float] = field(default_factory=list)
    crashing_angles: list[float] = field(default_factory=list)
    crashing_left: list[float] = field(default_factory=list)
    crashing_right: list[float] = field(default_factory=list)
    peak_angle: float = 0.0
    hold_duration: float = 0.0

    def reset(self) -> None:
        self.__init__()


class TideStateMachine:
    """Drives transitions between TideStates from per-frame input.

    Usage (per frame):
        machine.update(frame_input)
        if machine.wave_ready:        # a wave just finished crashing
            record = machine.take_wave_record()
            score = scorer.score(record)

    Pause/resume preserve elapsed time using a total_pause_time accumulator,
    mirroring the proven approach in the SLR engine.
    """

    def __init__(self) -> None:
        self.state: TideState = TideState.CALIBRATING
        self._prev_state: TideState = TideState.CALIBRATING
        self.record = WaveRecord()

        # peak tracking within the current rise
        self._rise_peak: float = 0.0
        # hold/charge timing
        self._hold_start: float | None = None
        self._charged: bool = False
        # washing animation gate (set by renderer when crash anim done)
        self._wash_until: float = 0.0
        # scored display gate
        self._scored_until: float = 0.0

        # pause accounting
        self._is_paused: bool = False
        self._pause_start: float = 0.0
        self.total_pause_time: float = 0.0

        # signals for the outer loop
        self.wave_ready: bool = False  # True the frame a wave completes

    # ------------------------------------------------------------------
    # PAUSE / RESUME
    # ------------------------------------------------------------------
    def pause(self, now: float) -> None:
        if not self._is_paused:
            self._is_paused = True
            self._pause_start = now
            self._prev_state = self.state
            self.state = TideState.PAUSED

    def resume(self, now: float) -> None:
        if self._is_paused:
            self._is_paused = False
            self.total_pause_time += now - self._pause_start
            self.state = self._prev_state

    @property
    def is_paused(self) -> bool:
        return self._is_paused

    # ------------------------------------------------------------------
    # MAIN UPDATE
    # ------------------------------------------------------------------
    def update(self, f: FrameInput) -> None:
        """Advance the state machine by one frame."""
        self.wave_ready = False
        if self._is_paused:
            return

        handler = {
            TideState.CALIBRATING: self._calibrating,
            TideState.IDLE_LOW_TIDE: self._idle,
            TideState.RISING: self._rising,
            TideState.CHARGING: self._charging,
            TideState.CHARGED: self._charged,
            TideState.CRASHING: self._crashing,
            TideState.WASHING: self._washing,
            TideState.WAVE_SCORED: self._wave_scored,
            TideState.SESSION_COMPLETE: lambda f: None,
        }.get(self.state)
        if handler:
            handler(f)

    # ------------------------------------------------------------------
    # PER-STATE HANDLERS
    # ------------------------------------------------------------------
    def _calibrating(self, f: FrameInput) -> None:
        # Wait for a stable pose with arms roughly at rest.
        if f.pose_visible and f.avg_angle <= config.REST_ANGLE + config.PEAK_BAND_DEG:
            self.state = TideState.IDLE_LOW_TIDE

    def _idle(self, f: FrameInput) -> None:
        if not f.pose_visible:
            return
        if f.avg_angle >= config.RISE_UP:
            # begin a fresh wave
            self.record.reset()
            self._rise_peak = f.avg_angle
            self._hold_start = None
            self._charged = False
            self.state = TideState.RISING

    def _rising(self, f: FrameInput) -> None:
        self.record.rising_angles.append(f.avg_angle)
        self.record.rising_left.append(f.left_angle)
        self.record.rising_right.append(f.right_angle)
        self._rise_peak = max(self._rise_peak, f.avg_angle)

        # Reached the top of the rise and started to settle -> charging.
        # "Settling" = current angle within PEAK_BAND of the rise peak while
        # no longer climbing meaningfully.
        if f.avg_angle >= self._rise_peak - config.PEAK_BAND_DEG and \
                f.avg_angle >= config.RISE_UP:
            self._hold_start = f.now
            self.state = TideState.CHARGING
            return

        # Dropped back below the rest band without ever really rising:
        # nothing forms, return to idle. (The only "no wave" path.)
        if f.avg_angle < config.RISE_DOWN and self._rise_peak < config.RISE_UP:
            self.state = TideState.IDLE_LOW_TIDE

    def _charging(self, f: FrameInput) -> None:
        self.record.hold_angles.append(f.avg_angle)
        self._rise_peak = max(self._rise_peak, f.avg_angle)

        # If the patient leaves the peak band (begins lowering) before the
        # hold completes, the wave still releases - just less charged.
        if f.avg_angle < self._rise_peak - config.PEAK_BAND_DEG:
            self._finalize_peak(f)
            self.state = TideState.CRASHING
            return

        held = f.now - (self._hold_start or f.now)
        if held >= config.HOLD_CHARGE_SECONDS:
            self._charged = True
            self.state = TideState.CHARGED

    def _charged(self, f: FrameInput) -> None:
        self.record.hold_angles.append(f.avg_angle)
        self._rise_peak = max(self._rise_peak, f.avg_angle)
        # Wait for the patient to begin the controlled lowering.
        if f.avg_angle < self._rise_peak - config.PEAK_BAND_DEG:
            self._finalize_peak(f)
            self.state = TideState.CRASHING

    def _crashing(self, f: FrameInput) -> None:
        self.record.crashing_angles.append(f.avg_angle)
        self.record.crashing_left.append(f.left_angle)
        self.record.crashing_right.append(f.right_angle)
        # Arms back near rest -> the wave hits the beach.
        if f.avg_angle <= config.RISE_DOWN:
            self._wash_until = f.now + 0.8  # crash/wash animation window
            self.state = TideState.WASHING

    def _washing(self, f: FrameInput) -> None:
        if f.now >= self._wash_until:
            self.wave_ready = True  # outer loop pulls the record & scores it
            self._scored_until = f.now + 1.5
            self.state = TideState.WAVE_SCORED

    def _wave_scored(self, f: FrameInput) -> None:
        if f.now >= self._scored_until:
            self.state = TideState.IDLE_LOW_TIDE

    # ------------------------------------------------------------------
    # HELPERS
    # ------------------------------------------------------------------
    def _finalize_peak(self, f: FrameInput) -> None:
        """Stamp peak ROM and hold duration onto the current wave record."""
        self.record.peak_angle = self._rise_peak
        if self._hold_start is not None:
            self.record.hold_duration = max(0.0, f.now - self._hold_start)

    def take_wave_record(self) -> WaveRecord:
        """Return the completed wave record; caller owns it from here."""
        return self.record

    def complete_session(self) -> None:
        self.state = TideState.SESSION_COMPLETE
