import pytest
import requests
import json
import time
import os
from typing import Dict, Any

class TestBackendAPI:
    """Test suite for the backend API"""

    @pytest.fixture
    def base_url(self):
        """Base URL for the API"""
        return "http://localhost:3001"

    @pytest.fixture
    def agent_url(self):
        """Agent service URL"""
        return "http://localhost:8000"

    @pytest.fixture
    def test_user(self):
        """Test user data"""
        return {
            "email": "test@example.com",
            "password": "password123"
        }

    @pytest.fixture
    def auth_token(self, base_url, test_user):
        """Get authentication token for tests"""
        # Register user
        register_response = requests.post(
            f"{base_url}/auth/register",
            json=test_user
        )
        
        if register_response.status_code == 201:
            return register_response.json()["token"]
        elif register_response.status_code == 400 and "already exists" in register_response.text:
            # User already exists, try to login
            login_response = requests.post(
                f"{base_url}/auth/login",
                json=test_user
            )
            if login_response.status_code == 200:
                return login_response.json()["token"]
        
        raise Exception("Failed to get authentication token")

    def test_health_check(self, base_url):
        """Test basic health check"""
        response = requests.get(f"{base_url}/")
        assert response.status_code == 200

    def test_agent_health_check(self, agent_url):
        """Test agent service health check"""
        response = requests.get(f"{agent_url}/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    def test_user_registration(self, base_url, test_user):
        """Test user registration"""
        # Use a unique email for this test
        unique_user = {
            "email": f"test_{int(time.time())}@example.com",
            "password": "password123"
        }
        
        response = requests.post(
            f"{base_url}/auth/register",
            json=unique_user
        )
        
        assert response.status_code == 201
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == unique_user["email"]

    def test_user_login(self, base_url, test_user):
        """Test user login"""
        response = requests.post(
            f"{base_url}/auth/login",
            json=test_user
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == test_user["email"]

    def test_invalid_login(self, base_url):
        """Test invalid login credentials"""
        invalid_user = {
            "email": "nonexistent@example.com",
            "password": "wrongpassword"
        }
        
        response = requests.post(
            f"{base_url}/auth/login",
            json=invalid_user
        )
        
        assert response.status_code == 401

    def test_thread_creation(self, base_url, auth_token):
        """Test thread creation"""
        thread_data = {
            "title": "Test Thread"
        }
        
        response = requests.post(
            f"{base_url}/threads",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=thread_data
        )
        
        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["title"] == thread_data["title"]
        return data["id"]

    def test_thread_listing(self, base_url, auth_token):
        """Test thread listing"""
        response = requests.get(
            f"{base_url}/threads",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_thread_details(self, base_url, auth_token):
        """Test getting thread details"""
        # First create a thread
        thread_id = self.test_thread_creation(base_url, auth_token)
        
        response = requests.get(
            f"{base_url}/threads/{thread_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == thread_id

    def test_message_creation(self, base_url, auth_token):
        """Test message creation"""
        # First create a thread
        thread_id = self.test_thread_creation(base_url, auth_token)
        
        message_data = {
            "content": "Test message content"
        }
        
        response = requests.post(
            f"{base_url}/messages/{thread_id}/user",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=message_data
        )
        
        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["content"] == message_data["content"]
        assert data["role"] == "user"

    def test_message_listing(self, base_url, auth_token):
        """Test message listing"""
        # First create a thread and message
        thread_id = self.test_thread_creation(base_url, auth_token)
        self.test_message_creation(base_url, auth_token)
        
        response = requests.get(
            f"{base_url}/messages/{thread_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_unauthorized_access(self, base_url):
        """Test unauthorized access to protected endpoints"""
        response = requests.get(
            f"{base_url}/threads"
        )
        
        assert response.status_code == 401

    def test_invalid_token(self, base_url):
        """Test access with invalid token"""
        response = requests.get(
            f"{base_url}/threads",
            headers={"Authorization": "Bearer invalid-token"}
        )
        
        assert response.status_code == 401

    def test_chat_streaming(self, base_url, auth_token):
        """Test chat streaming endpoint"""
        # First create a thread
        thread_id = self.test_thread_creation(base_url, auth_token)
        
        chat_data = {
            "query": "What is the current status of HDFC Bank stock?"
        }
        
        response = requests.post(
            f"{base_url}/agent/threads/{thread_id}/stream",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=chat_data,
            stream=True
        )
        
        # Check that we get a streaming response
        assert response.status_code == 200
        assert response.headers.get('content-type', '').startswith('text/event-stream')
        
        # Check that we receive some data
        content = ""
        for chunk in response.iter_content(chunk_size=1024, decode_unicode=True):
            if chunk:
                content += chunk
                if len(content) > 100:  # Stop after receiving some content
                    break
        
        assert len(content) > 0

    def test_error_handling(self, base_url, auth_token):
        """Test error handling for invalid requests"""
        # Test invalid thread ID
        response = requests.get(
            f"{base_url}/threads/invalid-id",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 400

    def test_cors_headers(self, base_url):
        """Test CORS headers"""
        response = requests.options(
            f"{base_url}/threads",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET"
            }
        )
        
        assert response.status_code == 200
        assert "Access-Control-Allow-Origin" in response.headers

    def test_rate_limiting(self, base_url, auth_token):
        """Test rate limiting (if implemented)"""
        # Make multiple rapid requests
        for i in range(10):
            response = requests.get(
                f"{base_url}/threads",
                headers={"Authorization": f"Bearer {auth_token}"}
            )
            # Should not be rate limited for normal usage
            assert response.status_code in [200, 429]

    def test_data_validation(self, base_url, auth_token):
        """Test data validation"""
        # Test invalid email format
        invalid_user = {
            "email": "invalid-email",
            "password": "password123"
        }
        
        response = requests.post(
            f"{base_url}/auth/register",
            json=invalid_user
        )
        
        # Should return validation error
        assert response.status_code in [400, 422]

    def test_concurrent_requests(self, base_url, auth_token):
        """Test concurrent request handling"""
        import threading
        import queue
        
        results = queue.Queue()
        
        def make_request():
            try:
                response = requests.get(
                    f"{base_url}/threads",
                    headers={"Authorization": f"Bearer {auth_token}"}
                )
                results.put(response.status_code)
            except Exception as e:
                results.put(str(e))
        
        # Start multiple threads
        threads = []
        for i in range(5):
            thread = threading.Thread(target=make_request)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Check results
        while not results.empty():
            result = results.get()
            assert result == 200

    def test_memory_usage(self, base_url, auth_token):
        """Test memory usage with large requests"""
        # Create a thread with a long title
        long_title = "A" * 1000  # 1000 character title
        
        thread_data = {
            "title": long_title
        }
        
        response = requests.post(
            f"{base_url}/threads",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=thread_data
        )
        
        assert response.status_code == 201

    def test_unicode_support(self, base_url, auth_token):
        """Test Unicode character support"""
        unicode_content = "测试消息 with emoji  and special chars ñáéíóú"
        
        # Create a thread
        thread_id = self.test_thread_creation(base_url, auth_token)
        
        message_data = {
            "content": unicode_content
        }
        
        response = requests.post(
            f"{base_url}/messages/{thread_id}/user",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=message_data
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["content"] == unicode_content

if __name__ == "__main__":
    pytest.main([__file__, "-v"])