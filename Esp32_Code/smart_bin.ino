#include <ESP32Servo.h>

Servo glassServo, paperServo, trashServo, metalServo, plasticServo, cardboardServo;

#define GLASS_PIN      25
#define PAPER_PIN      12
#define TRASH_PIN      27
#define METAL_PIN      14
#define PLASTIC_PIN    13
#define CARDBOARD_PIN  26

#define GLASS_HOME      180
#define PAPER_HOME      35
#define TRASH_HOME      85
#define METAL_HOME      60
#define PLASTIC_HOME    95
#define CARDBOARD_HOME  95

void moveServo(Servo &servo, int openAngle, int closeAngle);

void setup() {
  Serial.begin(115200);

  glassServo.attach(GLASS_PIN);
  paperServo.attach(PAPER_PIN);
  trashServo.attach(TRASH_PIN);
  metalServo.attach(METAL_PIN);
  plasticServo.attach(PLASTIC_PIN);
  cardboardServo.attach(CARDBOARD_PIN);

  glassServo.write(GLASS_HOME);
  paperServo.write(PAPER_HOME);
  trashServo.write(TRASH_HOME);
  metalServo.write(METAL_HOME);
  plasticServo.write(PLASTIC_HOME);
  cardboardServo.write(CARDBOARD_HOME);

  delay(1500); 

  Serial.println("✅ Servos initialized. Ready to receive class ID...");
}

void loop() {
  if (Serial.available() > 0) {
    int classID = Serial.readStringUntil('\n').toInt();

    switch (classID) {
      case 0: moveServo(cardboardServo, 30, CARDBOARD_HOME); break;
      case 1: moveServo(glassServo, 120, GLASS_HOME); break;
      case 2: moveServo(metalServo, 0, METAL_HOME); break;
      case 3: moveServo(paperServo, 0, PAPER_HOME); break;
      case 4: moveServo(plasticServo, 10, PLASTIC_HOME); break;
      case 5: moveServo(trashServo, 20, TRASH_HOME); break;
      default:
        Serial.println("❌ Unknown class ID!");
        break;
    }
  }
}

void moveServo(Servo &servo, int openAngle, int closeAngle) {
  servo.write(openAngle);   
  delay(2500);              
  servo.write(closeAngle);  
}
