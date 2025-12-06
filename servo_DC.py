import cv2
import mediapipe as mp
import serial
import time

# ---------------------------
# Configuración Arduino
# ---------------------------
arduino = serial.Serial('/dev/ttyACM0', 9600, timeout=0)
time.sleep(2)

# ---------------------------
# Configuración MediaPipe
# ---------------------------
mp_face_detection = mp.solutions.face_detection
mp_drawing = mp.solutions.drawing_utils

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 480)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)

# ---------------------------
# Parámetros
# ---------------------------
CENTER_TOLERANCE = 0.10  # margen muerto horizontal
FIXED_SPEED = 60         # velocidad fija motor horizontal
MOVE_THRESHOLD = 0.01    # umbral de movimiento horizontal

SERVO_MIN = 80           # grados arriba
SERVO_MAX = 180          # grados abajo

last_x = None

# ---------------------------
# Loop principal
# ---------------------------
with mp_face_detection.FaceDetection(
        model_selection=0,
        min_detection_confidence=0.5) as face_detection:

    while True:
        try:
            ret, frame = cap.read()
            if not ret:
                cap.release()
                time.sleep(0.5)
                cap = cv2.VideoCapture(0)
                continue

            # Convertir a RGB
            frame.flags.writeable = False
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = face_detection.process(rgb_frame)

            frame.flags.writeable = True
            frame = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2BGR)

            if results.detections:
                detection = results.detections[0]
                bbox = detection.location_data.relative_bounding_box

                # Centro rostro normalizado (0-1)
                face_x = bbox.xmin + bbox.width / 2
                face_y = bbox.ymin + bbox.height / 2

                # -----------------------------
                # Seguimiento horizontal (DC)
                # -----------------------------
                if last_x is None:
                    last_x = face_x

                movement_x = face_x - last_x

                if abs(movement_x) < MOVE_THRESHOLD:
                    arduino.write(b"TURN;STOP;0\n")
                    cv2.putText(frame, "Rostro quieto horiz", (20,50),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)
                else:
                    if movement_x > 0:
                        arduino.write(f"TURN;RIGHT;{FIXED_SPEED}\n".encode())
                        cv2.putText(frame, "Derecha", (20,50),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,255), 2)
                    else:
                        arduino.write(f"TURN;LEFT;{FIXED_SPEED}\n".encode())
                        cv2.putText(frame, "Izquierda", (20,50),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,0,0), 2)

                last_x = face_x

                # -----------------------------
                # Seguimiento vertical (Servo proporcional)
                # -----------------------------
                # Mapear face_y (0=arriba, 1=abajo) a servo (SERVO_MIN=arriba, SERVO_MAX=abajo)
                servo_angle = int(SERVO_MIN + (SERVO_MAX - SERVO_MIN) * face_y)
                servo_angle = max(SERVO_MIN, min(SERVO_MAX, servo_angle))

                arduino.write(f"SERVO;{servo_angle}\n".encode())
                cv2.putText(frame, f"Servo: {servo_angle}", (20,80),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,200,200), 2)

                # Dibujar detección
                for detection in results.detections:
                    mp_drawing.draw_detection(frame, detection)

            else:
                # No hay rostro → detener motor y mantener servo abajo
                arduino.write(b"TURN;STOP;0\n")
                arduino.write(f"SERVO;{SERVO_MAX}\n".encode())
                last_x = None

            cv2.imshow("Face Tracker", cv2.flip(frame, 1))

            if cv2.waitKey(1) & 0xFF == 27:
                break

        except Exception as e:
            print(f"[ERROR] {e}")
            cap.release()
            time.sleep(0.5)
            cap = cv2.VideoCapture(0)

cap.release()
cv2.destroyAllWindows()
