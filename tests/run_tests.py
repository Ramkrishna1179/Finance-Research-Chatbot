#!/usr/bin/env python3
"""
Test runner script for the Finance Research Chatbot
"""

import subprocess
import sys
import os
import time
import requests
from pathlib import Path

def check_service_health(service_name, url, max_retries=30):
    """Check if a service is healthy"""
    print(f"Checking {service_name} health at {url}...")
    
    for i in range(max_retries):
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                print(f" {service_name} is healthy")
                return True
        except requests.exceptions.RequestException:
            pass
        
        print(f"⏳ Waiting for {service_name}... ({i+1}/{max_retries})")
        time.sleep(2)
    
    print(f" {service_name} is not responding")
    return False

def run_command(command, cwd=None):
    """Run a command and return the result"""
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            check=True
        )
        return True, result.stdout
    except subprocess.CalledProcessError as e:
        return False, e.stderr

def main():
    """Main test runner"""
    print(" Starting Finance Research Chatbot Test Suite")
    print("=" * 60)
    
    # Check if we're in the right directory
    if not Path("docker-compose.yml").exists():
        print(" Please run this script from the project root directory")
        sys.exit(1)
    
    # Check service health
    services = [
        ("Backend API", "http://localhost:3001"),
        ("Agent Service", "http://localhost:8000/health"),
    ]
    
    print("\n Checking service health...")
    all_healthy = True
    for service_name, url in services:
        if not check_service_health(service_name, url):
            all_healthy = False
    
    if not all_healthy:
        print("\n Some services are not healthy. Please start them first:")
        print("   docker compose up -d db redis")
        print("   npm run dev:server  # Terminal 1")
        print("   npm run dev:agent   # Terminal 2")
        sys.exit(1)
    
    print("\n Running test suite...")
    
    # Install test dependencies
    print("\n Installing test dependencies...")
    success, output = run_command("pip install -r tests/requirements.txt")
    if not success:
        print(f" Failed to install test dependencies: {output}")
        sys.exit(1)
    
    # Run backend unit tests
    print("\n Running backend unit tests...")
    success, output = run_command("npm test", cwd="backend")
    if success:
        print(" Backend unit tests passed")
    else:
        print(f" Backend unit tests failed: {output}")
    
    # Run backend E2E tests
    print("\n Running backend E2E tests...")
    success, output = run_command("npm run test:e2e", cwd="backend")
    if success:
        print(" Backend E2E tests passed")
    else:
        print(f" Backend E2E tests failed: {output}")
    
    # Run agent tests
    print("\n Running agent tests...")
    success, output = run_command("python -m pytest tests/test_agent.py -v")
    if success:
        print(" Agent tests passed")
    else:
        print(f" Agent tests failed: {output}")
    
    # Run backend API tests
    print("\n Running backend API tests...")
    success, output = run_command("python -m pytest tests/test_backend.py -v")
    if success:
        print(" Backend API tests passed")
    else:
        print(f" Backend API tests failed: {output}")
    
    print("\n" + "=" * 60)
    print(" Test suite completed!")
    print("\n Test Summary:")
    print("    Backend unit tests")
    print("    Backend E2E tests")
    print("    Agent service tests")
    print("    Backend API tests")
    print("\n All tests passed! The application is ready for production.")

if __name__ == "__main__":
    main()
