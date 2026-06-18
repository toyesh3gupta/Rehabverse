"""Tide Caller entry point.

Game loop: webcam capture -> bilateral pose detection -> smoothed angles ->
state machine -> per-wave scoring -> progression -> render -> audio.

Run from the repo root with:
    python -m games.tide_caller.main

Controls:
    p   pause       r   resume       Esc   quit

Bilateral tracking: both arms are measured as the hip-shoulder-elbow angle
(shoulder abduction). Each side is smoothed with its own moving average
(the proven 10-frame window from the SLR engine); the state machine works on
the average of the two, while symmetry compares them.
"""

from __future__ import annotations

import time
from collections import deque

import cv2
import mediapipe as mp
import numpy as np

from . import config
from .audio import AudioManager
from .progression import CampaignArc, SessionArc
from .renderer import TideRenderer
from .scoring import WaveScorer
from .state import FrameInput, TideState, TideStateMachine

mp_pose = mp.solutions.pose


def _angle(a, b, c) -> float:
    """Angle at b formed by points a-b-c, in degrees.

    Same cosine/clip/arccos convention proven in the SLR engine; lives here
    for now and will move to the shared core/ layer later.
    """
    a, b, c = np.array(a), np.array(b), np.array(c)
    ba, bc = a - b, c - b
    cosine = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-8)
    return float(np.degrees(np.arccos(np.clip(cosine, -1.0, 1.0))))


def _abduction(landmarks, side: str) -> float | None:
    """Shoulder-abduction angle for one side (hip-shoulder-elbow).

    Returns None if the required landmarks aren't confidently visible.
    """
    L = mp_pose.PoseLandmark
    idx = {
        "left": (L.LEFT_HIP, L.LEFT_SHOULDER, L.LEFT_ELBOW),
        "right": (L.RIGHT_HIP, L.RIGHT_SHOULDER, L.RIGHT_ELBOW),
    }[side]
    pts = [landmarks[i.value] for i in idx]
    if any(p.visibility < 0.5 for p in pts):
        return None
    hip, shoulder, elbow = ([p.x, p.y] for p in pts)
    return _angle(hip, shoulder, elbow)


def main() -> None:
    pose = mp_pose.Pose(
        min_detection_confidence=config.MIN_DETECTION_CONFIDENCE,
        min_tracking_confidence=config.MIN_TRACKING_CONFIDENCE,
    )

    audio = AudioManager()
    if audio.missing_files:
        print("[tide_caller] running without these audio files (optional):")
        for f in audio.missing_files:
            print("   -", f)

    campaign = CampaignArc()
    target_rom = campaign.next_session_target()
    session = SessionArc(target_rom=target_rom)
    scorer = WaveScorer(session_target_rom=target_rom)
    machine = TideStateMachine()
    renderer = TideRenderer()

    left_hist: deque[float] = deque(maxlen=config.ROM_HISTORY_LEN)
    right_hist: deque[float] = deque(maxlen=config.ROM_HISTORY_LEN)

    last_score = None
    prev_state = machine.state

    cap = cv2.VideoCapture(config.CAMERA_INDEX, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
    cv2.namedWindow(config.WINDOW_NAME, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(config.WINDOW_NAME, config.FRAME_WIDTH, config.FRAME_HEIGHT)

    try:
        while cap.isOpened():
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.resize(frame, (config.FRAME_WIDTH, config.FRAME_HEIGHT))
            frame = cv2.flip(frame, 1)
            now = time.time()

            # --- pose / bilateral angles ---
            pose_visible = False
            left_angle = right_angle = avg_angle = 0.0
            if not machine.is_paused:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = pose.process(rgb)
                if results.pose_landmarks:
                    lm = results.pose_landmarks.landmark
                    la = _abduction(lm, "left")
                    ra = _abduction(lm, "right")
                    if la is not None:
                        left_hist.append(la)
                    if ra is not None:
                        right_hist.append(ra)
                    if left_hist and right_hist:
                        pose_visible = True
                        left_angle = sum(left_hist) / len(left_hist)
                        right_angle = sum(right_hist) / len(right_hist)
                        avg_angle = (left_angle + right_angle) / 2.0

            # --- advance state machine ---
            machine.update(FrameInput(
                pose_visible=pose_visible,
                left_angle=left_angle,
                right_angle=right_angle,
                avg_angle=avg_angle,
                now=now,
            ))

            # --- audio cues on state entry ---
            if machine.state != prev_state:
                if machine.state == TideState.RISING:
                    audio.play("rise")
                elif machine.state == TideState.CHARGING:
                    audio.play("charge")
                elif machine.state == TideState.CHARGED:
                    audio.play("charged")
                elif machine.state == TideState.WASHING:
                    audio.play("crash")
                prev_state = machine.state

            # --- a wave just completed: score it ---
            if machine.wave_ready:
                last_score = scorer.score(machine.take_wave_record())
                session.register_wave(last_score)
                audio.play_for_grade(last_score.grade)
                audio.play("reveal")
                if session.is_complete(now):
                    campaign.finish_session(session)
                    machine.complete_session()
                    audio.play("session_complete")

            # --- charge fraction for the renderer (foam pulse) ---
            charge_fraction = 0.0
            if machine.state in (TideState.CHARGING, TideState.CHARGED):
                rec = machine.record
                if rec.hold_angles:
                    held = now - (machine._hold_start or now)
                    charge_fraction = min(1.0, held / config.HOLD_CHARGE_SECONDS)

            # --- symmetry % for HUD ---
            delta = abs(left_angle - right_angle)
            symmetry_pct = max(0.0, 1.0 - delta / config.SYMMETRY_TOLERANCE_DEG) * 100

            # --- render ---
            renderer.render(
                frame,
                state=machine.state,
                avg_angle=avg_angle,
                left_angle=left_angle,
                right_angle=right_angle,
                symmetry_pct=symmetry_pct,
                session=session,
                last_score=last_score,
                charge_fraction=charge_fraction,
            )
            cv2.imshow(config.WINDOW_NAME, frame)

            # --- input ---
            key = cv2.waitKey(1) & 0xFF
            if key == ord("p"):
                machine.pause(now)
                audio.play("pause")
                audio.pause_ambience()
            elif key == ord("r"):
                machine.resume(time.time())
                audio.play("resume")
                audio.resume_ambience()
            elif key == 27:  # Esc
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
        audio.stop()


if __name__ == "__main__":
    main()
