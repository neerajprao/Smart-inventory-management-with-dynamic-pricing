import os
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from functools import wraps
import json
from datetime import datetime, timedelta
from twilio.rest import Client
from database_setup import InventoryDatabase
import pandas as pd # Import pandas for CSV reading

load_dotenv()  # Load environment variables from .env file

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'a_truly_secret_key')

# Twilio Configuration
TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_PHONE_NUMBER = os.getenv('TWILIO_PHONE_NUMBER')
ADMIN_PHONE_NUMBER = os.getenv('ADMIN_PHONE_NUMBER')
twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN) if TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN else None

# Initialize database
db = InventoryDatabase()

# --- Load Price Change Data from CSV ---
# CSV file path: /Users/neerajprao/Desktop/iot_inventory_flask/ml/single_product_estimates_agg_with_change.csv
PRICE_CHANGE_DATA = {}
CSV_PATH = '/Users/neerajprao/Desktop/iot_inventory_flask/ml/single_product_estimates_agg_with_change.csv'

try:
    # Use pandas to read the CSV file
    df = pd.read_csv(CSV_PATH)
    # Convert DataFrame to a dictionary where product_id is the key
    # Ensure correct data types (e.g., product_id as string, prices as float)
    for index, row in df.iterrows():
        # Clean the product_id if it's the index in the CSV
        product_id = str(row['product_id']).strip()
        PRICE_CHANGE_DATA[product_id] = {
            'mean_multiplier': float(row['mean_multiplier']),
            'median_multiplier': float(row['median_multiplier']),
            'mean_lag_price': float(row['mean_lag_price']),
            'latest_lag_price': float(row['latest_lag_price']),
            'n_rows': int(row['n_rows']),
            'estimated_price': float(row['estimated_price']),
            'price_change_amount': float(row['price_change_amount']),
            'price_change_pct': float(row['price_change_pct']),
            'change_direction': str(row['change_direction'])
        }
    print(f"Successfully loaded {len(PRICE_CHANGE_DATA)} price change records.")
except FileNotFoundError:
    print(f"Warning: Price change CSV not found at {CSV_PATH}. Price trend data will be empty.")
except Exception as e:
    print(f"Error loading price change CSV: {e}")

# In-memory storage for real-time data
IOT_WEIGHT_DATA = {'current_weight': 10000.0, 'last_reading': None, 'is_connected': True}
IOT_SENSOR_DATA = {
    'temperature': 25.0, 'humidity': 60.0, 'gas_analog': 0, 'gas_detected': False,
    'last_reading': None, 'is_connected': True
}
# --- NEW: Timeout Constant (in seconds) ---
SENSOR_TIMEOUT_SECONDS = 10 
# ----------------------------------------

# --- Helper Functions ---

def send_low_stock_alert(slot):
    if not twilio_client or not ADMIN_PHONE_NUMBER:
        print("Twilio client or Admin Phone Number not configured. Skipping SMS.")
        return
    try:
        message_body = f"Low Stock Alert!\nProduct: {slot['item_name']}\nSlot: {slot['id']}\nRemaining: {slot['current_quantity']:.2f} {slot['unit']}"
        message = twilio_client.messages.create(body=message_body, from_=TWILIO_PHONE_NUMBER, to=ADMIN_PHONE_NUMBER)
        print(f"SMS alert sent successfully! SID: {message.sid}")
        slot['alert_sent'] = True
    except Exception as e:
        print(f"Error sending SMS: {e}")

def send_environmental_alert(alert_type, value):
    if not twilio_client or not ADMIN_PHONE_NUMBER:
        print("Twilio client or Admin Phone Number not configured. Skipping SMS.")
        return
    try:
        if alert_type == 'gas':
            message_body = f"⚠️ GAS DETECTED!\nGas sensor has detected harmful gases in the environment.\nPlease check the storage area immediately."
        elif alert_type == 'temperature':
            message_body = f"🌡️ HIGH TEMPERATURE ALERT!\nTemperature is high: {value}°C.\nPlease check the storage environment."
        elif alert_type == 'humidity':
            message_body = f"💧 HIGH HUMIDITY ALERT!\nHumidity is high: {value}%.\nPlease check the storage environment."
        else:
            message_body = f"Environmental Alert: {alert_type} - {value}"

        message = twilio_client.messages.create(body=message_body, from_=TWILIO_PHONE_NUMBER, to=ADMIN_PHONE_NUMBER)
        print(f"Environmental alert sent successfully! SID: {message.sid}")
    except Exception as e:
        print(f"Error sending environmental alert: {e}")

def log_inventory_change(slot):
    if not slot or not slot.get('item_name'): return
    db.add_inventory_history(
        slot['id'], 
        slot['item_name'], 
        slot['current_quantity'], 
        slot['price_per_unit']
    )

def check_stock_and_alert(slot):
    log_inventory_change(slot) # Log every change for trend analysis
    is_low_stock = 0 < slot['current_quantity'] < (slot['initial_quantity'] * slot['threshold'])
    if is_low_stock and not slot['alert_sent']:
        print(f"Stock for '{slot['item_name']}' is low. Triggering alert.")
        send_low_stock_alert(slot)
    elif not is_low_stock and slot['alert_sent']:
        print(f"Stock for '{slot['item_name']}' has been replenished. Resetting alert flag.")
        slot['alert_sent'] = False
    
    # Check if any slot has low stock for LED control
    slots = db.get_all_slots()
    any_low_stock = any(0 < s['current_quantity'] < (s['initial_quantity'] * s['threshold']) for s in slots if s.get('item_name'))
    return any_low_stock

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session: return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --- NEW: Function to check connection status using timeout ---
def check_iot_connection_status():
    """
    Updates the IOT_SENSOR_DATA['is_connected'] flag based on the latest 
    timestamps from both sensor data and weight data.
    If EITHER is stale, the connection is considered OFFLINE.
    """
    is_connected = True
    
    # 1. Check Sensor Data Timestamp
    sensor_last_reading_iso = IOT_SENSOR_DATA.get('last_reading')
    if sensor_last_reading_iso:
        sensor_last_reading_time = datetime.fromisoformat(sensor_last_reading_iso)
        time_since_sensor = (datetime.now() - sensor_last_reading_time).total_seconds()
        if time_since_sensor > SENSOR_TIMEOUT_SECONDS:
            is_connected = False
            print(f"IoT connection check: Sensor data stale ({time_since_sensor:.1f}s).")
    else:
        # If no sensor reading has ever been received
        is_connected = False
        
    # 2. Check Weight Data Timestamp (If the connection is still True)
    if is_connected:
        weight_last_reading_iso = IOT_WEIGHT_DATA.get('last_reading')
        if weight_last_reading_iso:
            weight_last_reading_time = datetime.fromisoformat(weight_last_reading_iso)
            time_since_weight = (datetime.now() - weight_last_reading_time).total_seconds()
            if time_since_weight > SENSOR_TIMEOUT_SECONDS:
                is_connected = False
                print(f"IoT connection check: Weight data stale ({time_since_weight:.1f}s).")
        else:
            # If no weight reading has ever been received
            is_connected = False

    IOT_SENSOR_DATA['is_connected'] = is_connected

# --- Main Page Routes (No change) ---

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username, password = request.form['username'], request.form['password']
        user = db.get_user(username)
        if user and user['password'] == password:
            session.update({'logged_in': True, 'username': username, 'user_name': user['name']})
            return redirect(url_for('dashboard'))
        return render_template('login.html', error='Invalid Credentials.')
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    error = None
    success = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        name = request.form['name']
        email = request.form['email']
        
        existing_user = db.get_user(username)
        if existing_user:
            error = 'Username already exists. Please choose another.'
        elif len(password) < 6:
            error = 'Password must be at least 6 characters long.'
        else:
            if db.create_user(username, password, name, email):
                success = 'Account created successfully! Please login.'
            else:
                error = 'Failed to create account. Please try again.'
    
    return render_template('signup.html', error=error, success=success)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard(): 
    slots = db.get_all_slots()
    return render_template('dashboard.html', slots=slots, user=session.get('user_name'))

@app.route('/configure_slots')
@login_required
def configure_slots(): 
    slots = db.get_all_slots()
    return render_template('configure_slots.html', slots=slots)

@app.route('/trends')
@login_required
def trends(): return render_template('trends.html', user=session.get('user_name'))

@app.route('/about')
@login_required
def about(): return render_template('about.html', user=session.get('user_name'))

# --- API Endpoints ---

@app.route('/api/inventory')
@login_required
def api_inventory():
    slots = db.get_all_slots()
    iot_slot = next((s for s in slots if s['is_iot']), None)
    
    # Only update IoT slot if the weight data is not stale
    # NOTE: Since the dashboard only checks the IoT Status via /api/iot/sensor_data, 
    # we rely on that endpoint to update the is_connected flag. 
    # The `IOT_WEIGHT_DATA['is_connected']` is only used for the test mode toggle.
    
    # We must still update the inventory based on the latest weight reading
    if iot_slot and IOT_WEIGHT_DATA['last_reading']:
        weight_last_reading_iso = IOT_WEIGHT_DATA.get('last_reading')
        weight_last_reading_time = datetime.fromisoformat(weight_last_reading_iso)
        time_since_weight = (datetime.now() - weight_last_reading_time).total_seconds()

        if time_since_weight <= SENSOR_TIMEOUT_SECONDS:
            weight_grams = IOT_WEIGHT_DATA['current_weight']
            unit = iot_slot['unit']
            if unit == 'Kg' or unit == 'Liters': 
                iot_slot['current_quantity'] = weight_grams / 1000
            else: 
                # Assume packets are 100g
                iot_slot['current_quantity'] = weight_grams / 100 
            
            iot_slot['last_updated'] = datetime.now().isoformat()
            check_stock_and_alert(iot_slot)
            # Update the slot in database
            db.update_slot(iot_slot['id'], iot_slot)
            
    return jsonify({'slots': slots})

@app.route('/api/update_slot', methods=['POST'])
@login_required
def api_update_slot():
    """
    Updates a specific slot's configuration based on data from the frontend.
    """
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'}), 400

    try:
        slot_id = int(data.get('slot_id'))
    except (TypeError, ValueError):
        return jsonify({'success': False, 'error': 'Invalid or missing Slot ID'}), 400

    slots = db.get_all_slots()
    slot = next((s for s in slots if s['id'] == slot_id), None)
    if not slot:
        return jsonify({'success': False, 'error': f'Slot {slot_id} not found'}), 404

    try:
        # Keep track of the old name to see if the item is being changed
        old_name = slot.get('item_name', '')

        # Update slot data with validation and defaults
        slot['item_name'] = data.get('item_name', '').strip()
        slot['unit'] = data.get('unit', 'Kg')
        slot['price_per_unit'] = float(data.get('price_per_unit', 0))
        slot['current_quantity'] = float(data.get('current_quantity', 0))
        slot['threshold'] = float(data.get('threshold', slot.get('threshold', 0.2)))
        slot['last_updated'] = datetime.now().isoformat()

        # If the item is being newly named or changed, reset initial quantity and alert status
        if slot['item_name'] and old_name != slot['item_name']:
            slot['initial_quantity'] = slot['current_quantity']
            slot['alert_sent'] = False

        # Update in database
        db.update_slot(slot_id, slot)

        # Log the change and check if a low-stock alert is needed
        low_stock_status = check_stock_and_alert(slot)

        return jsonify({
            'success': True,
            'slot': slot,
            'message': f"Slot {slot_id} configured successfully!"
        })

    except (ValueError, TypeError) as e:
        return jsonify({'success': False, 'error': f'Invalid data format: {e}'}), 400
    except Exception as e:
        # Log the full error for debugging on the server
        print(f"ERROR: Server error updating slot {slot_id}: {e}")
        return jsonify({'success': False, 'error': f'An unexpected server error occurred.'}), 500

@app.route('/api/add_slot', methods=['POST'])
@login_required
def api_add_slot():
    print("Add slot endpoint called")
    try:
        slots = db.get_all_slots()
        new_id = max(s['id'] for s in slots) + 1 if slots else 1
        new_slot = {'id': new_id, 'item_name': '', 'current_quantity': 0, 'price_per_unit': 0,
                    'initial_quantity': 0, 'unit': 'Kg', 'is_iot': False, 'last_updated': None,
                    'threshold': 0.2, 'alert_sent': False}
        # Add to database
        if db.add_slot(new_slot):
            return jsonify({'success': True, 'slot': new_slot})
        else:
            return jsonify({'success': False, 'error': 'Failed to add slot to database'}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# --- NEW: API Endpoint to Delete a Slot ---
@app.route('/api/delete_slot/<int:slot_id>', methods=['DELETE'])
@login_required
def api_delete_slot(slot_id):
    """
    Deletes a specific inventory slot from the database.
    """
    # Prevent deleting the special IoT slot (assuming it's slot 1, check your DB logic if different)
    if slot_id == 1:
        return jsonify({'success': False, 'error': 'Cannot delete the main IoT-enabled slot.'}), 403

    try:
        # Assuming the database has a delete_slot method
        # NOTE: This assumes a `db.delete_slot` method exists in database_setup.py
        if db.delete_slot(slot_id):
            return jsonify({'success': True, 'message': f'Slot {slot_id} deleted successfully.'})
        else:
            return jsonify({'success': False, 'error': f'Slot {slot_id} not found or failed to delete.'}), 404
    except Exception as e:
        print(f"ERROR: Server error deleting slot {slot_id}: {e}")
        return jsonify({'success': False, 'error': f'An unexpected server error occurred: {e}'}), 500
# --- END NEW API Endpoint ---


@app.route('/api/inventory_history')
@login_required
def api_inventory_history(): 
    history = db.get_inventory_history()
    return jsonify(history)

@app.route('/api/trends_data')
@login_required
def api_trends_data():
    """
    Returns both current inventory data and historical data with updated product names
    for the trends analysis page
    """
    # Get current inventory data
    slots = db.get_all_slots()
    current_inventory = {}
    for slot in slots:
        if slot.get('item_name'):  # Only include slots with products
            current_inventory[slot['id']] = {
                'item_name': slot['item_name'],
                'unit': slot['unit'],
                'price_per_unit': slot['price_per_unit']
            }
    
    # Get historical data
    history = db.get_inventory_history()
    
    # Update historical data with current product names
    updated_history = []
    for record in history:
        slot_id = record.get('slot_id')
        if slot_id in current_inventory:
            # Update the record with current product name and details
            updated_record = record.copy()
            updated_record['item_name'] = current_inventory[slot_id]['item_name']
            updated_record['unit'] = current_inventory[slot_id]['unit']
            updated_record['price_per_unit'] = current_inventory[slot_id]['price_per_unit']
            updated_history.append(updated_record)
        else:
            # Keep original record if slot no longer exists
            updated_history.append(record)
    
    return jsonify({
        'current_inventory': current_inventory,
        'history': updated_history
    })


# --- API Endpoint for Price Change Data (No change) ---
@app.route('/api/price_change_trends')
@login_required
def api_price_change_trends():
    """
    Returns the loaded product price estimation/change data.
    """
    slots = db.get_all_slots()
    slot_names = {s['id']: s['item_name'] for s in slots if s.get('item_name')}
    
    trends_data = []
    for product_id, data in PRICE_CHANGE_DATA.items():
        data_copy = data.copy()
        data_copy['product_id'] = product_id 
        trends_data.append(data_copy)
        
    return jsonify(trends_data)
# --- End NEW API Endpoint ---


# --- IoT Routes ---

@app.route('/api/iot/weight', methods=['POST'])
def api_iot_weight():
    data = request.get_json()
    if data:
        # Update last reading time on successful POST
        IOT_WEIGHT_DATA['current_weight'] = data.get('weight', 0)
        IOT_WEIGHT_DATA['last_reading'] = datetime.now().isoformat()
        
        slots = db.get_all_slots()
        iot_slot = next((s for s in slots if s['is_iot']), None)
        if iot_slot:
            check_stock_and_alert(iot_slot)
            
    return jsonify({'success': True})

@app.route('/api/iot/sensor_data', methods=['POST'])
def api_iot_sensor_data():
    data = request.get_json()
    if data:
        # Update last reading time on successful POST
        IOT_SENSOR_DATA['last_reading'] = datetime.now().isoformat()
        
        # Update sensor data
        # NOTE: Added robust float conversion check for safety
        try:
            IOT_SENSOR_DATA['temperature'] = float(data.get('temperature', 25.0))
            IOT_SENSOR_DATA['humidity'] = float(data.get('humidity', 60.0))
        except (TypeError, ValueError):
            # Fallback if incoming data is 'nan' or invalid
             print(f"Warning: Invalid number received for temp/humidity. Using default.")

        IOT_SENSOR_DATA['gas_analog'] = data.get('gas_analog', 0)
        IOT_SENSOR_DATA['gas_detected'] = data.get('gas_detected', False)
        
        # Check for environmental alerts
        
        # --- MODIFIED: GAS ALERT IS DISABLED ---
        # if IOT_SENSOR_DATA['gas_detected']:
        #     print("⚠️ GAS DETECTED! Alert disabled by user request.")
        #     # send_environmental_alert('gas', None) 
        # ----------------------------------------
        
        if IOT_SENSOR_DATA['temperature'] > 35:
            print(f"🌡️ HIGH TEMPERATURE ALERT! Temperature: {IOT_SENSOR_DATA['temperature']}°C")
            send_environmental_alert('temperature', IOT_SENSOR_DATA['temperature'])
        
        if IOT_SENSOR_DATA['humidity'] > 80:
            print(f"💧 HIGH HUMIDITY ALERT! Humidity: {IOT_SENSOR_DATA['humidity']}%")
            send_environmental_alert('humidity', IOT_SENSOR_DATA['humidity'])
    
    return jsonify({'success': True})

@app.route('/api/iot/sensor_data', methods=['GET'])
@login_required
def api_get_sensor_data():
    # --- NEW: Check and update connection status before returning data ---
    check_iot_connection_status()
    # ----------------------------------------------------------------------
    return jsonify(IOT_SENSOR_DATA)

@app.route('/api/iot/led_control', methods=['POST'])
def api_led_control():
    data = request.get_json()
    if data:
        low_stock_active = data.get('low_stock_alert', False)
        return jsonify({'success': True, 'low_stock_alert': low_stock_active})
    return jsonify({'success': False, 'error': 'No data provided'}), 400

@app.route('/api/toggle_test_mode', methods=['POST'])
@login_required
def api_toggle_test_mode():
    data = request.get_json()
    if data:
        # NOTE: Test mode now only controls the ability to *send* data from the simulation, 
        # but the IoT status is determined by the connection check.
        # We manually update 'is_connected' here to reflect the *intentional* disconnect/test mode status
        is_test_mode = data.get('test_mode', False)
        IOT_SENSOR_DATA['is_connected'] = not is_test_mode
        IOT_WEIGHT_DATA['is_connected'] = not is_test_mode
    return jsonify({'success': True, 'test_mode': is_test_mode})


@app.route('/api/iot/product_info')
def api_product_info():
    # Find the IoT slot (the one with 'is_iot': True)
    slots = db.get_all_slots()
    iot_slot = next((s for s in slots if s['is_iot']), None)
    if iot_slot:
        return jsonify({
            "item_name": iot_slot['item_name'],
            "current_quantity": iot_slot['current_quantity'],
            "unit": iot_slot['unit'],
            "price_per_unit": iot_slot['price_per_unit']
        })
    else:
        # If no IoT slot found, return default values
        return jsonify({
            "item_name": "No Product",
            "current_quantity": 0.0,
            "unit": "Kg",
            "price_per_unit": 0.0
        })

@app.route('/test_twilio')
def test_twilio():
    if not twilio_client or not ADMIN_PHONE_NUMBER:
        return "Twilio client or admin phone number not configured.", 500
    try:
        message = twilio_client.messages.create(
            body="This is a test message from your IoT Inventory Flask app!",
            from_=TWILIO_PHONE_NUMBER,
            to=ADMIN_PHONE_NUMBER
        )
        return f"Test SMS sent! SID: {message.sid}"
    except Exception as e:
        return f"Error sending SMS: {e}", 500

if __name__ == '__main__':
    port = int(os.getenv('PORT', '5001'))
    app.run(debug=True, host='0.0.0.0', port=port)