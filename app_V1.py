import cv2
import mediapipe as mp
import serial
import time

# =====================================================================
# CONFIGURACIÓN ARDUINO
# =====================================================================
try:
    arduino = serial.Serial('/dev/ttyACM0', 9600, timeout=0.05)
    time.sleep(2)
    print("✓ Conectado a Arduino")
except Exception as e:
    print(f"[ERROR] No se puede conectar: {e}")
    exit()

# =====================================================================
# MEDIAPIPE
# =====================================================================
mp_face_detection = mp.solutions.face_detection
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

# =====================================================================
# CÁMARA
# =====================================================================
cap = cv2.VideoCapture(0)
cap.set(3, 640)
cap.set(4, 480)

# =====================================================================
# PARÁMETROS DEL SISTEMA
# =====================================================================
CENTER_TOLERANCE = 0.08
FIXED_SPEED = 120
SERVO_MIN = 80
SERVO_MAX = 180

mode = "face"
last_hand_state = ""
last_motor_cmd = ""

# =====================================================================
# ENVÍO DE COMANDOS SIN BLOQUEOS
# =====================================================================
def send_command(cmd):
    global last_motor_cmd

    # Evitar enviar comandos repetidos al motor (optimización importante)
    if cmd.startswith("TURN") and cmd == last_motor_cmd:
        return
    
    try:
        arduino.write((cmd + "\n").encode())
        last_motor_cmd = cmd
    except:
        pass

# =====================================================================
# CONTADOR DE DEDOS
# =====================================================================
def count_extended_fingers(hand):
    fingers = 0

    tips = [8, 12, 16, 20]
    dips = [6, 10, 14, 18]

    for tip, dip in zip(tips, dips):
        if hand.landmark[tip].y < hand.landmark[dip].y:
            fingers += 1

    return fingers

# =====================================================================
# LOOP PRINCIPAL
# =====================================================================
with mp_face_detection.FaceDetection(
    model_selection=0,
    min_detection_confidence=0.5
) as face_detect, mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.6
) as hands:

    print("\n=== SISTEMA FACE + HAND CONTROL ===")

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # =================================================================
        # MODO FACE TRACKING
        # =================================================================
        if mode == "face":
            results = face_detect.process(rgb)

            cv2.putText(frame, "MODO: FACE TRACKING", (20, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

            if results.detections:
                d = results.detections[0]
                box = d.location_data.relative_bounding_box

                face_x = box.xmin + box.width / 2
                face_y = box.ymin + box.height / 2

                center_offset = face_x - 0.5

                # ---- Control Horizontal ----
                if abs(center_offset) < CENTER_TOLERANCE:
                    send_command("TURN;STOP;0")
                    status = "CENTRADO"
                    color = (0, 255, 0)
                else:
                    if center_offset > 0:
                        send_command(f"TURN;RIGHT;{FIXED_SPEED}")
                        status = "DERECHA"
                        color = (0, 0, 255)
                    else:
                        send_command(f"TURN;LEFT;{FIXED_SPEED}")
                        status = "IZQUIERDA"
                        color = (255, 0, 0)

                # ---- Control Vertical (Servo) ----
                servo_angle = int(SERVO_MIN + (SERVO_MAX - SERVO_MIN) * face_y)
                servo_angle = max(SERVO_MIN, min(SERVO_MAX, servo_angle))
                send_command(f"SERVO;{servo_angle}")

                cv2.putText(frame, f"Motor: {status}", (20, 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
                cv2.putText(frame, f"Servo: {servo_angle}", (20, 90),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 200, 200), 2)

                mp_drawing.draw_detection(frame, d)

            else:
                send_command("TURN;STOP;0")
                send_command(f"SERVO;{SERVO_MAX}")

        # =================================================================
        # MODO HAND CONTROL
        # =================================================================
        elif mode == "hand":
            results = hands.process(rgb)

            cv2.putText(frame, "MODO: HAND CONTROL", (20, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

            # 🔥 Importante: Detener motor siempre en modo mano
            send_command("TURN;STOP;0")

            if results.multi_hand_landmarks:
                hand = results.multi_hand_landmarks[0]

                fingers = count_extended_fingers(hand)

                # 1 dedo → motor RIGHT
                if fingers == 1:
                    send_command(f"TURN;RIGHT;{FIXED_SPEED}")
                    cv2.putText(frame, "1 DEDO → DERECHA", (20, 100),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

                # 2 dedos → motor LEFT
                elif fingers == 2:
                    send_command(f"TURN;LEFT;{FIXED_SPEED}")
                    cv2.putText(frame, "2 DEDOS → IZQUIERDA", (20, 100),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)

                # Mano cerrada
                elif fingers == 0:
                    if last_hand_state != "CLOSE":
                        send_command("CLOSE")
                        last_hand_state = "CLOSE"
                    cv2.putText(frame, "GARRA CERRADA", (20, 100),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

                # Mano abierta (3 o más dedos)
                elif fingers >= 3:
                    if last_hand_state != "OPEN":
                        send_command("OPEN")
                        last_hand_state = "OPEN"
                    cv2.putText(frame, "GARRA ABIERTA", (20, 100),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

                mp_drawing.draw_landmarks(
                    frame, hand, mp_hands.HAND_CONNECTIONS)

        # =================================================================
        # TECLAS
        # =================================================================
        key = cv2.waitKey(1) & 0xFF
        if key == 27:  # ESC
            break
        if key == ord('f'):
            mode = "face"
            print("→ FACE TRACKING")
        if key == ord('h'):
            mode = "hand"
            send_command("TURN;STOP;0")
            print("→ HAND CONTROL")

        cv2.imshow("Sistema Integrado", cv2.flip(frame, 1))

# =====================================================================
# SALIDA LIMPIA
# =====================================================================
send_command("TURN;STOP;0")
send_command(f"SERVO;{SERVO_MAX}")
send_command("OPEN")
arduino.close()
cap.release()
cv2.destroyAllWindows()
