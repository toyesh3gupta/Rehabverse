import cv2
import mediapipe as mp
import numpy as np
import time

mp_pose = mp.solutions.pose
pose = mp_pose.Pose(
    static_image_mode=False,
    model_complexity=0,
    smooth_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

cv2.namedWindow(
    "Shoulder Abduction Test",
    cv2.WND_PROP_FULLSCREEN
)

cv2.setWindowProperty(
    "Shoulder Abduction Test",
    cv2.WND_PROP_FULLSCREEN,
    cv2.WINDOW_FULLSCREEN
)

# Colors
JOINT_COLOR = (255,215,0)
BONE_COLOR = (0,180,255)
TEXT_COLOR = (255,255,255)

while True:

    ret, frame = cap.read()

    if not ret:
        break

    frame = cv2.flip(frame, 1)
    overlay = frame.copy()

    wing_pulse = int(
    12 * np.sin(time.time() * 4)
    ) 
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    results = pose.process(rgb)

    h, w, _ = frame.shape

    if results.pose_landmarks:

        lm = results.pose_landmarks.landmark

        # RIGHT SIDE
        rs = lm[mp_pose.PoseLandmark.RIGHT_SHOULDER]
        re = lm[mp_pose.PoseLandmark.RIGHT_ELBOW]
        rw = lm[mp_pose.PoseLandmark.RIGHT_WRIST]
        rh = lm[mp_pose.PoseLandmark.RIGHT_HIP]

        # LEFT SIDE
        ls = lm[mp_pose.PoseLandmark.LEFT_SHOULDER]
        le = lm[mp_pose.PoseLandmark.LEFT_ELBOW]
        lw = lm[mp_pose.PoseLandmark.LEFT_WRIST]
        lh = lm[mp_pose.PoseLandmark.LEFT_HIP]
        

        def calculate_angle(a, b, c):

            a = np.array(a)
            b = np.array(b)
            c = np.array(c)

            radians = (
                np.arctan2(c[1]-b[1], c[0]-b[0])
                -
                np.arctan2(a[1]-b[1], a[0]-b[0])
            )

            angle = np.abs(
                radians * 180.0 / np.pi
            )

            if angle > 180:
                angle = 360 - angle

            return angle
        
        def pt(landmark):
            return (
                int(landmark.x * w),
                int(landmark.y * h)
            )

        rs_pt = pt(rs)
        re_pt = pt(re)
        rw_pt = pt(rw)
        rh_pt = pt(rh)

        ls_pt = pt(ls)
        le_pt = pt(le)
        lw_pt = pt(lw)
        lh_pt = pt(lh)
        
        right_angle = calculate_angle(
            rh_pt,
            rs_pt,
            re_pt
        )

        left_angle = calculate_angle(
            lh_pt,
            ls_pt,
            le_pt
        )
        wing_scale = max(
            0.2,
            min(right_angle / 100.0, 1.4)
        )
        
        cv2.putText(
            frame,
            f"Angle: {int(right_angle)}",
            (50,100),
            cv2.FONT_HERSHEY_DUPLEX,
            1,
            (0,255,255),
            2
        )

        def calculate_angle(a, b, c):

            a = np.array(a)
            b = np.array(b)
            c = np.array(c)

            radians = np.arctan2(
                c[1]-b[1],
                c[0]-b[0]
            ) - np.arctan2(
                a[1]-b[1],
                a[0]-b[0]
            )

            angle = np.abs(
                radians * 180.0 / np.pi
            )

            if angle > 180:
                angle = 360 - angle

            return angle
        # =====================
        # RIGHT ARM
        # =====================

        cv2.line(frame, rs_pt, re_pt, BONE_COLOR, 2)
        cv2.line(frame, re_pt, rw_pt, BONE_COLOR, 2)
        # Shoulder to Hip reference
        cv2.line(frame, rs_pt, rh_pt, (0,180,255), 1)
        cv2.line(
            overlay,
            rs_pt,
            rw_pt,
            (0,70,140),
            10
        )
        # =====================
        # LEFT ARM
        # =====================

        cv2.line(frame, ls_pt, le_pt, BONE_COLOR, 2)
        cv2.line(frame, le_pt, lw_pt, BONE_COLOR, 2)
        cv2.line(frame, ls_pt, lh_pt, (0,180,255), 1)
        cv2.line(
            overlay,
            ls_pt,
            lw_pt,
            (0,70,140),
            10
        )
        # =====================
        # JOINTS
        # =====================

        joints = [
            rs_pt,re_pt,rw_pt,rh_pt,
            ls_pt,le_pt,lw_pt,lh_pt
        ]

        

        # Shoulder center line
        cv2.line(
            frame,
            rs_pt,
            ls_pt,
           (0,180,255),
            2
        )
        
        cv2.circle(
            overlay,
            rs_pt,
            22,
            (255,245,220),
            -1
        )

        cv2.circle(
            frame,
            rs_pt,
            6,
            (255,255,255),
            -1
        )

        cv2.circle(
            overlay,
            rs_pt,
            22,
            (255,245,220),
            -1
        )

        cv2.circle(
            frame,
            rs_pt,
            6,
            (255,255,255),
            -1
        )

        cv2.circle(
            overlay,
            ls_pt,
            22,
            (255,245,220),
            -1
        )

        cv2.circle(
            frame,
            ls_pt,
            6,
            (255,255,255),
            -1
        )
        
        # =====================
        # PHOENIX WINGS
        # =====================
        
        # =====================
        # MAIN WING BODY
        # =====================

        left_body = np.array([

            [ls_pt[0], ls_pt[1]],

            [le_pt[0]-90, le_pt[1]-90],

            [lw_pt[0]-260, lw_pt[1]-140],

            [lw_pt[0]-230, lw_pt[1]-90],

            [lw_pt[0]-320-wing_pulse,
             lw_pt[1]-80-wing_pulse],

            [lw_pt[0]-220, lw_pt[1]+5],

            [lw_pt[0]-200, lw_pt[1]+35],

            [lw_pt[0]-150, lw_pt[1]+15],

            [lw_pt[0]-120, lw_pt[1]+50],

            [lw_pt[0]-90, lw_pt[1]+25],

            [lw_pt[0]-140, lw_pt[1]+20],

            [lw_pt[0]-60, lw_pt[1]+80],

            [le_pt[0]-10, le_pt[1]+50]

        ], np.int32)

        cv2.fillPoly(
            overlay,
            [left_body],
            (0,90,220)
        )
        
        left_secondary = np.array([

            [ls_pt[0]-10, ls_pt[1]+5],

            [le_pt[0]-40, le_pt[1]+20],

            [lw_pt[0]-110, lw_pt[1]+50],

            [lw_pt[0]-70, lw_pt[1]+90],

            [le_pt[0]-20, le_pt[1]+60]

        ], np.int32)

        cv2.fillPoly(
            overlay,
            [left_secondary],
            (0,140,255)
        )

        cv2.polylines(
            overlay,
            [left_body],
            True,
            (255,245,180),
            4
        )

        right_body = np.array([

            [rs_pt[0], rs_pt[1]],

            [re_pt[0]+90, re_pt[1]-90],

            [rw_pt[0]+260, rw_pt[1]-140],

            [rw_pt[0]+230, rw_pt[1]-90],

           [rw_pt[0]+320+wing_pulse,
            rw_pt[1]-80-wing_pulse] , 

            [rw_pt[0]+220, rw_pt[1]+5],

            [rw_pt[0]+200, rw_pt[1]+35],

            [rw_pt[0]+150, rw_pt[1]+15],

            [rw_pt[0]+120, rw_pt[1]+50],

            [rw_pt[0]+90, rw_pt[1]+25],

            [rw_pt[0]+140, rw_pt[1]+20],

            [rw_pt[0]+60, rw_pt[1]+80],

            [re_pt[0]+10, re_pt[1]+50]

        ], np.int32)

        cv2.fillPoly(
            overlay,
            [right_body],
            (0,90,220)
        )
        
        right_secondary = np.array([

            [rs_pt[0]+10, rs_pt[1]+5],

            [re_pt[0]+40, re_pt[1]+20],

            [rw_pt[0]+110, rw_pt[1]+50],

            [rw_pt[0]+70, rw_pt[1]+90],

            [re_pt[0]+20, re_pt[1]+60]

        ], np.int32)

        cv2.fillPoly(
            overlay,
            [right_secondary],
            (0,140,255)
        )

        cv2.polylines(
            overlay,
            [right_body],
            True,
            (255,245,180),
            4
        )
        
        for i in range(5):

            offset = i * 25

            color = (
                0,
                min(80 + i*15, 180),
                255
            )

            # LEFT FEATHER

            left_feather = np.array([

                [
                    int(ls_pt[0] + (le_pt[0]-ls_pt[0]) * (i/14)),
                    int(ls_pt[1] + (le_pt[1]-ls_pt[1]) * (i/14))
                ],

                [
                    le_pt[0] - 20 - offset,
                    le_pt[1] - 20 - offset
                ],

                [
                    lw_pt[0] - 40 - offset,
                    lw_pt[1] - int(offset * 0.5)
                ]

            ], np.int32)

            cv2.fillPoly(
                overlay,
                [left_feather],
                color
            )

            # RIGHT FEATHER

            right_feather = np.array([

                [
                    int(rs_pt[0] + (re_pt[0]-rs_pt[0]) * (i/14)),
                    int(rs_pt[1] + (re_pt[1]-rs_pt[1]) * (i/14))
                ],

                [
                    re_pt[0] + 20 + offset,
                    re_pt[1] - 20 - offset
                ],

                [
                    rw_pt[0] + 40 + offset,
                    rw_pt[1] - int(offset * 0.5)
                ]

            ], np.int32)

            cv2.fillPoly(
                overlay,
                [right_feather],
                color
            )
        
        cv2.addWeighted(
            overlay,
            0.55,
            frame,
            0.60,
            0,
            frame
        )

        cv2.putText(
            frame,
            "SHOULDER ABDUCTION TRACKING",
            (20,40),
            cv2.FONT_HERSHEY_DUPLEX,
            0.8,
            TEXT_COLOR,
            2
        )

    cv2.imshow(
        "Shoulder Abduction Test",
        frame
    )

    key = cv2.waitKey(1) & 0xFF

    if key == 27:  # ESC
     break

cap.release()
cv2.destroyAllWindows()
