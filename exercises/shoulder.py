import cv2
import mediapipe as mp
import numpy as np
import time
import random

mp_pose = mp.solutions.pose


# ---------------------------
# ANGLE CALCULATION
# ---------------------------
def calculate_angle(a, b, c):
    a = np.array(a)
    b = np.array(b)
    c = np.array(c)

    ba = a - b
    bc = c - b

    cosine = np.dot(ba, bc) / (
        np.linalg.norm(ba) * np.linalg.norm(bc)
    )

    cosine = np.clip(cosine, -1.0, 1.0)

    return np.degrees(np.arccos(cosine))


# ---------------------------
# PHOENIX
# ---------------------------
def draw_phoenix(frame, x, y, spread):

    body_radius = 20

    cv2.circle(frame, (x, y), body_radius,
               (0, 165, 255), -1)

    cv2.circle(frame, (x, y - 30), 10,
               (0, 215, 255), -1)

    wing_length = 40 + int(spread * 1.5)

    left_tip = (
        x - wing_length,
        y - int(spread * 0.4)
    )

    right_tip = (
        x + wing_length,
        y - int(spread * 0.4)
    )

    cv2.line(frame, (x, y), left_tip,
             (255, 100, 0), 8)

    cv2.line(frame, (x, y), right_tip,
             (255, 100, 0), 8)

    cv2.circle(frame, left_tip, 8,
               (0, 255, 255), -1)

    cv2.circle(frame, right_tip, 8,
               (0, 255, 255), -1)

# ANIMATED CLOUDS
clouds = [
    [700, 100],
    [900, 200],
    [1200, 150]
]

def draw_cloud(frame, x, y):

    cv2.circle(frame, (x, y), 20, (255,255,255), -1)
    cv2.circle(frame, (x+20, y), 25, (255,255,255), -1)
    cv2.circle(frame, (x+40, y), 20, (255,255,255), -1)
# ---------------------------
# GAME VARIABLES
# ---------------------------
score = 0
combo = 0
grade_text = ""
grade_timer = 0
successful_reps = 0
max_angle = 0

ring_angle = random.choice(
    [30, 45, 60, 75, 90]
)

hold_start = None

phoenix_progress = 0

cap = cv2.VideoCapture(0)

with mp_pose.Pose(
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5) as pose:

    while True:

        success, frame = cap.read()

        if not success:
            break

        frame = cv2.flip(frame, 1)

        h, w, _ = frame.shape

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        results = pose.process(rgb)

        current_angle = 0
        
        for cloud in clouds:

            cloud[0] -= 2

            if cloud[0] < -100:
                cloud[0] = 1300

            draw_cloud(frame, cloud[0], cloud[1])

        # Sky background
        frame[:] = (255, 230, 180)

        if results.pose_landmarks:

            lm = results.pose_landmarks.landmark

            shoulder = [
                lm[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].x,
                lm[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y
            ]

            elbow = [
                lm[mp_pose.PoseLandmark.RIGHT_ELBOW.value].x,
                lm[mp_pose.PoseLandmark.RIGHT_ELBOW.value].y
            ]

            hip = [
                lm[mp_pose.PoseLandmark.RIGHT_HIP.value].x,
                lm[mp_pose.PoseLandmark.RIGHT_HIP.value].y
            ]

            raw_angle = calculate_angle(
                elbow,
                shoulder,
                hip
            )

            current_angle = abs(180 - raw_angle)

            current_angle = max(
                0,
                min(current_angle, 120)
            )

            wing_spread = int(
                current_angle / 120 * 100
            )

            # -----------------
            # PHOENIX POSITION
            # -----------------

            phoenix_x = 250 + phoenix_progress
            phoenix_y = 350

            def draw_phoenix(frame, x, y, spread):

                # Body
                cv2.circle(frame, (x, y), 20, (0, 165, 255), -1)

                # Head
                cv2.circle(frame, (x, y - 30), 10, (0, 220, 255), -1)

                wing_length = 60 + int(spread * 1.5)
                wing_height = 20 + int(spread * 0.8)

                left_wing = np.array([
                    [x, y],
                    [x - wing_length, y - wing_height],
                    [x - wing_length + 30, y + 10]
                ], np.int32)

                right_wing = np.array([
                    [x, y],
                    [x + wing_length, y - wing_height],
                    [x + wing_length - 30, y + 10]
                ], np.int32)

                cv2.fillPoly(frame, [left_wing], (0, 140, 255))
                cv2.fillPoly(frame, [right_wing], (0, 140, 255))

                # Tail
                tail = np.array([
                    [x, y + 15],
                    [x - 15, y + 50],
                    [x + 15, y + 50]
                ], np.int32)

                cv2.fillPoly(frame, [tail], (0, 100, 255))  

    

            # -----------------
            # SKY RING
            # -----------------

            ring_x = 650
            ring_y = 220

            target_hit = (
                abs(current_angle - ring_angle)
                <= 5
            )

            ring_color = (
                (0, 255, 0)
                if target_hit
                else
                (255, 255, 255)
            )

            cv2.circle(
                frame,
                (ring_x, ring_y),
                40,
                ring_color,
                5
            )

            # -----------------
            # HOLD LOGIC
            # -----------------

            if target_hit:

                if hold_start is None:
                    hold_start = time.time()

                elapsed = (
                    time.time()
                    - hold_start
                )

                cv2.putText(
                    frame,
                    f"HOLD: {elapsed:.1f}/2.0",
                    (500, 120),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 255, 0),
                    2
                )

                if elapsed >= 2:

                    difference = abs(current_angle - ring_angle)

                    if difference <= 2:
                        points = 150
                        grade_text = "PERFECT"

                    elif difference <= 5:
                        points = 100
                        grade_text = "GOOD"

                    else:
                        points = 50
                        grade_text = "OK"

                    score += points

                    combo += 1

                    successful_reps += 1

                    phoenix_progress += 40

                    grade_timer = time.time()

                    ring_angle = random.choice(
                        [30, 45, 60, 75, 90]
                    )

                    hold_start = None

            else:

                hold_start = None

            if time.time() - grade_timer < 1.5:

                cv2.putText(
                    frame,
                    grade_text,
                    (500, 300),
                    cv2.FONT_HERSHEY_DUPLEX,
                    1.5,
                    (0, 255, 255),
                    3
                )
            
            # -----------------
            # HUD
            # -----------------

            cv2.putText(
                frame,
                f"ANGLE: {int(current_angle)}",
                (20, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 0, 0),
                2
            )

            cv2.putText(
                frame,
                f"TARGET: {ring_angle}",
                (20, 90),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 0, 0),
                2
            )

            cv2.putText(
                frame,
                f"SCORE: {score}",
                (20, 130),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 0, 0),
                2
            )

            cv2.putText(
                frame,
                f"COMBO: x{combo}",
                (20, 170),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 0, 0),
                2
            )

        cv2.imshow(
            "Phoenix Ascend",
            frame
        )

        if cv2.waitKey(1) & 0xFF == 27:
            break

cap.release()
cv2.destroyAllWindows()