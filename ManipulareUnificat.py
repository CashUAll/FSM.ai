

import os

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
import warnings

warnings.filterwarnings("ignore", category=UserWarning)

import cv2
import mediapipe as mp
import time
from pynput.mouse import Controller, Button
import math
import screeninfo
import platform
import ctypes
import pyautogui
from collections import deque

# Variabilă globală pentru controlul buclei
running = False


def porneste_HandRecognition():
    global running

    # ==================== CONFIGURĂRI G1 ====================
    CONTROL_ZONE_RATIO = 0.6
    ALPHA_BASE = 0.35
    CLICK_DIST_BASE = 40
    CLICK_FRAMES = 5
    CLICK_COOLDOWN = 0.35
    SCROLL_THRESHOLD = 12
    SCROLL_STEP = 3
    VOL_ACCEL_FACTOR = 2.0
    VOL_MAX_PRESSES = 8
    FIST_MULT = 1.15
    HISTORY_SIZE = 6
    KALMAN_ENABLED = True

    # ==================== CONFIGURĂRI E1 ====================
    GESTURE_THRESHOLD = 8
    GESTURE_COOLDOWN = 1.2

    mp_hands = mp.solutions.hands
    mp_draw = mp.solutions.drawing_utils

    class SimpleKalman1D:
        def __init__(self, q=1e-2, r=1e-1):
            self.A = [[1.0, 1.0], [0.0, 1.0]]
            self.P = [[1.0, 0.0], [0.0, 1.0]]
            self.x = [0.0, 0.0]
            self.Q = [[q, 0.0], [0.0, q]]
            self.R = r

        def predict(self):
            x0 = self.A[0][0] * self.x[0] + self.A[0][1] * self.x[1]
            x1 = self.A[1][0] * self.x[0] + self.A[1][1] * self.x[1]
            self.x = [x0, x1]
            P00 = self.A[0][0] * self.P[0][0] + self.A[0][1] * self.P[1][0]
            P01 = self.A[0][0] * self.P[0][1] + self.A[0][1] * self.P[1][1]
            P10 = self.A[1][0] * self.P[0][0] + self.A[1][1] * self.P[1][0]
            P11 = self.A[1][0] * self.P[0][1] + self.A[1][1] * self.P[1][1]
            self.P = [
                [P00 + self.Q[0][0], P01 + self.Q[0][1]],
                [P10 + self.Q[1][0], P11 + self.Q[1][1]]
            ]

        def update(self, meas):
            S = self.P[0][0] + self.R
            K0 = self.P[0][0] / S
            K1 = self.P[1][0] / S
            y = meas - self.x[0]
            self.x[0] += K0 * y
            self.x[1] += K1 * y
            P00 = (1 - K0) * self.P[0][0]
            P01 = (1 - K0) * self.P[0][1]
            P10 = -K1 * self.P[0][0] + self.P[1][0]
            P11 = -K1 * self.P[0][1] + self.P[1][1]
            self.P = [[P00, P01], [P10, P11]]

        def step(self, meas):
            self.predict()
            self.update(meas)
            return self.x[0]

    # ==================== INIȚIALIZARE ====================
    hands = mp_hands.Hands(
        max_num_hands=1,
        model_complexity=1,
        min_detection_confidence=0.90,
        min_tracking_confidence=0.90
    )

    mouse = Controller()
    monitors = screeninfo.get_monitors()
    screen_w, screen_h = monitors[0].width, monitors[0].height

    # Camera (din G1)
    cam = cv2.VideoCapture(0, cv2.CAP_DSHOW if platform.system() == "Windows" else 0)
    cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cam.set(cv2.CAP_PROP_FPS, 30)

    if not cam.isOpened():
        print("[EROARE] Nu se poate deschide camera!")
        return

    # Variabile G1
    click_counter_left = 0
    click_counter_right = 0
    last_click_time = 0
    last_scroll_y = None
    smooth_x = None
    smooth_y = None
    vol_up_hold = 0.0
    vol_down_hold = 0.0
    last_time = time.time()

    # Variabile E1
    contor_3_degete = 0
    contor_shaka = 0
    last_gesture_time = 0

    # Screenshot folder
    if not os.path.exists("capturi"):
        os.makedirs("capturi")

    # Windows volume
    IS_WINDOWS = (os.name == 'nt')
    if IS_WINDOWS:
        try:
            user32 = ctypes.WinDLL('user32', use_last_error=True)
            VK_VOLUME_UP = 0xAF
            VK_VOLUME_DOWN = 0xAE
        except:
            IS_WINDOWS = False

    def press_volume_up(times=1):
        if IS_WINDOWS:
            for _ in range(times):
                user32.keybd_event(VK_VOLUME_UP, 0, 0, 0)
                user32.keybd_event(VK_VOLUME_UP, 0, 2, 0)

    def press_volume_down(times=1):
        if IS_WINDOWS:
            for _ in range(times):
                user32.keybd_event(VK_VOLUME_DOWN, 0, 0, 0)
                user32.keybd_event(VK_VOLUME_DOWN, 0, 2, 0)

    def mapa(x, in_min, in_max, out_min, out_max):
        if in_max - in_min == 0:
            return out_min
        val = (x - in_min) * (out_max - out_min) / (in_max - in_min)
        v = int(val + out_min)
        return max(out_min, min(out_max, v))

    def degete_ridicate(lm, w, h):
        """Detectează degete ridicate (din E1)"""
        x = lambda i: lm.landmark[i].x * w
        y = lambda i: lm.landmark[i].y * h

        degete = []
        degete.append(1 if x(4) < x(3) else 0)

        for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18)):
            degete.append(1 if y(tip) < y(pip) else 0)

        return degete

    def fa_screenshot():
        """Screenshot (din E1)"""
        t = time.strftime("%Y-%m-%d_%H-%M-%S")
        path = f"capturi/captura_{t}.png"
        try:
            pyautogui.screenshot().save(path)
            print(f"[INFO] Screenshot: {path}")
            return True
        except Exception as e:
            print(f"[EROARE] Screenshot: {e}")
            return False

    # Bufere
    hist_thumb_index = deque(maxlen=HISTORY_SIZE)
    hist_thumb_middle = deque(maxlen=HISTORY_SIZE)
    hist_thumb_ring = deque(maxlen=HISTORY_SIZE)
    hist_thumb_pinky = deque(maxlen=HISTORY_SIZE)

    kalman_x = SimpleKalman1D(q=1e-2, r=1.0)
    kalman_y = SimpleKalman1D(q=1e-2, r=1.0)

    print("\n" + "=" * 60)
    print("=== HAND RECOGNITION - TOATE GESTURILE UNITE ===")
    print("=" * 60)
    print("[G1] Control mouse, click, scroll, volum")
    print("[E1] Play/pause (3 degete), screenshot (shaka)")
    print("Apasă 'q' pentru ieșire")
    print("=" * 60 + "\n")

    # ==================== BUCLA PRINCIPALĂ ====================
    while running:
        ret, frame = cam.read()
        if not ret:
            break

        t = time.time()
        dt = t - last_time
        last_time = t

        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rezultate = hands.process(frame_rgb)

        # Zona control
        zx1 = int((1 - CONTROL_ZONE_RATIO) / 2 * w)
        zy1 = int((1 - CONTROL_ZONE_RATIO) / 2 * h)
        zx2 = int(zx1 + CONTROL_ZONE_RATIO * w)
        zy2 = int(zy1 + CONTROL_ZONE_RATIO * h)
        cv2.rectangle(frame, (zx1, zy1), (zx2, zy2), (200, 200, 200), 2)

        if rezultate.multi_hand_landmarks:
            lm = rezultate.multi_hand_landmarks[0]

            x4, y4 = int(lm.landmark[4].x * w), int(lm.landmark[4].y * h)
            x8, y8 = int(lm.landmark[8].x * w), int(lm.landmark[8].y * h)
            x12, y12 = int(lm.landmark[12].x * w), int(lm.landmark[12].y * h)
            x16, y16 = int(lm.landmark[16].x * w), int(lm.landmark[16].y * h)
            x20, y20 = int(lm.landmark[20].x * w), int(lm.landmark[20].y * h)
            x9, y9 = int(lm.landmark[9].x * w), int(lm.landmark[9].y * h)

            # Control mouse
            x8_clamped = min(max(x8, zx1), zx2)
            y8_clamped = min(max(y8, zy1), zy2)
            target_x = mapa(x8_clamped, zx1, zx2, 0, screen_w)
            target_y = mapa(y8_clamped, zy1, zy2, 0, screen_h)

            if KALMAN_ENABLED:
                raw_x = kalman_x.step(target_x)
                raw_y = kalman_y.step(target_y)
            else:
                raw_x, raw_y = target_x, target_y

            if smooth_x is None:
                smooth_x, smooth_y = int(raw_x), int(raw_y)
            else:
                speed = math.hypot(raw_x - smooth_x, raw_y - smooth_y)
                dynamic_alpha = 0.10 if speed < 10 else (0.25 if speed < 40 else 0.45)
                alpha = max(0.05, min(0.6, (dynamic_alpha + ALPHA_BASE) / 2))
                smooth_x = int(alpha * raw_x + (1 - alpha) * smooth_x)
                smooth_y = int(alpha * raw_y + (1 - alpha) * smooth_y)

            try:
                mouse.position = (smooth_x, smooth_y)
            except:
                pass

            cv2.circle(frame, (x8, y8), 7, (0, 255, 0), -1)
            mp_draw.draw_landmarks(frame, lm, mp_hands.HAND_CONNECTIONS)

            # Distanțe
            dist_thumb_index = math.hypot(x4 - x8, y4 - y8)
            dist_thumb_middle = math.hypot(x4 - x12, y4 - y12)
            dist_thumb_ring = math.hypot(x4 - x16, y4 - y16)
            dist_thumb_pinky = math.hypot(x4 - x20, y4 - y20)

            hist_thumb_index.append(dist_thumb_index)
            hist_thumb_middle.append(dist_thumb_middle)
            hist_thumb_ring.append(dist_thumb_ring)
            hist_thumb_pinky.append(dist_thumb_pinky)

            avg_thumb_index = sum(hist_thumb_index) / len(hist_thumb_index)
            avg_thumb_middle = sum(hist_thumb_middle) / len(hist_thumb_middle)
            avg_thumb_ring = sum(hist_thumb_ring) / len(hist_thumb_ring)
            avg_thumb_pinky = sum(hist_thumb_pinky) / len(hist_thumb_pinky)

            frame_scale = (w + h) / 2 / 540.0
            CLICK_DIST = int(CLICK_DIST_BASE * frame_scale)
            FIST_DIST_THRESHOLD = CLICK_DIST * FIST_MULT

            degete = degete_ridicate(lm, w, h)
            numar_degete = sum(degete)

            # Pumn
            finger_tips = [4, 8, 12, 16, 20]
            is_fist = all(
                math.hypot(lm.landmark[tip].x * w - lm.landmark[0].x * w,
                           lm.landmark[tip].y * h - lm.landmark[0].y * h) <= FIST_DIST_THRESHOLD
                for tip in finger_tips
            )

            if is_fist:
                cv2.putText(frame, "PAUZA (PUMN)", (10, 200), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (100, 100, 100), 2)
                vol_up_hold = vol_down_hold = 0.0
                click_counter_left = click_counter_right = 0
                contor_3_degete = contor_shaka = 0
            else:
                # Gesturi E1
                if (t - last_gesture_time) > GESTURE_COOLDOWN:
                    if numar_degete == 3:
                        contor_3_degete += 1
                    else:
                        contor_3_degete = 0

                    if contor_3_degete >= GESTURE_THRESHOLD:
                        try:
                            pyautogui.press('playpause')
                            cv2.putText(frame, "PLAY/PAUSE!", (10, 240), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 0, 255),
                                        3)
                            print("[INFO] Play/Pause")
                        except:
                            pass
                        last_gesture_time = t
                        contor_3_degete = 0

                    if degete == [1, 0, 0, 0, 1]:
                        contor_shaka += 1
                    else:
                        contor_shaka = 0

                    if contor_shaka >= GESTURE_THRESHOLD:
                        if fa_screenshot():
                            cv2.putText(frame, "SCREENSHOT!", (10, 280), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 3)
                        last_gesture_time = t
                        contor_shaka = 0

                # Click stânga
                if avg_thumb_middle < CLICK_DIST:
                    click_counter_left += 1
                else:
                    click_counter_left = 0
                if click_counter_left >= CLICK_FRAMES and (t - last_click_time) > CLICK_COOLDOWN:
                    mouse.click(Button.left, 1)
                    last_click_time = t
                    click_counter_left = 0
                    cv2.putText(frame, "LEFT CLICK", (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

                # Click dreapta
                if avg_thumb_ring < CLICK_DIST:
                    click_counter_right += 1
                else:
                    click_counter_right = 0
                if click_counter_right >= CLICK_FRAMES and (t - last_click_time) > CLICK_COOLDOWN:
                    mouse.click(Button.right, 1)
                    last_click_time = t
                    click_counter_right = 0
                    cv2.putText(frame, "RIGHT CLICK", (10, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 0), 2)

                # Scroll
                if last_scroll_y is not None:
                    vel_y = y9 - last_scroll_y
                    if abs(vel_y) > SCROLL_THRESHOLD and (t - last_click_time) > 0.05:
                        steps = int(min(10, abs(vel_y) / 8))
                        if vel_y < 0:
                            mouse.scroll(0, SCROLL_STEP * steps)
                            cv2.putText(frame, f"SCROLL UP x{steps}", (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                                        (0, 255, 255), 2)
                        else:
                            mouse.scroll(0, -SCROLL_STEP * steps)
                            cv2.putText(frame, f"SCROLL DOWN x{steps}", (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                                        (0, 255, 255), 2)
                        last_click_time = t
                last_scroll_y = y9

                # Volum
                VOL_NEAR_THRESH = CLICK_DIST * 0.9
                if avg_thumb_index < VOL_NEAR_THRESH:
                    vol_up_hold += dt
                    vol_down_hold = 0.0
                    presses = min(1 + int(vol_up_hold * VOL_ACCEL_FACTOR), VOL_MAX_PRESSES)
                    if (t - last_click_time) > 0.25:
                        press_volume_up(presses)
                        last_click_time = t
                        cv2.putText(frame, f"VOL UP x{presses}", (10, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 200, 0),
                                    2)
                elif avg_thumb_pinky < VOL_NEAR_THRESH:
                    vol_down_hold += dt
                    vol_up_hold = 0.0
                    presses = min(1 + int(vol_down_hold * VOL_ACCEL_FACTOR), VOL_MAX_PRESSES)
                    if (t - last_click_time) > 0.25:
                        press_volume_down(presses)
                        last_click_time = t
                        cv2.putText(frame, f"VOL DOWN x{presses}", (10, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                                    (0, 200, 0), 2)
                else:
                    vol_up_hold = vol_down_hold = 0.0

            cv2.putText(frame, f"Degete: {numar_degete}/5", (w - 180, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0),
                        2)

        cv2.putText(frame, "Apasa 'q' pentru iesire", (10, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (220, 220, 220), 1)
        cv2.imshow("Hand Recognition - Toate Gesturile", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    print("[INFO] Hand Recognition oprit")
    cam.release()
    cv2.destroyAllWindows()
    running = False