#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include "HX711.h"
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <DHT.h>

// WiFi Configuration
const char* ssid = "SLPGGRAND_7";
const char* password = "9972242431@7";

// Flask Server Configuration
const char* FLASK_SERVER_IP = "192.168.1.103";
const int FLASK_SERVER_PORT = 5000;
String serverUrl = "http://" + String(FLASK_SERVER_IP) + ":" + String(FLASK_SERVER_PORT);
const char* weightEndpoint = "/api/iot/weight";
const char* productInfoEndpoint = "/api/iot/product_info";
const char* sensorDataEndpoint = "/api/iot/sensor_data";

// HX711 Load Cell
#define LOADCELL_DOUT_PIN 21
#define LOADCELL_SCK_PIN 22
HX711 scale;
float calibration_factor = 25.0; // Set your calibration factor here

// LCD (I2C)
#define LCD_ADDRESS 0x27
#define LCD_COLUMNS 16
#define LCD_ROWS 2
#define LCD_SDA_PIN 18
#define LCD_SCL_PIN 19
LiquidCrystal_I2C lcd(LCD_ADDRESS, LCD_COLUMNS, LCD_ROWS);

// MQ2 Gas Sensor
#define MQ2_ANALOG_PIN 36
#define MQ2_THRESHOLD 200 // Increase for less sensitivity

// DHT11 Sensor
#define DHTPIN 4
#define DHTTYPE DHT11
DHT dht(DHTPIN, DHTTYPE);

// Timing
unsigned long lastWeightSend = 0;
unsigned long lastProductFetch = 0;
unsigned long lastLCDUpdate = 0;
unsigned long lastSensorSend = 0;
const unsigned long WEIGHT_SEND_INTERVAL = 2000;    // 2 seconds
const unsigned long PRODUCT_FETCH_INTERVAL = 2000;  // 2 seconds
const unsigned long LCD_UPDATE_INTERVAL = 2000;     // 2 seconds
const unsigned long SENSOR_SEND_INTERVAL = 2000;    // 2 seconds

// Product Info
String currentProductName = "No Product";
float currentQuantity = 0;
String currentUnit = "Kg";
float currentPrice = 0;

// DHT/MQ2 Data
float temperature = 0;
float humidity = 0;
int gasAnalogValue = 0;

void checkWiFiConnection();
void sendWeightData();
void fetchProductInfo();
void updateLCD();
void displayProductInfo();
void sendSensorData();

void setup() {
  Serial.begin(115200);

  // LCD
  Wire.begin(LCD_SDA_PIN, LCD_SCL_PIN);
  lcd.init();
  lcd.backlight();
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("IoT Inventory");
  lcd.setCursor(0, 1);
  lcd.print("Initializing...");
  Serial.println("LCD initialized.");

  // HX711
  scale.begin(LOADCELL_DOUT_PIN, LOADCELL_SCK_PIN);
  scale.set_scale(calibration_factor);
  scale.tare();
  Serial.println("HX711 initialized and tared.");

  // DHT11
  dht.begin();
  Serial.println("DHT11 initialized.");

  // WiFi
  checkWiFiConnection();

  // Initial fetch
  fetchProductInfo();
  updateLCD();
}

void loop() {
  unsigned long currentTime = millis();

  checkWiFiConnection();

  // Send weight
  if (currentTime - lastWeightSend >= WEIGHT_SEND_INTERVAL) {
    sendWeightData();
    lastWeightSend = currentTime;
  }

  // Fetch product info
  if (currentTime - lastProductFetch >= PRODUCT_FETCH_INTERVAL) {
    fetchProductInfo();
    lastProductFetch = currentTime;
  }

  // Update LCD
  if (currentTime - lastLCDUpdate >= LCD_UPDATE_INTERVAL) {
    updateLCD();
    lastLCDUpdate = currentTime;
  }

  // Send sensor data (DHT11 + MQ2)
  if (currentTime - lastSensorSend >= SENSOR_SEND_INTERVAL) {
    sendSensorData();
    lastSensorSend = currentTime;
  }
}

void checkWiFiConnection() {
  if (WiFi.status() != WL_CONNECTED) {
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("Connecting WiFi");
    lcd.setCursor(0, 1);
    lcd.print(ssid);

    WiFi.disconnect();
    WiFi.begin(ssid, password);

    unsigned long start = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - start < 30000) {
      delay(500);
      lcd.print(".");
    }
    if (WiFi.status() == WL_CONNECTED) {
      lcd.clear();
      lcd.setCursor(0, 0);
      lcd.print("WiFi Connected!");
      lcd.setCursor(0, 1);
      lcd.print(WiFi.localIP().toString());
      Serial.print("WiFi connected. IP: ");
      Serial.println(WiFi.localIP());
      delay(2000);
    } else {
      lcd.clear();
      lcd.setCursor(0, 0);
      lcd.print("WiFi Failed!");
      lcd.setCursor(0, 1);
      lcd.print("Retrying...");
      Serial.println("WiFi connection failed. Retrying...");
      delay(2000);
    }
  }
}

void sendWeightData() {
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    float rawWeight = scale.get_units(10);
    float actualWeight = std::max(0.0f, rawWeight);

    Serial.print("Weight reading: ");
    Serial.println(actualWeight);

    String jsonPayload;
    StaticJsonDocument<64> doc;
    doc["weight"] = actualWeight;
    serializeJson(doc, jsonPayload);

    String url = serverUrl + weightEndpoint;
    http.begin(url);
    http.addHeader("Content-Type", "application/json");

    int httpResponseCode = http.POST(jsonPayload);
    if (httpResponseCode > 0) {
      Serial.print("Weight sent to server. Response code: ");
      Serial.println(httpResponseCode);
    } else {
      Serial.print("Failed to send weight. Error: ");
      Serial.println(httpResponseCode);
    }
    http.end();
  } else {
    Serial.println("WiFi not connected. Skipping weight send.");
  }
}

void fetchProductInfo() {
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    String url = serverUrl + productInfoEndpoint;
    http.begin(url);

    int httpResponseCode = http.GET();
    if (httpResponseCode == HTTP_CODE_OK) {
      String response = http.getString();
      Serial.print("Product info received: ");
      Serial.println(response);
      DynamicJsonDocument doc(512);
      DeserializationError error = deserializeJson(doc, response);

      if (!error) {
        if (doc.containsKey("item_name") && doc.containsKey("current_quantity") &&
            doc.containsKey("unit") && doc.containsKey("price_per_unit")) {
          currentProductName = doc["item_name"].as<String>();
          currentQuantity = doc["current_quantity"].as<float>();
          currentUnit = doc["unit"].as<String>();
          currentPrice = doc["price_per_unit"].as<float>();
          Serial.print("Product: ");
          Serial.print(currentProductName);
          Serial.print(", Qty: ");
          Serial.print(currentQuantity);
          Serial.print(" ");
          Serial.print(currentUnit);
          Serial.print(", Price: ");
          Serial.println(currentPrice);
        }
      } else {
        Serial.print("JSON parse error: ");
        Serial.println(error.c_str());
      }
    } else {
      Serial.print("Failed to fetch product info. HTTP code: ");
      Serial.println(httpResponseCode);
    }
    http.end();
  } else {
    Serial.println("WiFi not connected. Skipping product info fetch.");
  }
}

void updateLCD() {
  lcd.clear();
  displayProductInfo();
}

void displayProductInfo() {
  String line1 = currentProductName;
  if (line1.length() > LCD_COLUMNS) {
    line1 = line1.substring(0, LCD_COLUMNS - 3) + "...";
  }
  String line2 = String(currentQuantity, 1) + " " + currentUnit + " | Rs." + String(currentPrice, 0);
  if (line2.length() > LCD_COLUMNS) {
    line2 = line2.substring(0, LCD_COLUMNS);
  }
  lcd.setCursor(0, 0);
  lcd.print(line1);
  lcd.setCursor(0, 1);
  lcd.print(line2);

  // Also print to Serial for debugging
  Serial.print("LCD: ");
  Serial.print(line1);
  Serial.print(" | ");
  Serial.println(line2);
}

void sendSensorData() {
  if (WiFi.status() == WL_CONNECTED) {
    temperature = dht.readTemperature();
    humidity = dht.readHumidity();
    gasAnalogValue = analogRead(MQ2_ANALOG_PIN);

    Serial.print("DHT11 Temp: ");
    Serial.print(temperature);
    Serial.print(" C, Humidity: ");
    Serial.print(humidity);
    Serial.print(" %, MQ2: ");
    Serial.println(gasAnalogValue);

    HTTPClient http;
    String url = serverUrl + sensorDataEndpoint;
    http.begin(url);
    http.addHeader("Content-Type", "application/json");

    StaticJsonDocument<128> doc;
    doc["temperature"] = temperature;
    doc["humidity"] = humidity;
    doc["gas_analog"] = gasAnalogValue;
    doc["gas_detected"] = (gasAnalogValue > MQ2_THRESHOLD);

    String jsonPayload;
    serializeJson(doc, jsonPayload);

    int httpResponseCode = http.POST(jsonPayload);
    if (httpResponseCode > 0) {
      Serial.print("Sensor data sent. Response code: ");
      Serial.println(httpResponseCode);
    } else {
      Serial.print("Failed to send sensor data. Error: ");
      Serial.println(httpResponseCode);
    }
    http.end();
  } else {
    Serial.println("WiFi not connected. Skipping sensor data send.");
  }
}