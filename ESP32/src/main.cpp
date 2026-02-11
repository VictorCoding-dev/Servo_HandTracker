#include <Arduino.h>
#include <ESP32Servo.h>

Servo servo1;
Servo servo2;

int pirPin = 21;   // PIR sensor
int mhPin = 32;    // MH sensor (Flying Fish)
int servoPin1 = 18;
int servoPin2 = 19;
int ledPin = 2;    // LED azul onboard da ESP32

String dadoRecebido = "";
int servoY = 90;
int servoX = 90;

void setup() {
  Serial.begin(115200);
  pinMode(pirPin, INPUT);
  pinMode(mhPin, INPUT_PULLUP);
  pinMode(ledPin, OUTPUT);

  servo1.attach(servoPin1);
  servo2.attach(servoPin2);

  servo1.write(90);
  servo2.write(90);
  digitalWrite(ledPin, LOW); // LED apagado inicialmente
}

void loop() {
  // --- Recebe comandos do Python ---
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      dadoRecebido.trim();
      int separador = dadoRecebido.indexOf(':');
      if (separador > 0) {
        servoY = dadoRecebido.substring(0, separador).toInt();
        servoX = dadoRecebido.substring(separador + 1).toInt();

        // Aplica nos servos
        servo1.write(servoY);
        servo2.write(servoX);
      }
      dadoRecebido = "";
    } else {
      dadoRecebido += c;
    }
  }

  // --- Lê sensores ---
  int pirEstado = digitalRead(pirPin); // 1 = movimento, 0 = sem movimento
  int mhEstado = digitalRead(mhPin);   // 0 = ativo (LOW), 1 = inativo (HIGH)

  // --- LED azul pisca se houver movimento ---
  if (pirEstado == HIGH || mhEstado == LOW) {
    digitalWrite(ledPin, HIGH);
    delay(200);
    digitalWrite(ledPin, LOW);
    delay(200);
  } else {
    digitalWrite(ledPin, LOW); // apagado se não há movimento
  }

  // --- Envia estado para Python ---
  Serial.print("PIR:");
  Serial.println(pirEstado);

  Serial.print("MH:");
  Serial.println(mhEstado == LOW ? 1 : 0); // 1 = ativo, 0 = inativo
}