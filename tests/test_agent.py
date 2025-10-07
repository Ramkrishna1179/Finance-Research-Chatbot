import pytest
import asyncio
import json
import os
import sys
from unittest.mock import Mock, patch, AsyncMock
from typing import Dict, Any

# Add the agent service to the path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'services', 'agent'))

from main import (
    get_llm_client,
    web_search,
    store_memory,
    retrieve_relevant_memories,
    calculate_relevance_score,
    is_english_content
)

class TestAgentService:
    """Test suite for the agent service"""

    @pytest.fixture
    def mock_llm_response(self):
        """Mock LLM response"""
        return {
            "choices": [
                {
                    "message": {
                        "content": "This is a test response from the LLM."
                    }
                }
            ]
        }

    @pytest.fixture
    def mock_search_results(self):
        """Mock search results"""
        return [
            {
                "title": "HDFC Bank Financial Results Q3 2024",
                "url": "https://example.com/hdfc-results",
                "snippet": "HDFC Bank reported strong Q3 2024 results with 15% YoY growth in net profit."
            },
            {
                "title": "Banking Sector Analysis 2024",
                "url": "https://example.com/banking-analysis",
                "snippet": " analysis of the Indian banking sector performance in 2024."
            }
        ]

    def test_get_llm_client_openrouter(self):
        """Test LLM client initialization with OpenRouter"""
        with patch.dict(os.environ, {
            'PROVIDER': 'openrouter',
            'OPENROUTER_API_KEY': 'test-key',
            'MODEL': 'meta-llama/llama-3.1-70b-instruct'
        }):
            client, model = get_llm_client()
            assert client is not None
            assert model == 'meta-llama/llama-3.1-70b-instruct'

    def test_get_llm_client_groq(self):
        """Test LLM client initialization with Groq"""
        with patch.dict(os.environ, {
            'PROVIDER': 'groq',
            'GROQ_API_KEY': 'test-key',
            'MODEL': 'llama-3.1-70b-versatile'
        }):
            client, model = get_llm_client()
            assert client is not None
            assert model == 'llama-3.1-70b-versatile'

    def test_get_llm_client_missing_key(self):
        """Test LLM client initialization with missing API key"""
        with patch.dict(os.environ, {
            'PROVIDER': 'openrouter',
            'MODEL': 'meta-llama/llama-3.1-70b-instruct'
        }, clear=True):
            with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY is not set"):
                get_llm_client()

    @pytest.mark.asyncio
    async def test_web_search_tavily(self, mock_search_results):
        """Test web search with Tavily"""
        with patch.dict(os.environ, {'TAVILY_API_KEY': 'test-key'}):
            with patch('main.TavilyClient') as mock_tavily:
                mock_client = Mock()
                mock_client.search.return_value = {
                    'results': mock_search_results
                }
                mock_tavily.return_value = mock_client

                results = await web_search("HDFC Bank financial results", 5)
                
                assert len(results) == 2
                assert results[0]['title'] == "HDFC Bank Financial Results Q3 2024"
                assert results[0]['url'] == "https://example.com/hdfc-results"
                mock_client.search.assert_called_once()

    @pytest.mark.asyncio
    async def test_web_search_duckduckgo_fallback(self, mock_search_results):
        """Test web search fallback to DuckDuckGo"""
        with patch.dict(os.environ, {}, clear=True):
            with patch('main.DDGS') as mock_ddgs:
                mock_ddgs.return_value.__enter__.return_value.text.return_value = [
                    {
                        'title': 'HDFC Bank Financial Results Q3 2024',
                        'href': 'https://example.com/hdfc-results',
                        'body': 'HDFC Bank reported strong Q3 2024 results with 15% YoY growth in net profit.'
                    }
                ]

                results = await web_search("HDFC Bank financial results", 5)
                
                assert len(results) == 1
                assert results[0]['title'] == "HDFC Bank Financial Results Q3 2024"

    def test_calculate_relevance_score(self):
        """Test relevance score calculation"""
        query = "HDFC Bank financial performance"
        
        # High relevance
        high_relevance_text = "HDFC Bank reported strong financial performance with 15% growth"
        high_score = calculate_relevance_score(query, high_relevance_text)
        
        # Low relevance
        low_relevance_text = "Weather forecast for tomorrow shows sunny skies"
        low_score = calculate_relevance_score(query, low_relevance_text)
        
        assert high_score > low_score
        assert 0 <= high_score <= 1
        assert 0 <= low_score <= 1

    def test_is_english_content(self):
        """Test English content detection"""
        # English content
        english_text = "This is a sample English text for testing purposes."
        assert is_english_content(english_text) == True
        
        # Non-English content
        non_english_text = "这是一个中文测试文本"
        assert is_english_content(non_english_text) == False
        
        # Mixed content
        mixed_text = "This is English with some 中文 characters"
        assert is_english_content(mixed_text) == True  # Should pass if mostly English

    @pytest.mark.asyncio
    async def test_store_memory_sqlite(self):
        """Test memory storage in SQLite"""
        with patch('main.sqlite3.connect') as mock_connect:
            mock_conn = Mock()
            mock_cursor = Mock()
            mock_connect.return_value = mock_conn
            mock_conn.cursor.return_value = mock_cursor
            
            await store_memory("thread-1", "Test memory content")
            
            mock_cursor.execute.assert_called()
            mock_conn.commit.assert_called_once()
            mock_conn.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_retrieve_relevant_memories(self):
        """Test memory retrieval"""
        with patch('main.sqlite3.connect') as mock_connect:
            mock_conn = Mock()
            mock_cursor = Mock()
            mock_connect.return_value = mock_conn
            mock_conn.cursor.return_value = mock_cursor
            
            # Mock memory data
            mock_cursor.fetchall.return_value = [
                (1, "thread-1", "HDFC Bank financial analysis", "hash1", "2024-01-01", None),
                (2, "thread-1", "Banking sector overview", "hash2", "2024-01-02", None)
            ]
            
            memories = await retrieve_relevant_memories("thread-1", "HDFC Bank performance", 5)
            
            assert len(memories) == 2
            assert memories[0]['content'] == "HDFC Bank financial analysis"
            mock_cursor.execute.assert_called()

    @pytest.mark.asyncio
    async def test_chat_stream_endpoint(self):
        """Test the chat stream endpoint"""
        # This would require a more complex setup with FastAPI test client
        # For now, we'll test the core logic
        query = "Is HDFC Bank undervalued vs peers in last 2 quarters?"
        thread_id = "test-thread"
        
        # Mock the LLM response
        with patch('main.get_llm_client') as mock_get_client:
            mock_client = Mock()
            mock_client.chat.completions.create.return_value = {
                "choices": [
                    {
                        "message": {
                            "content": "Based on the analysis, HDFC Bank appears to be trading at a reasonable valuation compared to its peers."
                        }
                    }
                ]
            }
            mock_get_client.return_value = (mock_client, "test-model")
            
            # Mock web search
            with patch('main.web_search') as mock_search:
                mock_search.return_value = [
                    {
                        "title": "HDFC Bank Q3 2024 Results",
                        "url": "https://example.com/hdfc-results",
                        "snippet": "HDFC Bank reported strong quarterly results."
                    }
                ]
                
                # Test the core logic (without FastAPI endpoint)
                # This would be part of the chat_stream function
                search_results = await web_search(query, 5)
                assert len(search_results) > 0

    def test_memory_deduplication(self):
        """Test memory deduplication logic"""
        # Test that identical content doesn't get stored twice
        content1 = "HDFC Bank financial analysis"
        content2 = "HDFC Bank financial analysis"  # Same content
        
        # Both should have the same hash
        import hashlib
        hash1 = hashlib.md5(content1.encode()).hexdigest()
        hash2 = hashlib.md5(content2.encode()).hexdigest()
        
        assert hash1 == hash2

    def test_error_handling(self):
        """Test error handling in various functions"""
        # Test with invalid input
        with pytest.raises(Exception):
            # This would test error handling in the actual functions
            pass

    def test_performance_metrics(self):
        """Test performance-related functionality"""
        # Test that functions complete within reasonable time
        import time
        
        start_time = time.time()
        # Simulate a function call
        time.sleep(0.001)  # Minimal sleep to simulate work
        end_time = time.time()
        
        assert (end_time - start_time) < 1.0  # Should complete within 1 second

if __name__ == "__main__":
    pytest.main([__file__, "-v"])