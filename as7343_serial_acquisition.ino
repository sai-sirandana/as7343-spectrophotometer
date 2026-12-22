/*
  AS7343 serial acquisition sketch

  Hardware:
    - Arduino Nano 33 BLE Sense Rev2
    - Pimoroni PIM707 AS7343 breakout on Qw/ST or I2C
    - External white LED on D2 through a current-limiting resistor

  External LED wiring:
    D2 -> resistor -> LED anode (long leg)
    LED cathode (short leg/flat side) -> GND

  The Python program sends one command for each measurement. This makes the
  repeated readings controllable from the laptop and avoids uncontrolled LED
  blinking between measurements.

  Serial commands:
    PING              -> PONG
    MEASURE           -> one reading with the external LED on
    DARK              -> one reading with the external LED off
    LED_ON / LED_OFF  -> manual LED test
    SET_WARMUP,100    -> LED settling time in milliseconds

  Measurement response (raw AS7343 bands, in fixed order):
    DATA,LIGHT,arduino_ms,F1,F2,FZ,F3,F4,FY,F5,FXL,F6,F7,F8,NIR,VIS
*/

#include <Wire.h>
#include <SparkFun_AS7343.h>

const int EXTERNAL_LED_PIN = 2;
unsigned long ledWarmupMs = 100;

SfeAS7343ArdI2C mySensor;

void setup()
{
  pinMode(EXTERNAL_LED_PIN, OUTPUT);
  digitalWrite(EXTERNAL_LED_PIN, LOW);

  Serial.begin(115200);

  // Avoid blocking forever if the serial monitor is not open.
  unsigned long startWait = millis();
  while (!Serial && (millis() - startWait < 5000))
  {
    delay(10);
  }

  Wire.begin();

  if (mySensor.begin() == false)
  {
    Serial.println("ERROR,SENSOR_BEGIN");
    while (true)
      delay(1000);
  }

  if (mySensor.powerOn() == false)
  {
    Serial.println("ERROR,SENSOR_POWER");
    while (true)
      delay(1000);
  }

  if (mySensor.setAutoSmux(AUTOSMUX_18_CHANNELS) == false)
  {
    Serial.println("ERROR,AUTOSMUX");
    while (true)
      delay(1000);
  }

  if (mySensor.enableSpectralMeasurement() == false)
  {
    Serial.println("ERROR,SPECTRAL_MEASUREMENT");
    while (true)
      delay(1000);
  }

  // This project uses the external LED as the controlled light source.
  // Keep the AS7343 onboard LED off for repeatable measurements.
  mySensor.ledOff();

  Serial.println("READY,AS7343_SERIAL,1");
}

void printMeasurement(const char *mode)
{
  Serial.print("DATA,");
  Serial.print(mode);
  Serial.print(",");
  Serial.print(millis());

  // Twelve narrow spectral bands, ordered from shorter to longer wavelength.
  const sfe_as7343_channel_t channels[] = {
    CH_PURPLE_F1_405NM,
    CH_DARK_BLUE_F2_425NM,
    CH_BLUE_FZ_450NM,
    CH_LIGHT_BLUE_F3_475NM,
    CH_BLUE_F4_515NM,
    CH_GREEN_FY_555NM,
    CH_GREEN_F5_550NM,
    CH_ORANGE_FXL_600NM,
    CH_BROWN_F6_640NM,
    CH_RED_F7_690NM,
    CH_DARK_RED_F8_745NM,
    CH_NIR_855NM
  };

  for (uint8_t i = 0; i < sizeof(channels) / sizeof(channels[0]); i++)
  {
    Serial.print(",");
    Serial.print(mySensor.getChannelData(channels[i]));
  }

  // VIS is a broad visible-light channel. It is useful as an extra feature,
  // but is not one of the narrow wavelength bands above.
  Serial.print(",");
  Serial.println(mySensor.getChannelData(CH_VIS_1));
}

void takeMeasurement(bool useExternalLed)
{
  // Always make sure the sensor's own LED is not contributing light.
  mySensor.ledOff();
  digitalWrite(EXTERNAL_LED_PIN, useExternalLed ? HIGH : LOW);
  delay(ledWarmupMs);

  if (mySensor.readSpectraDataFromSensor() == false)
  {
    digitalWrite(EXTERNAL_LED_PIN, LOW);
    Serial.println("ERROR,READ_FAILED");
    return;
  }

  digitalWrite(EXTERNAL_LED_PIN, LOW);
  printMeasurement(useExternalLed ? "LIGHT" : "DARK");
}

void processCommand(String command)
{
  command.trim();
  String upper = command;
  upper.toUpperCase();

  if (upper == "PING")
  {
    Serial.println("PONG");
  }
  else if (upper == "MEASURE")
  {
    takeMeasurement(true);
  }
  else if (upper == "DARK")
  {
    takeMeasurement(false);
  }
  else if (upper == "LED_ON")
  {
    digitalWrite(EXTERNAL_LED_PIN, HIGH);
    Serial.println("LED,ON");
  }
  else if (upper == "LED_OFF")
  {
    digitalWrite(EXTERNAL_LED_PIN, LOW);
    Serial.println("LED,OFF");
  }
  else if (upper.startsWith("SET_WARMUP,"))
  {
    long requested = upper.substring(12).toInt();
    if (requested >= 0 && requested <= 5000)
    {
      ledWarmupMs = (unsigned long)requested;
      Serial.print("WARMUP,");
      Serial.println(ledWarmupMs);
    }
    else
    {
      Serial.println("ERROR,BAD_WARMUP");
    }
  }
  else if (upper.length() > 0)
  {
    Serial.println("ERROR,UNKNOWN_COMMAND");
  }
}

void loop()
{
  if (Serial.available() > 0)
  {
    String command = Serial.readStringUntil('\n');
    processCommand(command);
  }
}
