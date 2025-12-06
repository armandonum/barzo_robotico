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

CENTER_TOLERANCE = 0.10  # margen muerto
FIXED_SPEED = 60         # velocidad fija del motor
MOVE_THRESHOLD = 0.01    # umbral para considerar que la cabeza se mueve

last_x = None  # posición X anterior del rostro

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
                # Intentar reconectar cámara si falla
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
                face_x = bbox.xmin + bbox.width / 2  # centro rostro X

                if last_x is None:
                    last_x = face_x

                movement = face_x - last_x

                # -----------------------------
                # Si el rostro no se mueve
                # -----------------------------
                if abs(movement) < MOVE_THRESHOLD:
                    arduino.write(b"TURN;STOP;0\n")
                    cv2.putText(frame, "Rostro quieto", (20, 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
                else:
                    # -----------------------------
                    # Si el rostro se mueve
                    # -----------------------------
                    if movement > 0:
                        arduino.write(f"TURN;RIGHT;{FIXED_SPEED}\n".encode())
                        cv2.putText(frame, "Derecha", (20, 50),
                                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)
                    else:
                        arduino.write(f"TURN;LEFT;{FIXED_SPEED}\n".encode())
                        cv2.putText(frame, "Izquierda", (20, 50),
                                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255,0,0), 2)

                last_x = face_x

            else:
                # No hay rostro detectado → detener motor
                arduino.write(b"TURN;STOP;0\n")
                last_x = None

            # Dibujar detección si existe
            if results.detections:
                for detection in results.detections:
                    mp_drawing.draw_detection(frame, detection)

            cv2.imshow("Face Tracker", cv2.flip(frame, 1))

            # Salir con ESC
            if cv2.waitKey(1) & 0xFF == 27:
                break

        except Exception as e:
            print(f"[ERROR] {e}")
            # Intentar reiniciar cámara
            cap.release()
            time.sleep(0.5)
            cap = cv2.VideoCapture(0)

cap.release()
cv2.destroyAllWindows()
