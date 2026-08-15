#!/usr/bin/env python3
"""
Detailed error analysis for load test failures.
"""

import requests
import json

BACKEND_URL = "http://localhost:8001"

def test_suggest():
    """Test /suggest endpoint."""
    print("\n🔍 Testing /suggest endpoint...")
    data = {"term": "pharmacy"}
    
    for i in range(3):
        try:
            response = requests.post(f"{BACKEND_URL}/suggest", json=data, timeout=5)
            print(f"\n  Attempt {i+1}:")
            print(f"    Status: {response.status_code}")
            print(f"    Response: {response.text[:200]}")
        except Exception as e:
            print(f"  Error: {e}")

def test_geocode():
    """Test /geocode endpoint."""
    print("\n🔍 Testing /geocode endpoint...")
    data = {"address": "123 Main St, Princeton, TX"}
    
    for i in range(3):
        try:
            response = requests.post(f"{BACKEND_URL}/geocode", json=data, timeout=5)
            print(f"\n  Attempt {i+1}:")
            print(f"    Status: {response.status_code}")
            print(f"    Response: {response.text[:200]}")
        except Exception as e:
            print(f"  Error: {e}")

if __name__ == "__main__":
    test_suggest()
    test_geocode()
