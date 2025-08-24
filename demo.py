#!/usr/bin/env python3
"""
Demo script for the Financial Document Analyzer
This script demonstrates how to use the application programmatically
"""

import requests
import json
import time

def test_flask_app():
    """Test the Flask application endpoints"""
    
    base_url = "http://localhost:5001"
    
    print("🧪 Testing Financial Document Analyzer Flask App")
    print("=" * 50)
    
    # Test 1: Check if the app is running
    try:
        response = requests.get(f"{base_url}/", timeout=5)
        if response.status_code == 200:
            print("✅ Main page accessible")
        else:
            print(f"❌ Main page returned status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Flask app is not running. Please start it first:")
        print("   python3 run.py")
        return False
    except Exception as e:
        print(f"❌ Error accessing main page: {e}")
        return False
    
    # Test 2: Test analysis endpoint with invalid data
    print("\n🔍 Testing analysis endpoint with invalid data...")
    try:
        response = requests.post(
            f"{base_url}/analyze",
            json={"company_symbol": "", "doc_type": "concall"},
            timeout=10
        )
        
        if response.status_code == 400:
            print("✅ Properly handles empty company symbol")
        else:
            print(f"⚠️ Expected 400, got {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error testing invalid data: {e}")
    
    # Test 3: Test analysis endpoint with valid data (this will fail without API key)
    print("\n🔍 Testing analysis endpoint with valid data...")
    try:
        response = requests.post(
            f"{base_url}/analyze",
            json={"company_symbol": "TCS", "doc_type": "concall"},
            timeout=30
        )
        
        if response.status_code == 500:
            print("✅ Properly handles API key issues (expected for demo)")
        elif response.status_code == 200:
            print("✅ Analysis completed successfully!")
            data = response.json()
            print(f"   Company: {data.get('company_symbol')}")
            print(f"   Document: {data.get('doc_type')}")
        else:
            print(f"⚠️ Unexpected status: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error testing valid data: {e}")
    
    print("\n" + "=" * 50)
    print("🎯 Demo completed!")
    print("\nTo use the application:")
    print("1. Make sure you have a GROQ_API_KEY in your .env file")
    print("2. Start the Flask app: python3 run.py")
            print("3. Open http://localhost:5001 in your browser")
    print("4. Enter a company symbol and select document type")
    print("5. Click 'Analyze' to get insights")
    
    return True

if __name__ == "__main__":
    test_flask_app() 