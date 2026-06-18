"""Session-level and campaign-level progression for Tide Caller.

SessionArc  - one play session: counts quality waves, clears beach patches,
              decides when the session ends.
CampaignArc - the multi-session arc: chapters/zones, and progressive overload
              of the target ROM across sessions.

This module is pure in-memory logic. Persistence (SQLite/JSON) is a future
concern: CampaignArc is designed so its state can be serialized to/from a
dict, but loading/saving is left to a future storage layer.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from . import config
from .scoring import WaveScore


# =============================================================
# CHAPTERS / ZONES (the multi-session storyline)
# =============================================================
@dataclass
class Chapter:
    """One coastal zone the patient restores over several sessions."""

    key: str
    name: str
    story: str
    waves_to_clear: int  # cumulative successful waves to finish this chapter


# Ordered campaign. Story/zone data will eventually live in assets/data/*.json
# so a clinician or designer can retune the arc without touching code; this
# in-code list is the default fallback.
CHAPTERS: list[Chapter] = [
    Chapter("shallows", "The Shallows",
            "The first tides return to a forgotten coast.", 30),
    Chapter("tide_pools", "Tide Pools",
            "Sea creatures stir awake in the cleared pools.", 40),
    Chapter("reef", "The Reef",
            "Color floods back as the coral revives.", 50),
    Chapter("market", "Sunken Market",
            "Artifacts of a lost civilization surface.", 60),
    Chapter("lighthouse", "The Lighthouse",
            "Relight the beacon and guide the ships home.", 70),
    Chapter("the_deep", "The Deep",
            "Confront the source of the darkness below.", 80),
    Chapter("dawn_coast", "Dawn Coast",
            "The coastline is whole again. Dawn breaks.", 90),
]


# =============================================================
# SESSION ARC (one play session)
# =============================================================
@dataclass
class SessionArc:
    """Tracks progress within a single session.

    A wave that grades above RIPPLE clears a beach patch cleanly; a RIPPLE
    clears it 'murky' (revealed but dim) - progress either way, never a dead
    end. Session ends on the wave target OR the soft time cap.
    """

    target_rom: float
    wave_target: int = config.WAVE_TARGET
    time_cap: float = config.SESSION_TIME_CAP_SECONDS

    waves_done: int = 0
    clean_clears: int = 0
    murky_clears: int = 0
    best_score: int = 0
    session_max_rom: float = 0.0
    scores: list[WaveScore] = field(default_factory=list)

    _start_time: float = field(default_factory=time.time)

    def register_wave(self, score: WaveScore) -> None:
        """Record a completed wave and update beach/clear counters."""
        self.scores.append(score)
        self.waves_done += 1
        self.best_score = max(self.best_score, score.total)
        self.session_max_rom = max(self.session_max_rom, score.peak_angle)
        if score.grade == "RIPPLE":
            self.murky_clears += 1
        else:
            self.clean_clears += 1

    def elapsed(self, now: float | None = None) -> float:
        return (now or time.time()) - self._start_time

    @property
    def patches_cleared(self) -> int:
        """Beach clearing is derived from waves, not tracked separately."""
        return self.waves_done

    @property
    def progress_fraction(self) -> float:
        """0-1 toward the session's wave target (for the HUD bar)."""
        if self.wave_target <= 0:
            return 1.0
        return min(1.0, self.waves_done / self.wave_target)

    def is_complete(self, now: float | None = None) -> bool:
        """Hybrid end condition: wave target reached OR soft time cap."""
        if self.waves_done >= self.wave_target:
            return True
        if self.elapsed(now) >= self.time_cap:
            return True
        return False


# =============================================================
# CAMPAIGN ARC (across sessions)
# =============================================================
@dataclass
class CampaignArc:
    """Persistent-ish state spanning many sessions.

    ``recorded_max_rom`` is the patient's best achieved ROM so far and drives
    progressive overload. ``total_clears`` advances the chapter pointer.
    Serialize via to_dict()/from_dict() once a storage layer exists.
    """

    recorded_max_rom: float = config.WAVE_MIN_ANGLE
    total_clears: int = 0
    sessions_played: int = 0
    chapter_index: int = 0

    # ----- progressive overload -----
    def next_session_target(self, last_session: SessionArc | None = None) -> float:
        """Compute the target ROM for the upcoming session.

        Baseline is a fraction of the recorded max (so the patient is asked
        to work near, not beyond, proven range). The target nudges up only
        after a *good* session, and is hard-capped at the clinical ceiling.
        A poor/short session holds the target rather than punishing it.
        """
        base = self.recorded_max_rom * config.OVERLOAD_TARGET_FACTOR
        if last_session and last_session.best_score >= config.GRADE_BREAKER_MAX:
            base += config.OVERLOAD_STEP_DEG
        return float(min(base, config.MAX_SAFE_ROM_DEG))

    # ----- end-of-session bookkeeping -----
    def finish_session(self, session: SessionArc) -> None:
        """Fold a finished session's results into the campaign."""
        self.sessions_played += 1
        self.total_clears += session.patches_cleared
        self.recorded_max_rom = max(self.recorded_max_rom, session.session_max_rom)
        self._advance_chapter()

    def _advance_chapter(self) -> None:
        """Unlock the next chapter once enough cumulative waves are cleared.

        Gated on cumulative clears (effort), not score, so a struggling
        patient is never locked out of the storyline.
        """
        while (self.chapter_index < len(CHAPTERS) - 1
               and self.total_clears >= CHAPTERS[self.chapter_index].waves_to_clear):
            self.chapter_index += 1

    @property
    def current_chapter(self) -> Chapter:
        return CHAPTERS[min(self.chapter_index, len(CHAPTERS) - 1)]

    # ----- (future) persistence hooks -----
    def to_dict(self) -> dict:
        return {
            "recorded_max_rom": self.recorded_max_rom,
            "total_clears": self.total_clears,
            "sessions_played": self.sessions_played,
            "chapter_index": self.chapter_index,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CampaignArc":
        return cls(
            recorded_max_rom=data.get("recorded_max_rom", config.WAVE_MIN_ANGLE),
            total_clears=data.get("total_clears", 0),
            sessions_played=data.get("sessions_played", 0),
            chapter_index=data.get("chapter_index", 0),
        )
