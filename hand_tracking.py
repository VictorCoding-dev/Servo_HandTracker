import cv2
import mediapipe as mp
import serial
import numpy as np


ser = serial.Serial('COM17', 115200, timeout=1)

# Detector de mãos
BaseOptions = mp.tasks.BaseOptions
VisionRunningMode = mp.tasks.vision.RunningMode
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions

hand_options = HandLandmarkerOptions(
    base_options=BaseOptions(
        model_asset_path="C:/Users/victor lopes/Desktop/ESP32/python/hand_landmarker.task"
    ),
    running_mode=VisionRunningMode.IMAGE,
    num_hands=1
)
hand_detector = HandLandmarker.create_from_options(hand_options)

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

servoY = 90   # Servo1 → eixo Y (pinça)
servoX = 90   # Servo2 → eixo X (fixo/parado)
alpha = 0.05  # suavização lenta

pir_state = "UNKNOWN"
mh_state = "UNKNOWN"

while True:
    success, img = cap.read()
    if not success:
        break

    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img)
    result = hand_detector.detect(mp_image)

    if result.hand_landmarks:
        handLms = result.hand_landmarks[0]

        # Distância entre polegar (4) e indicador (8) → controla eixo Y
        thumb_tip = handLms[4]
        index_tip = handLms[8]
        tx, ty = int(thumb_tip.x * img.shape[1]), int(thumb_tip.y * img.shape[0])
        ix, iy = int(index_tip.x * img.shape[1]), int(index_tip.y * img.shape[0])

        dx = tx - ix
        dy = ty - iy
        pinch_distance = np.sqrt(dx**2 + dy**2)

        # Normaliza distância da pinça para 0–180
        newServoY = np.interp(pinch_distance, [30, 250], [0, 180])
        servoY = int(servoY * (1 - alpha) + newServoY * alpha)

        # Visualização da mão
        for lm in handLms:
            px, py = int(lm.x * img.shape[1]), int(lm.y * img.shape[0])
            cv2.circle(img, (px, py), 5, (0, 255, 0), cv2.FILLED)

        # Linha da pinça
        cv2.line(img, (tx, ty), (ix, iy), (0, 255, 255), 3)
        cv2.circle(img, (tx, ty), 8, (0, 0, 255), cv2.FILLED)
        cv2.circle(img, (ix, iy), 8, (0, 0, 255), cv2.FILLED)
        cv2.putText(img, f"PinchDist: {int(pinch_distance)} px", (10, 90),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

    else:
        cv2.putText(img, "NO HAND DETECTED", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

    # Lê o estado dos sensores enviados pelo ESP32
    if ser.in_waiting > 0:
        line = ser.readline().decode().strip()
        if line.startswith("PIR:"):
            pir_state = "MOVIMENTO" if line.endswith("1") else "SEM MOVIMENTO"
        elif line.startswith("MH:"):
            mh_state = "ATIVO" if line.endswith("1") else "INATIVO"

    # Envia apenas eixo Y (Servo1) e mantém Servo2 parado
    ser.write(f"{servoY}:{servoX}\n".encode())

    # Feedback visual
    cv2.putText(img, f"Servo1(Y): {servoY} | Servo2(X): {servoX} (FIXO)", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    cv2.putText(img, f"PIR Sensor: {pir_state}", (10, 130),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)
    cv2.putText(img, f"MH Sensor (GPIO32): {mh_state}", (10, 170),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)

    cv2.imshow("Hand Tracking + PIR/MH Sensor", img)
    if cv2.waitKey(1) & 0xFF == 27:  # ESC para sair
        break

cap.release()
cv2.destroyAllWindows()