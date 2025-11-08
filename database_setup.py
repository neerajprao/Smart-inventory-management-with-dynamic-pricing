#!/usr/bin/env python3
"""
Database Setup for IoT Inventory System
This script creates a SQLite database with proper tables for persistent storage
"""

import sqlite3
import json
from datetime import datetime
import os
import shutil

class InventoryDatabase:
    def __init__(self, db_path='inventory.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the database with all required tables.
        If the current database path is read-only, fallback to a writable
        location under the user's home directory: ~/.iot_inventory_flask/inventory.db
        """

        def _ensure_parent_dir(path):
            parent_dir = os.path.dirname(path)
            if parent_dir and not os.path.exists(parent_dir):
                os.makedirs(parent_dir, exist_ok=True)

        def _fallback_writable_path():
            home_dir = os.path.expanduser('~')
            fallback_dir = os.path.join(home_dir, '.iot_inventory_flask')
            os.makedirs(fallback_dir, exist_ok=True)
            return os.path.join(fallback_dir, 'inventory.db')

        def _initialize(conn):
            cursor = conn.cursor()
            
            # Create slots table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS slots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_name TEXT NOT NULL,
                    current_quantity REAL DEFAULT 0,
                    price_per_unit REAL DEFAULT 0,
                    initial_quantity REAL DEFAULT 0,
                    unit TEXT DEFAULT 'Kg',
                    is_iot BOOLEAN DEFAULT FALSE,
                    threshold REAL DEFAULT 0.2,
                    alert_sent BOOLEAN DEFAULT FALSE,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create inventory history table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS inventory_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    slot_id INTEGER,
                    item_name TEXT NOT NULL,
                    current_quantity REAL NOT NULL,
                    price_per_unit REAL NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (slot_id) REFERENCES slots (id)
                )
            ''')
            
            # Create users table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    name TEXT NOT NULL,
                    email TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create iot_sensor_data table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS iot_sensor_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    temperature REAL,
                    humidity REAL,
                    gas_analog INTEGER,
                    gas_detected BOOLEAN,
                    weight REAL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create alerts table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    slot_id INTEGER,
                    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'sent',
                    FOREIGN KEY (slot_id) REFERENCES slots (id)
                )
            ''')
            
            # Insert default admin user
            cursor.execute('''
                INSERT OR IGNORE INTO users (username, password, name, email)
                VALUES (?, ?, ?, ?)
            ''', ('admin', 'password', 'Admin User', 'admin@example.com'))
            
            # Insert default IoT slot
            cursor.execute('''
                INSERT OR IGNORE INTO slots (id, item_name, current_quantity, price_per_unit, 
                                           initial_quantity, unit, is_iot, threshold)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (1, 'Sample Product', 10, 5.0, 15, 'Kg', True, 0.2))
            
            # Insert default manual slot
            cursor.execute('''
                INSERT OR IGNORE INTO slots (id, item_name, current_quantity, price_per_unit, 
                                           initial_quantity, unit, is_iot, threshold)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (2, '', 0, 0, 0, 'Liters', False, 0.2))
            
            conn.commit()

        # First attempt using current path
        _ensure_parent_dir(self.db_path)
        try:
            conn = sqlite3.connect(self.db_path)
            _initialize(conn)
            conn.close()
            print(f"✅ Database initialized: {self.db_path}")
            return
        except sqlite3.OperationalError as e:
            error_message = str(e).lower()
            if 'readonly' not in error_message:
                raise
            # Fallback to a writable location and retry once
            fallback_path = _fallback_writable_path()
            try:
                if os.path.exists(self.db_path) and os.access(self.db_path, os.R_OK):
                    # Copy existing DB to fallback so data, if any, is preserved
                    shutil.copy(self.db_path, fallback_path)
            except Exception:
                # If copy fails, we will proceed to create a fresh DB at fallback
                pass

            self.db_path = fallback_path
            _ensure_parent_dir(self.db_path)
            conn = sqlite3.connect(self.db_path)
            _initialize(conn)
            conn.close()
            print(f"✅ Database initialized (fallback): {self.db_path}")
            return
        
        # Create slots table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS slots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT NOT NULL,
                current_quantity REAL DEFAULT 0,
                price_per_unit REAL DEFAULT 0,
                initial_quantity REAL DEFAULT 0,
                unit TEXT DEFAULT 'Kg',
                is_iot BOOLEAN DEFAULT FALSE,
                threshold REAL DEFAULT 0.2,
                alert_sent BOOLEAN DEFAULT FALSE,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create inventory history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS inventory_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slot_id INTEGER,
                item_name TEXT NOT NULL,
                current_quantity REAL NOT NULL,
                price_per_unit REAL NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (slot_id) REFERENCES slots (id)
            )
        ''')
        
        # Create users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                name TEXT NOT NULL,
                email TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create iot_sensor_data table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS iot_sensor_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                temperature REAL,
                humidity REAL,
                gas_analog INTEGER,
                gas_detected BOOLEAN,
                weight REAL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create alerts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_type TEXT NOT NULL,
                message TEXT NOT NULL,
                slot_id INTEGER,
                sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'sent',
                FOREIGN KEY (slot_id) REFERENCES slots (id)
            )
        ''')
        
        # Insert default admin user
        cursor.execute('''
            INSERT OR IGNORE INTO users (username, password, name, email)
            VALUES (?, ?, ?, ?)
        ''', ('admin', 'password', 'Admin User', 'admin@example.com'))
        
        # Insert default IoT slot
        cursor.execute('''
            INSERT OR IGNORE INTO slots (id, item_name, current_quantity, price_per_unit, 
                                       initial_quantity, unit, is_iot, threshold)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (1, 'Sample Product', 10, 5.0, 15, 'Kg', True, 0.2))
        
        # Insert default manual slot
        cursor.execute('''
            INSERT OR IGNORE INTO slots (id, item_name, current_quantity, price_per_unit, 
                                       initial_quantity, unit, is_iot, threshold)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (2, '', 0, 0, 0, 'Liters', False, 0.2))
        
        conn.commit()
        conn.close()
        print(f"✅ Database initialized: {self.db_path}")
    
    def get_all_slots(self):
        """Get all inventory slots"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM slots ORDER BY id')
        columns = [description[0] for description in cursor.description]
        slots = [dict(zip(columns, row)) for row in cursor.fetchall()]
        conn.close()
        return slots
    
    def update_slot(self, slot_id, data):
        """Update a specific slot"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE slots SET 
                item_name = ?, current_quantity = ?, price_per_unit = ?,
                unit = ?, threshold = ?, last_updated = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (data['item_name'], data['current_quantity'], data['price_per_unit'],
              data['unit'], data['threshold'], slot_id))
        
        conn.commit()
        conn.close()
        return cursor.rowcount > 0
    
    def add_inventory_history(self, slot_id, item_name, current_quantity, price_per_unit):
        """Add inventory history record"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO inventory_history (slot_id, item_name, current_quantity, price_per_unit)
            VALUES (?, ?, ?, ?)
        ''', (slot_id, item_name, current_quantity, price_per_unit))
        
        conn.commit()
        conn.close()
    
    def get_inventory_history(self, limit=500):
        """Get inventory history with limit"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM inventory_history 
            ORDER BY timestamp DESC 
            LIMIT ?
        ''', (limit,))
        
        columns = [description[0] for description in cursor.description]
        history = [dict(zip(columns, row)) for row in cursor.fetchall()]
        conn.close()
        return history
    
    def add_sensor_data(self, temperature, humidity, gas_analog, gas_detected, weight):
        """Add IoT sensor data"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO iot_sensor_data (temperature, humidity, gas_analog, gas_detected, weight)
            VALUES (?, ?, ?, ?, ?)
        ''', (temperature, humidity, gas_analog, gas_detected, weight))
        
        conn.commit()
        conn.close()
    
    def get_latest_sensor_data(self):
        """Get latest sensor data"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM iot_sensor_data 
            ORDER BY timestamp DESC 
            LIMIT 1
        ''')
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            columns = ['id', 'temperature', 'humidity', 'gas_analog', 'gas_detected', 'weight', 'timestamp']
            return dict(zip(columns, row))
        return None
    
    def add_alert(self, alert_type, message, slot_id=None):
        """Add alert record"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO alerts (alert_type, message, slot_id)
            VALUES (?, ?, ?)
        ''', (alert_type, message, slot_id))
        
        conn.commit()
        conn.close()
    
    def get_user(self, username):
        """Get user by username"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            columns = ['id', 'username', 'password', 'name', 'email', 'created_at']
            return dict(zip(columns, row))
        return None
    
    def create_user(self, username, password, name, email):
        """Create new user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO users (username, password, name, email)
                VALUES (?, ?, ?, ?)
            ''', (username, password, name, email))
            conn.commit()
            success = True
        except sqlite3.IntegrityError:
            success = False
        
        conn.close()
        return success
    
    def add_slot(self, slot_data):
        """Add new slot to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO slots (id, item_name, current_quantity, price_per_unit, 
                                 initial_quantity, unit, is_iot, threshold, alert_sent)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (slot_data['id'], slot_data['item_name'], slot_data['current_quantity'],
                  slot_data['price_per_unit'], slot_data['initial_quantity'], slot_data['unit'],
                  slot_data['is_iot'], slot_data['threshold'], slot_data['alert_sent']))
            conn.commit()
            success = True
        except Exception as e:
            print(f"Error adding slot: {e}")
            success = False
        
        conn.close()
        return success
    
    def delete_slot(self, slot_id):
        """Delete slot from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('DELETE FROM slots WHERE id = ?', (slot_id,))
            conn.commit()
            success = True
        except Exception as e:
            print(f"Error deleting slot: {e}")
            success = False
        
        conn.close()
        return success
    
    def get_all_users(self):
        """Get all users from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT username, password, name, email FROM users')
        rows = cursor.fetchall()
        
        users = []
        for row in rows:
            users.append({
                'username': row[0],
                'password': row[1],
                'name': row[2],
                'email': row[3]
            })
        
        conn.close()
        return users

if __name__ == "__main__":
    # Initialize database
    db = InventoryDatabase()
    
    # Show current data
    print("\n📊 Current Database Contents:")
    print(f"Slots: {len(db.get_all_slots())}")
    print(f"History Records: {len(db.get_inventory_history())}")
    print(f"Latest Sensor Data: {db.get_latest_sensor_data()}")
    
    print("\n✅ Database setup completed!") 