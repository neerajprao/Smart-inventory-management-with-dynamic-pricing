# IoT Inventory Management System

A smart, IoT-enabled inventory management platform that combines Flask, ESP32 IoT sensors, and data analytics to monitor stock levels, predict price trends, and alert users in real-time.

---

## Overview

This project integrates hardware-based sensors (ESP32 + HX711, DHT11, MQ2) with a web-based dashboard built using Flask.  
It allows businesses or individuals to:

- Automatically measure inventory weight via IoT sensors  
- Manually configure and monitor inventory slots  
- Track environmental data (temperature, humidity, gas detection)  
- Receive SMS alerts for critical events using Twilio  
- Analyze product trends and price fluctuations with ML integration  

---

## Key Features

### IoT Integration
- ESP32 with HX711 Load Cell for real-time weight tracking  
- DHT11 Sensor for temperature and humidity  
- MQ2 Gas Sensor for air quality/safety monitoring  
- WiFi + Flask API communication for live updates  

### Web Application
- Built using Flask, Bootstrap, and FontAwesome
- Real-time dashboard for:
  - Inventory levels  
  - Environmental conditions  
  - Slot configurations  
  - Historical trends and insights  
- Interactive configuration page for manual and IoT slots  
- User authentication (Login & Signup)

### Analytics
- Trends page for visual insights using Chart.js
- Product price trend tracking
- Smart Insights with time-based visual analytics

### Alerts System
- Twilio SMS integration for:
  - Low stock alerts  
  - High temperature or humidity warnings  
  - Gas/smoke detection alerts  

---

## System Architecture

```
ESP32 (IoT Sensors)
    │
    ├──> Flask REST API (app.py)
    │       ├── Inventory endpoints (/api/inventory, /api/update_slot)
    │       ├── IoT sensor data routes (/api/iot/weight, /api/iot/env)
    │       └── Twilio Alert triggers
    │
    ├──> SQLite Database (inventory.db)
    │       ├── Stores user accounts
    │       ├── Slot configurations
    │       ├── Historical sensor data
    │
    └──> Web Dashboard (HTML + JS + CSS)
            ├── dashboard.html
            ├── configure_slots.html
            ├── trends.html
            ├── about.html
            ├── login.html / signup.html
```

---

## Installation & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/iot-inventory-system.git
cd iot-inventory-system
```

### 2. Create a Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Create a `.env` File
Create a `.env` file in your root directory:
```bash
TWILIO_ACCOUNT_SID=your_twilio_account_sid
TWILIO_AUTH_TOKEN=your_twilio_auth_token
TWILIO_PHONE_NUMBER=+1234567890
ADMIN_PHONE_NUMBER=+9876543210
FLASK_SECRET_KEY=your_secret_key
```

### 5. Initialize the Database
```bash
python database_setup.py
```

### 6. Run the Flask App
```bash
python app.py
```
Your app will be live at:  
http://127.0.0.1:5001/

---

## Hardware Setup (ESP32)

### Components:
- ESP32 Dev Board
- HX711 Load Cell Amplifier + Load Cell
- DHT11 Sensor
- MQ2 Gas Sensor
- 16x2 LCD Display

---

## Hardware Connections

| Component | ESP32 Pin | Description |
|------------|------------|--------------|
| HX711 (Load Cell Amplifier) | VCC → 3.3V | Power supply for HX711 |
|  | GND → GND | Common ground |
|  | DT → GPIO 4 | Data output from HX711 |
|  | SCK → GPIO 5 | Clock signal for HX711 |
| DHT11 (Temperature & Humidity Sensor) | VCC → 3.3V | Power |
|  | GND → GND | Ground |
|  | DATA → GPIO 15 | Digital data pin for readings |
| MQ2 Gas Sensor | VCC → 3.3V | Power |
|  | GND → GND | Ground |
|  | AO → GPIO 34 | Analog output for gas concentration |
| 16x2 LCD (I2C) | VCC → 3.3V | Power |
|  | GND → GND | Ground |
|  | SDA → GPIO 21 | I2C data line |
|  | SCL → GPIO 22 | I2C clock line |

Note: Ensure all grounds are connected together (common GND).  
Use a stable 5V source for the load cell if needed to avoid fluctuation in weight readings.

---

## IoT Firmware Setup

1. Open `esp32_example.ino` in Arduino IDE.  
2. Install the following libraries (via Arduino Library Manager):  
   - HX711 by Bogdan Necula  
   - DHT sensor library by Adafruit  
   - LiquidCrystal_I2C  
   - WiFi (built-in with ESP32 boards)  
3. Update WiFi credentials and Flask API endpoint:
   ```cpp
   const char* ssid = "Your_WiFi_Name";
   const char* password = "Your_WiFi_Password";
   String serverURL = "http://<YOUR_PC_IP>:5001/api/iot/weight";
   ```
4. Upload the code to ESP32 via USB.  
5. Open Serial Monitor to check connection logs.

---

## Project Structure

```
├── app.py
├── database_setup.py
├── create_env_file.py
├── inventory.db
├── requirements.txt
├── static/
│   ├── configure_slots.js
│   ├── ...
├── templates/
│   ├── login.html
│   ├── signup.html
│   ├── dashboard.html
│   ├── configure_slots.html
│   ├── trends.html
│   ├── about.html
├── esp32_example.ino
├── single_product_estimates_agg_with_change.csv
├── retail_price.csv
└── train.ipynb
```

---

## ML & Trend Analysis

The system uses CatBoost and scikit-learn models trained in `train.ipynb` for:
- Predicting product price trends  
- Detecting anomalies in sales or stock flow  

Trained models and predictions are visualized via the Trends page.

---

## Alert Logic

| Event | Trigger | Action |
|-------|----------|--------|
| Low Stock | Below threshold % | SMS Alert |
| Gas Detection | MQ2 sensor high | SMS Alert |
| High Temp/Humidity | DHT11 abnormal | SMS Alert |

---

## User Management

| Page | Description |
|------|--------------|
| login.html | Secure login with Flask sessions |
| signup.html | Register new user accounts |
| dashboard.html | Central hub for monitoring |
| configure_slots.html | Manage inventory slots |
| trends.html | Visual analytics |
| about.html | Project overview and user guide |

---

## Tech Stack

| Layer | Technology |
|--------|-------------|
| Backend | Flask (Python) |
| Frontend | HTML, CSS (Bootstrap), JS |
| Database | SQLite |
| IoT Hardware | ESP32 + Sensors |
| Alerts | Twilio API |
| Analytics | Chart.js + CatBoost + Pandas |
| Environment Management | python-dotenv |

---

## Preview

![Dashboard Screenshot](Screenshot%202025-11-08%20at%2011.29.33 AM.png)

---

## License

This project is licensed under the MIT License — you can freely modify and use it for educational or research purposes.

---

## Author

**Neeraj P Rao**  
B.Tech – Computer Science Engineering, RV University  
Email: neeraj113838@gmail.com  
GitHub: [@NeerajPRao](https://github.com/NeerajPRao)
