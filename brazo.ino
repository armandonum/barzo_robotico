
#include <Servo.h>

// ============================
// PINES - Motor DC (Horizontal)
// ============================
#define MOTOR_IN1 3
#define MOTOR_IN2 4
#define MOTOR_ENA 5 // Pin PWM

// ============================
// PINES - Servo Vertical
// ============================
#define SERVO_VERTICAL_PIN 10
Servo servoVertical;

// ============================
// PINES - Servo Garra
// ============================
#define SERVO_GARRA_PIN 9
Servo servoGarra;

// ============================
// Variables globales
// ============================
int motorSpeed = 0;
int servoVertAngle = 180;
int garraAngle = 70;  // Abierta por defecto

// ============================
// SETUP
// ============================
void setup() {
  Serial.begin(9600);
  
  // Configurar motor
  pinMode(MOTOR_IN1, OUTPUT);
  pinMode(MOTOR_IN2, OUTPUT);
  pinMode(MOTOR_ENA, OUTPUT);
  
  digitalWrite(MOTOR_IN1, LOW);
  digitalWrite(MOTOR_IN2, LOW);
  analogWrite(MOTOR_ENA, 200);
  
  // Configurar servos
  servoVertical.attach(SERVO_VERTICAL_PIN);
  servoGarra.attach(SERVO_GARRA_PIN);
  
  servoVertical.write(180);  // Posición inicial abajo
  servoGarra.write(120);      // Garra abierta
  
  Serial.println("========================================");
  Serial.println("Sistema Face Tracker + Hand Control");
  Serial.println("========================================");
  Serial.println("Motor horizontal: Pines 7,8,9");
  Serial.println("Servo vertical: Pin 10");
  Serial.println("Servo garra: Pin 11");
  Serial.println("========================================");
  Serial.println("Comandos:");
  Serial.println("- TURN;LEFT/RIGHT/STOP;VELOCIDAD");
  Serial.println("- SERVO;ANGULO (80-180)");
  Serial.println("- OPEN (abrir garra)");
  Serial.println("- CLOSE (cerrar garra)");
  Serial.println("- SPEED;VALOR (cambiar velocidad motor)");
  Serial.println("- TEST (probar todo)");
  Serial.println("========================================");
  
  delay(1000);
  
  // Test rápido
  Serial.println("Test inicial...");
  servoVertical.write(90);
  delay(300);
  servoVertical.write(180);
  delay(300);
  servoGarra.write(70);
  delay(300);
  servoGarra.write(120);
  Serial.println("Sistema listo!");
}

// ============================
// LOOP PRINCIPAL
// ============================
void loop() {
  if (Serial.available() > 0) {
    String data = Serial.readStringUntil('\n');
    data.trim();
    
    if (data.length() == 0) return;
    
    processCommand(data);
  }
}

// ============================
// PROCESAR COMANDOS
// ============================
void processCommand(String cmd) {
  
  // ----------------------
  // COMANDO GARRA ABRIR
  // ----------------------
  if (cmd == "OPEN") {
    servoGarra.write(120);
    garraAngle = 120;
    Serial.println("Garra ABIERTA (120°)");
    return;
  }
  
  // ----------------------
  // COMANDO GARRA CERRAR
  // ----------------------
  if (cmd == "CLOSE") {
    servoGarra.write(70);
    garraAngle = 70;
    Serial.println("Garra CERRADA (70)");
    return;
  }
  
  // ----------------------
  // COMANDO SERVO VERTICAL
  // Formato: SERVO;ANGULO
  // ----------------------
  if (cmd.startsWith("SERVO;")) {
    int angle = cmd.substring(6).toInt();
    angle = constrain(angle, 80, 180);
    
    servoVertical.write(angle);
    servoVertAngle = angle;
    
    Serial.print("Servo vertical: ");
    Serial.print(angle);
    Serial.println("°");
    return;
  }
  
  // ----------------------
  // COMANDO CAMBIAR VELOCIDAD
  // Formato: SPEED;VALOR
  // ----------------------
  if (cmd.startsWith("SPEED;")) {
    int newSpeed = cmd.substring(6).toInt();
    newSpeed = constrain(newSpeed, 0, 255);
    motorSpeed = newSpeed;
    
    Serial.print("Nueva velocidad motor: ");
    Serial.println(motorSpeed);
    return;
  }
  
  // ----------------------
  // COMANDO MOTOR
  // Formato: TURN;DIRECCION;VELOCIDAD
  // ----------------------
  if (cmd.startsWith("TURN;")) {
    int p1 = cmd.indexOf(';');
    int p2 = cmd.lastIndexOf(';');
    
    if (p1 == -1 || p2 == -1 || p1 == p2) {
      Serial.println("ERROR: Formato inválido");
      return;
    }
    
    String direction = cmd.substring(p1 + 1, p2);
    int speed = cmd.substring(p2 + 1).toInt();
    speed = constrain(speed, 0, 255);
    
    if (direction == "RIGHT") {
      motorRight(speed);
      Serial.print("Motor RIGHT: ");
      Serial.println(speed);
    }
    else if (direction == "LEFT") {
      motorLeft(speed);
      Serial.print("Motor LEFT: ");
      Serial.println(speed);
    }
    else if (direction == "STOP") {
      motorStop();
    }
    
    motorSpeed = speed;
    return;
  }
  
  // ----------------------
  // COMANDO TEST COMPLETO
  // ----------------------
  if (cmd == "TEST") {
    Serial.println("=== INICIANDO TEST COMPLETO ===");
    
    // Test motor
    Serial.println("1. Motor RIGHT");
    motorRight(150);
    delay(1000);
    
    Serial.println("2. Motor LEFT");
    motorLeft(150);
    delay(1000);
    
    Serial.println("3. Motor STOP");
    motorStop();
    delay(500);
    
    // Test servo vertical
    Serial.println("4. Servo vertical 80°");
    servoVertical.write(80);
    delay(1000);
    
    Serial.println("5. Servo vertical 130°");
    servoVertical.write(130);
    delay(1000);
    
    Serial.println("6. Servo vertical 180°");
    servoVertical.write(180);
    delay(1000);
    
    // Test garra
    Serial.println("7. Garra CERRAR");
    servoGarra.write(70);
    delay(1000);
    
    Serial.println("8. Garra ABRIR");
    servoGarra.write(120);
    delay(1000);
    
    Serial.println("=== TEST COMPLETADO ===");
    return;
  }
  
  // Comando no reconocido
  Serial.print("ERROR: Comando desconocido: ");
  Serial.println(cmd);
}

// ============================
// FUNCIONES MOTOR
// ============================
void motorRight(int speed) {
  digitalWrite(MOTOR_IN1, HIGH);
  digitalWrite(MOTOR_IN2, LOW);
  analogWrite(MOTOR_ENA, 200);
}

void motorLeft(int speed) {
  digitalWrite(MOTOR_IN1, LOW);
  digitalWrite(MOTOR_IN2, HIGH);
  analogWrite(MOTOR_ENA, 200);
}

void motorStop() {
  digitalWrite(MOTOR_IN1, LOW);
  digitalWrite(MOTOR_IN2, LOW);
  analogWrite(MOTOR_ENA, 0);
}

