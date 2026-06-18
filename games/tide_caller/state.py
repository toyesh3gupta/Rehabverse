"""Game phase definitions and the state machine.

Defines TideState (CALIBRATING, IDLE_LOW_TIDE, RISING, CHARGING, CHARGED,
CRASHING, WASHING, WAVE_SCORED, PAUSED, SESSION_COMPLETE) and legal transitions.
No rendering, no math - pure state logic and timers.
"""
