#include <Arduino.h>
#include <SPI.h>
#include <SCH16T.h>

constexpr int CS_PIN = D10;
constexpr int RESET_PIN = -1;
constexpr uint32_t SERIAL_BAUD = 115200;
constexpr uint32_t SAMPLE_RATE_HZ = 100;
constexpr uint32_t SAMPLE_INTERVAL_US = 1000000UL / SAMPLE_RATE_HZ;
constexpr float Z_SIGN = 1.0f;

constexpr char DEVICE_ID_QUERY[] = "ID?";
constexpr char DEVICE_ID_RESPONSE[] =
    "#DEVICE_ID=MOWER_MURATA_SCH16T_K01;PROTOCOL=1";
constexpr size_t COMMAND_BUFFER_SIZE = 16;

SCH16T_K01 imu(SPI, CS_PIN, RESET_PIN);
SCH16T_filter filterSettings;
SCH16T_sensitivity sensitivity;
SCH16T_decimation decimation;
SCH16T_raw_data rawData;
SCH16T_result measuredData;

double yawRawDeg = 0.0;
float previousRateDps = 0.0f;
uint32_t previousValidSampleUs = 0;
uint32_t nextSampleUs = 0;
bool havePreviousSample = false;
char commandBuffer[COMMAND_BUFFER_SIZE] = {};
size_t commandLength = 0;

void handleSerialCommands()
{
    while (Serial.available() > 0) {
        const char value = static_cast<char>(Serial.read());
        if (value == '\r') {
            continue;
        }
        if (value == '\n') {
            commandBuffer[commandLength] = '\0';
            if (strcmp(commandBuffer, DEVICE_ID_QUERY) == 0) {
                Serial.println(DEVICE_ID_RESPONSE);
            }
            commandLength = 0;
            continue;
        }
        if (commandLength + 1 < COMMAND_BUFFER_SIZE) {
            commandBuffer[commandLength++] = value;
        } else {
            commandLength = 0;
        }
    }
}

void setup()
{
    Serial.begin(SERIAL_BAUD);
    delay(2000);
    SPI.begin();
    filterSettings.Rate12 = 30;
    filterSettings.Acc12 = 13;
    filterSettings.Acc3 = 13;
    sensitivity.Rate1 = 1600;
    sensitivity.Rate2 = 1600;
    sensitivity.Acc1 = 3200;
    sensitivity.Acc2 = 3200;
    sensitivity.Acc3 = 3200;
    decimation.Rate2 = 4;
    decimation.Acc2 = 4;

    const int initStatus = imu.begin(filterSettings, sensitivity, decimation, false);
    if (initStatus != SCH16T_OK) {
        Serial.print("ERROR: Sensorinitialisierung fehlgeschlagen: ");
        Serial.println(initStatus);
        while (true) {
            handleSerialCommands();
            delay(10);
        }
    }

    nextSampleUs = micros() + SAMPLE_INTERVAL_US;
    Serial.println("time_us;gyro_z_dps;yaw_raw_deg");
}

void loop()
{
    handleSerialCommands();
    const uint32_t nowUs = micros();
    if (static_cast<int32_t>(nowUs - nextSampleUs) < 0) {
        return;
    }
    nextSampleUs += SAMPLE_INTERVAL_US;
    if (static_cast<int32_t>(nowUs - nextSampleUs) >= static_cast<int32_t>(SAMPLE_INTERVAL_US)) {
        nextSampleUs = nowUs + SAMPLE_INTERVAL_US;
    }

    imu.getData(&rawData);
    if (rawData.frame_error) {
        havePreviousSample = false;
        return;
    }
    imu.convertData(&rawData, &measuredData);
    const float gyroZDps = Z_SIGN * measuredData.Rate1[SCH16T_AXIS_Z];
    if (havePreviousSample) {
        const double elapsedSeconds = static_cast<double>(nowUs - previousValidSampleUs) * 1.0e-6;
        yawRawDeg += 0.5 * (static_cast<double>(previousRateDps) + gyroZDps) * elapsedSeconds;
    }
    previousRateDps = gyroZDps;
    previousValidSampleUs = nowUs;
    havePreviousSample = true;

    Serial.print(nowUs);
    Serial.print(';');
    Serial.print(gyroZDps, 6);
    Serial.print(';');
    Serial.println(yawRawDeg, 6);
}
