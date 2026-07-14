"""
Phoenix Ascend - main entry point.

Controls:
  q  - quit and save session
  r  - reset current session (score/level reset) without restarting the app

Setup:
  pip install -r requirements.txt
  python main.py
"""
import sys
import platform
import cv2
import time
import config
from pose_tracker import PoseTracker
from game_engine import GameEngine
from database import SessionLogger
import renderer
from audio import AudioManager

def main():
    backend = cv2.CAP_DSHOW if platform.system() == "Windows" else cv2.CAP_ANY
    cap = cv2.VideoCapture(config.CAMERA_INDEX, backend)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)

    if not cap.isOpened():
        print("ERROR: Could not open webcam. Check CAMERA_INDEX in config.py.")
        sys.exit(1)

    tracker = PoseTracker()

    # --- Start screen: let the player get positioned before the session begins ---
    while True:
        ok, frame = cap.read()
        if not ok:
            print("WARNING: Failed to read frame from webcam.")
            cap.release()
            tracker.close()
            return
        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]
        renderer.apply_vignette(frame)
        renderer.apply_color_grade(frame)
        renderer.draw_embers(frame, w, h)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        landmarks = tracker.process(rgb)
        ready = tracker.best_arm() is not None
        renderer.draw_skeleton(frame, landmarks)
        renderer.draw_start_screen(frame, ready)
        cv2.imshow("Phoenix Ascend", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            cap.release()
            cv2.destroyAllWindows()
            tracker.close()
            return
        if key == ord(' ') and ready:
            break

    audio = AudioManager()
    audio.start_music()
    engine = GameEngine()
    logger = SessionLogger()
    logger.start_session()
    max_rom_angle = 0.0

    print("Phoenix Ascend running. Press 'q' to quit, 'r' to reset session.")
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("WARNING: Failed to read frame from webcam.")
                break

            frame = cv2.flip(frame, 1)  # mirror for natural movement
            h, w = frame.shape[:2]
            renderer.apply_vignette(frame)
            renderer.apply_color_grade(frame)
            renderer.draw_embers(frame, w, h)            
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            landmarks = tracker.process(rgb)

            # Faint skeleton overlay - useful while calibrating camera position
            renderer.draw_skeleton(frame, landmarks)
            renderer.draw_arm_wings(frame, landmarks, w, h)

            best = tracker.best_arm()
            angle = best.angle if best else 0.0
            visible = best is not None
            max_rom_angle = max(max_rom_angle, angle)

            engine.update(angle, visible)
            for sound_key in engine.drain_pending_sounds(): audio.play(sound_key)
            snapshot = engine.snapshot()

            renderer.draw_target_orb(frame, snapshot["target"], snapshot["phase"], snapshot["stability_progress"], w, h)

            phoenix_x = w // 2
            phoenix_y = renderer.altitude_to_y(angle, h)
            renderer.draw_phoenix(
                frame, phoenix_x, phoenix_y,
                tracker.left.angle if tracker.left.visible else 0,
                tracker.right.angle if tracker.right.visible else 0,
                snapshot["feedback_color"],
            )
            renderer.draw_hud(frame, snapshot)

            cv2.imshow("Phoenix Ascend", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('r'):
                engine = GameEngine()
                max_rom_angle = 0.0

        # --- End screen: show session summary until a key is pressed ---
        snapshot = engine.snapshot()
        end_start = time.time()
        while time.time() - end_start < 15:  # auto-exit after 15s if no key pressed
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)
            renderer.draw_end_screen(frame, snapshot, max_rom_angle)
            cv2.imshow("Phoenix Ascend", frame)
            key = cv2.waitKey(1) & 0xFF
            if key != 255:
                break

    finally:
        logger.end_session(engine.snapshot(), max_rom_angle)
        logger.close()
        tracker.close()
        audio.close()
        cap.release()
        cv2.destroyAllWindows()
        print(f"Session saved. Final score: {engine.score}, Max ROM: {max_rom_angle:.1f} deg")


if __name__ == "__main__":
    main()
