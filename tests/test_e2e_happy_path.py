import pytest
import requests
import json
import time
import asyncio
from typing import Dict, Any, List

class TestE2EHappyPath:
    # E2E happy path tests

    @pytest.fixture
    def base_url(self):
        # Base URL for the backend API
        return "http://localhost:3001"

    @pytest.fixture
    def agent_url(self):
        # Agent service URL
        return "http://localhost:8000"

    @pytest.fixture
    def frontend_url(self):
        # Frontend URL
        return "http://localhost:3000"

    @pytest.fixture
    def test_user(self):
        # Test user data
        return {
            "email": f"test_{int(time.time())}@example.com",
            "password": "password123"
        }

    @pytest.fixture
    def auth_token(self, base_url, test_user):
        # Get authentication token for tests
        # Register user
        register_response = requests.post(
            f"{base_url}/auth/register",
            json=test_user
        )
        
        if register_response.status_code == 201:
            return register_response.json()["token"]
        else:
            raise Exception(f"Failed to register user: {register_response.text}")

    @pytest.fixture
    def thread_id(self, base_url, auth_token):
        # Create a test thread
        thread_data = {
            "title": "HDFC Bank Analysis Test"
        }
        
        response = requests.post(
            f"{base_url}/threads",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=thread_data
        )
        
        if response.status_code == 201:
            return response.json()["id"]
        else:
            raise Exception(f"Failed to create thread: {response.text}")

    def test_01_service_health_checks(self, base_url, agent_url, frontend_url):
        # Test that all services are healthy
        # Backend health
        response = requests.get(f"{base_url}/")
        assert response.status_code == 200
        
        # Agent health
        response = requests.get(f"{agent_url}/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        
        # Frontend health
        response = requests.get(frontend_url)
        assert response.status_code == 200

    def test_02_user_registration_and_login(self, base_url, test_user):
        # Test complete user registration and login flow
        # Register user
        register_response = requests.post(
            f"{base_url}/auth/register",
            json=test_user
        )
        
        assert register_response.status_code == 201
        register_data = register_response.json()
        assert "token" in register_data
        assert "user" in register_data
        assert register_data["user"]["email"] == test_user["email"]
        
        # Login user
        login_response = requests.post(
            f"{base_url}/auth/login",
            json=test_user
        )
        
        assert login_response.status_code == 200
        login_data = login_response.json()
        assert "token" in login_data
        assert "user" in login_data
        assert login_data["user"]["email"] == test_user["email"]

    def test_03_thread_management(self, base_url, auth_token):
        # Test thread creation, listing, and retrieval
        # Create thread
        thread_data = {
            "title": "Test Research Thread"
        }
        
        create_response = requests.post(
            f"{base_url}/threads",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=thread_data
        )
        
        assert create_response.status_code == 201
        thread = create_response.json()
        assert "id" in thread
        assert thread["title"] == thread_data["title"]
        thread_id = thread["id"]
        
        # List threads
        list_response = requests.get(
            f"{base_url}/threads",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert list_response.status_code == 200
        threads = list_response.json()
        assert isinstance(threads, list)
        assert len(threads) > 0
        assert any(t["id"] == thread_id for t in threads)
        
        # Get thread details
        detail_response = requests.get(
            f"{base_url}/threads/{thread_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert detail_response.status_code == 200
        thread_detail = detail_response.json()
        assert thread_detail["id"] == thread_id
        assert "messages" in thread_detail

    def test_04_message_management(self, base_url, auth_token, thread_id):
        # Test message creation and retrieval
        # Add user message
        message_data = {
            "content": "What is the current state of HDFC Bank's financial performance?"
        }
        
        message_response = requests.post(
            f"{base_url}/messages/{thread_id}/user",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=message_data
        )
        
        assert message_response.status_code == 201
        message = message_response.json()
        assert "id" in message
        assert message["content"] == message_data["content"]
        assert message["role"] == "user"
        assert message["threadId"] == thread_id
        
        # List messages
        messages_response = requests.get(
            f"{base_url}/messages/{thread_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert messages_response.status_code == 200
        messages = messages_response.json()
        assert isinstance(messages, list)
        assert len(messages) > 0
        assert messages[0]["content"] == message_data["content"]

    def test_05_agent_research_workflow(self, base_url, auth_token, thread_id):
        # Test the complete agent research workflow
        # Start research query
        research_query = "Is HDFC Bank undervalued vs peers in last 2 quarters? Provide detailed analysis with sources."
        
        # Add user message
        message_data = {
            "content": research_query
        }
        
        message_response = requests.post(
            f"{base_url}/messages/{thread_id}/user",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=message_data
        )
        
        assert message_response.status_code == 201
        
        # Start agent research
        chat_data = {
            "query": research_query
        }
        
        stream_response = requests.post(
            f"{base_url}/agent/threads/{thread_id}/stream",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=chat_data,
            stream=True
        )
        
        assert stream_response.status_code == 200
        assert stream_response.headers.get('content-type', '').startswith('text/event-stream')
        
        # Collect streaming response
        content = ""
        thinking_content = ""
        final_answer = ""
        
        for chunk in stream_response.iter_content(chunk_size=1024, decode_unicode=True):
            if chunk:
                content += chunk
                if "data: " in chunk:
                    try:
                        data = json.loads(chunk.replace("data: ", ""))
                        if data.get("type") == "thinking":
                            thinking_content += data.get("content", "")
                        elif data.get("type") == "answer":
                            final_answer += data.get("content", "")
                    except json.JSONDecodeError:
                        pass
                
                # Stop after receiving substantial content
                if len(content) > 5000:
                    break
        
        # Verify streaming response
        assert len(content) > 0
        assert len(final_answer) > 0
        
        # Wait for processing to complete
        time.sleep(5)
        
        # Check that assistant message was added
        messages_response = requests.get(
            f"{base_url}/messages/{thread_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert messages_response.status_code == 200
        messages = messages_response.json()
        
        # Should have user message and assistant response
        assert len(messages) >= 2
        assistant_messages = [m for m in messages if m["role"] == "assistant"]
        assert len(assistant_messages) > 0
        
        # Check for thinking trace
        assistant_message = assistant_messages[0]
        if assistant_message.get("trace"):
            assert len(assistant_message["trace"]) > 0

    def test_06_source_management(self, base_url, auth_token, thread_id):
        # Test source collection and management
        # Wait for sources to be collected
        time.sleep(10)
        
        # Get sources for the thread
        sources_response = requests.get(
            f"{base_url}/sources/thread/{thread_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert sources_response.status_code == 200
        sources = sources_response.json()
        assert isinstance(sources, list)
        
        # Should have sources from the research
        if len(sources) > 0:
            source = sources[0]
            assert "id" in source
            assert "url" in source
            assert "title" in source
            assert "snippet" in source
            assert "relevanceScore" in source

    def test_07_report_generation(self, base_url, auth_token, thread_id):
        # Test report generation and export
        # Generate markdown report
        markdown_response = requests.get(
            f"{base_url}/agent/threads/{thread_id}/report",
            headers={"Authorization": f"Bearer {auth_token}"},
            params={"format": "markdown"}
        )
        
        assert markdown_response.status_code == 200
        markdown_report = markdown_response.text
        
        # Verify markdown report structure
        assert "#" in markdown_report  # Should have headers
        assert "## Sources" in markdown_report  # Should have sources section
        assert "http" in markdown_report  # Should have URLs
        
        # Generate HTML report
        html_response = requests.get(
            f"{base_url}/agent/threads/{thread_id}/report",
            headers={"Authorization": f"Bearer {auth_token}"},
            params={"format": "html"}
        )
        
        assert html_response.status_code == 200
        html_report = html_response.text
        
        # Verify HTML report structure
        assert "<html>" in html_report
        assert "<h1>" in html_report
        assert "<a href=" in html_report

    def test_08_memory_persistence(self, base_url, auth_token, thread_id):
        # Test memory persistence across sessions
        # Add another message to test memory
        follow_up_message = {
            "content": "Can you provide more details about HDFC Bank's peer comparison?"
        }
        
        message_response = requests.post(
            f"{base_url}/messages/{thread_id}/user",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=follow_up_message
        )
        
        assert message_response.status_code == 201
        
        # Start follow-up research
        chat_data = {
            "query": follow_up_message["content"]
        }
        
        stream_response = requests.post(
            f"{base_url}/agent/threads/{thread_id}/stream",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=chat_data,
            stream=True
        )
        
        assert stream_response.status_code == 200
        
        # Collect response
        content = ""
        for chunk in stream_response.iter_content(chunk_size=1024, decode_unicode=True):
            if chunk:
                content += chunk
                if len(content) > 2000:
                    break
        
        assert len(content) > 0

    def test_09_concurrent_requests(self, base_url, auth_token):
        # Test handling of concurrent requests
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
        
        # Start multiple concurrent requests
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

    def test_10_error_handling(self, base_url, auth_token):
        # Test error handling for various scenarios
        # Test invalid thread ID
        response = requests.get(
            f"{base_url}/threads/invalid-thread-id",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 400
        
        # Test unauthorized access
        response = requests.get(f"{base_url}/threads")
        assert response.status_code == 401
        
        # Test invalid token
        response = requests.get(
            f"{base_url}/threads",
            headers={"Authorization": "Bearer invalid-token"}
        )
        assert response.status_code == 401

    def test_11_data_validation(self, base_url):
        # Test data validation
        # Test invalid email format
        invalid_user = {
            "email": "invalid-email-format",
            "password": "password123"
        }
        
        response = requests.post(
            f"{base_url}/auth/register",
            json=invalid_user
        )
        
        assert response.status_code in [400, 422]
        
        # Test missing required fields
        incomplete_user = {
            "email": "test@example.com"
            # Missing password
        }
        
        response = requests.post(
            f"{base_url}/auth/register",
            json=incomplete_user
        )
        
        assert response.status_code in [400, 422]

    def test_12_performance_metrics(self, base_url, auth_token, thread_id):
        # Test performance under load
        start_time = time.time()
        
        # Make multiple rapid requests
        for i in range(10):
            response = requests.get(
                f"{base_url}/threads/{thread_id}",
                headers={"Authorization": f"Bearer {auth_token}"}
            )
            assert response.status_code == 200
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Should complete within reasonable time (10 seconds for 10 requests)
        assert total_time < 10.0

    def test_13_unicode_support(self, base_url, auth_token, thread_id):
        # Test Unicode character support
        unicode_message = {
            "content": "测试消息 with emoji  and special chars ñáéíóú"
        }
        
        response = requests.post(
            f"{base_url}/messages/{thread_id}/user",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=unicode_message
        )
        
        assert response.status_code == 201
        message = response.json()
        assert message["content"] == unicode_message["content"]

    def test_14_cors_configuration(self, base_url):
        # Test CORS configuration
        response = requests.options(
            f"{base_url}/threads",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET"
            }
        )
        
        assert response.status_code == 200
        assert "Access-Control-Allow-Origin" in response.headers

    def test_15_complete_happy_path(self, base_url, auth_token):
        # Test the complete happy path from registration to report generation
        # This test combines all the above tests into one comprehensive flow
        
        # 1. Create thread
        thread_data = {"title": " Happy Path Test"}
        thread_response = requests.post(
            f"{base_url}/threads",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=thread_data
        )
        assert thread_response.status_code == 201
        thread_id = thread_response.json()["id"]
        
        # 2. Add research query
        query = "Is HDFC Bank undervalued vs peers in last 2 quarters? Provide detailed analysis with sources."
        message_data = {"content": query}
        message_response = requests.post(
            f"{base_url}/messages/{thread_id}/user",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=message_data
        )
        assert message_response.status_code == 201
        
        # 3. Start research
        chat_data = {"query": query}
        stream_response = requests.post(
            f"{base_url}/agent/threads/{thread_id}/stream",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=chat_data,
            stream=True
        )
        assert stream_response.status_code == 200
        
        # 4. Wait for completion
        time.sleep(15)
        
        # 5. Verify messages
        messages_response = requests.get(
            f"{base_url}/messages/{thread_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert messages_response.status_code == 200
        messages = messages_response.json()
        assert len(messages) >= 2
        
        # 6. Verify sources
        sources_response = requests.get(
            f"{base_url}/sources/thread/{thread_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert sources_response.status_code == 200
        sources = sources_response.json()
        # Sources may or may not be present depending on research results
        
        # 7. Generate report
        report_response = requests.get(
            f"{base_url}/agent/threads/{thread_id}/report",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert report_response.status_code == 200
        report = report_response.text
        assert len(report) > 0
        
        print(f"  happy path test passed!")
        print(f"   Thread ID: {thread_id}")
        print(f"   Messages: {len(messages)}")
        print(f"   Sources: {len(sources)}")
        print(f"   Report length: {len(report)} characters")

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
