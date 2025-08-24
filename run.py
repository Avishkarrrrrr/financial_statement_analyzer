#!/usr/bin/env python3
"""
Startup script for the Financial Document Analyzer Flask application
"""

import os
import sys
from dotenv import load_dotenv

def check_environment():
    """Check if required environment variables are set"""
    load_dotenv()
    
    if not os.getenv("GROQ_API_KEY"):
        print("❌ Error: GROQ_API_KEY environment variable not set!")
        print("Please create a .env file with your Groq API key:")
        print("GROQ_API_KEY=your_api_key_here")
        print("\nGet your API key from: https://console.groq.com/")
        return False
    
    return True

def main():
    """Main startup function"""
    print("🚀 Starting Financial Document Analyzer...")
    
    # Check environment
    if not check_environment():
        sys.exit(1)
    
    try:
        # Import and run Flask app
        from app import app
        print("✅ Environment check passed")
        print("🌐 Starting Flask server...")
        print("📱 Open your browser and go to: http://localhost:5001")
        print("⏹️  Press Ctrl+C to stop the server")
        print("-" * 50)
        
        app.run(debug=True, host='0.0.0.0', port=5001)
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Please make sure all dependencies are installed:")
        print("pip install -r requirements.txt")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main() 