#!/usr/bin/env python3
"""
Script to create .env file with Twilio configuration
This will prompt you for your credentials and create the .env file automatically
"""

import os

def create_env_file():
    """Create .env file with user input"""
    
    print("🔧 Creating .env file for Twilio SMS Configuration")
    print("=" * 50)
    print("You'll need your Twilio credentials from: https://console.twilio.com/")
    print()
    
    # Check if .env already exists
    if os.path.exists('.env'):
        response = input("⚠️  .env file already exists. Overwrite it? (y/n): ")
        if response.lower() not in ['y', 'yes']:
            print("❌ Operation cancelled.")
            return
    
    # Get user input
    print("\n📝 Please enter your configuration:")
    print()
    
    secret_key = input("Enter a secret key for Flask (or press Enter for default): ").strip()
    if not secret_key:
        secret_key = "your_super_secret_key_here_change_this_in_production"
    
    print("\n🔑 Twilio Configuration:")
    print("Get these from: https://console.twilio.com/")
    print()
    
    account_sid = input("Enter your Twilio Account SID: ").strip()
    auth_token = input("Enter your Twilio Auth Token: ").strip()
    twilio_number = input("Enter your Twilio Phone Number (e.g., +1234567890): ").strip()
    admin_number = input("Enter your Admin Phone Number (e.g., +1234567890): ").strip()
    
    # Validate required fields
    if not all([account_sid, auth_token, twilio_number, admin_number]):
        print("❌ All Twilio fields are required!")
        return
    
    # Create .env content
    env_content = f"""# Flask Configuration
SECRET_KEY={secret_key}

# Twilio Configuration
# Get these from your Twilio Console: https://console.twilio.com/
TWILIO_ACCOUNT_SID={account_sid}
TWILIO_AUTH_TOKEN={auth_token}
TWILIO_PHONE_NUMBER={twilio_number}
ADMIN_PHONE_NUMBER={admin_number}

# Example format for phone numbers: +1234567890 (include country code)
"""
    
    # Write to .env file
    try:
        with open('.env', 'w') as f:
            f.write(env_content)
        
        print("\n✅ .env file created successfully!")
        print("📁 File location: " + os.path.abspath('.env'))
        print("\n🔒 Security Note: Keep this file private and never commit it to version control!")
        
        # Test the configuration
        print("\n🧪 Would you like to test your Twilio configuration now? (y/n): ")
        test_response = input().strip()
        if test_response.lower() in ['y', 'yes']:
            print("\nRunning Twilio test...")
            os.system('python test_twilio_setup.py')
        
    except Exception as e:
        print(f"❌ Error creating .env file: {e}")

if __name__ == "__main__":
    create_env_file() 