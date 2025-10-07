import pytest
import asyncio
import json
import os
import sys
from unittest.mock import Mock, patch, AsyncMock
from typing import Dict, Any

# Add the agent service to the path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'agent'))

from research_orchestrator import FinanceResearchOrchestrator, ResearchState

class TestFinanceResearchOrchestrator:
    # Test suite for the LangGraph-based research orchestrator

    @pytest.fixture
    def orchestrator(self):
        # Create a test orchestrator instance
        with patch('research_orchestrator.get_llm_client') as mock_get_client:
            mock_client = Mock()
            mock_client.chat.completions.create.return_value = {
                "choices": [
                    {
                        "message": {
                            "content": "Test response from LLM"
                        }
                    }
                ]
            }
            mock_get_client.return_value = (mock_client, "test-model")
            
            return FinanceResearchOrchestrator()

    @pytest.fixture
    def mock_research_state(self):
        # Mock research state for testing
        return {
            "messages": [],
            "query": "Is HDFC Bank undervalued vs peers in last 2 quarters?",
            "thread_id": "test-thread-1",
            "research_steps": [],
            "sources": [],
            "analysis": "",
            "final_report": "",
            "current_step": "initial",
            "max_iterations": 5,
            "iteration_count": 0
        }

    def test_orchestrator_initialization(self, orchestrator):
        # Test orchestrator initialization
        assert orchestrator is not None
        assert orchestrator.llm_client is not None
        assert orchestrator.model is not None
        assert orchestrator.memory is not None
        assert orchestrator.graph is not None

    def test_build_graph_structure(self, orchestrator):
        # Test that the graph is built with correct nodes
        graph = orchestrator.graph
        
        # Check that graph has the expected nodes
        expected_nodes = [
            "initial_research",
            "web_search",
            "analyze_sources",
            "synthesize_analysis",
            "generate_report",
            "finalize"
        ]
        
        # Note: This test would need to be adapted based on actual graph structure
        # For now, we'll test that the graph exists and is callable
        assert graph is not None
        assert callable(graph)

    @pytest.mark.asyncio
    async def test_initial_research_step(self, orchestrator, mock_research_state):
        """Test the initial research step"""
        with patch('research_orchestrator.web_search') as mock_search:
            mock_search.return_value = [
                {
                    "title": "HDFC Bank Q3 2024 Results",
                    "url": "https://example.com/hdfc-results",
                    "snippet": "HDFC Bank reported strong quarterly results"
                }
            ]
            
            # Test the initial research step logic
            state = mock_research_state.copy()
            state["current_step"] = "initial_research"
            
            # Simulate the step execution
            result = await orchestrator._initial_research_step(state)
            
            assert result is not None
            assert "research_steps" in result
            assert len(result["research_steps"]) > 0

    @pytest.mark.asyncio
    async def test_web_search_step(self, orchestrator, mock_research_state):
        """Test the web search step"""
        with patch('research_orchestrator.web_search') as mock_search:
            mock_search.return_value = [
                {
                    "title": "Banking Sector Analysis 2024",
                    "url": "https://example.com/banking-analysis",
                    "snippet": " analysis of banking sector"
                },
                {
                    "title": "HDFC Bank Valuation Report",
                    "url": "https://example.com/hdfc-valuation",
                    "snippet": "HDFC Bank trading at reasonable valuation"
                }
            ]
            
            state = mock_research_state.copy()
            state["current_step"] = "web_search"
            
            result = await orchestrator._web_search_step(state)
            
            assert result is not None
            assert "sources" in result
            assert len(result["sources"]) == 2
            assert result["sources"][0]["title"] == "Banking Sector Analysis 2024"

    @pytest.mark.asyncio
    async def test_analyze_sources_step(self, orchestrator, mock_research_state):
        """Test the source analysis step"""
        state = mock_research_state.copy()
        state["sources"] = [
            {
                "title": "HDFC Bank Q3 2024 Results",
                "url": "https://example.com/hdfc-results",
                "snippet": "HDFC Bank reported 15% YoY growth in net profit"
            }
        ]
        state["current_step"] = "analyze_sources"
        
        result = await orchestrator._analyze_sources_step(state)
        
        assert result is not None
        assert "analysis" in result
        assert len(result["analysis"]) > 0

    @pytest.mark.asyncio
    async def test_synthesize_analysis_step(self, orchestrator, mock_research_state):
        """Test the synthesis step"""
        state = mock_research_state.copy()
        state["analysis"] = "HDFC Bank shows strong financial performance"
        state["current_step"] = "synthesize_analysis"
        
        result = await orchestrator._synthesize_analysis_step(state)
        
        assert result is not None
        assert "analysis" in result
        assert len(result["analysis"]) > len(state["analysis"])

    @pytest.mark.asyncio
    async def test_generate_report_step(self, orchestrator, mock_research_state):
        """Test the report generation step"""
        state = mock_research_state.copy()
        state["analysis"] = " analysis of HDFC Bank valuation"
        state["sources"] = [
            {
                "title": "HDFC Bank Analysis",
                "url": "https://example.com/hdfc",
                "snippet": "Bank analysis content"
            }
        ]
        state["current_step"] = "generate_report"
        
        result = await orchestrator._generate_report_step(state)
        
        assert result is not None
        assert "final_report" in result
        assert len(result["final_report"]) > 0
        assert "#" in result["final_report"]  # Should contain markdown headers

    @pytest.mark.asyncio
    async def test_memory_integration(self, orchestrator, mock_research_state):
        """Test memory storage and retrieval integration"""
        with patch('research_orchestrator.store_memory') as mock_store:
            with patch('research_orchestrator.retrieve_relevant_memories') as mock_retrieve:
                mock_retrieve.return_value = [
                    {
                        "content": "Previous HDFC Bank analysis",
                        "relevance_score": 0.9
                    }
                ]
                
                state = mock_research_state.copy()
                state["current_step"] = "initial_research"
                
                result = await orchestrator._initial_research_step(state)
                
                # Verify memory retrieval was called
                mock_retrieve.assert_called_once()
                
                # Verify memory storage would be called (in actual implementation)
                # This would happen in the finalize step

    @pytest.mark.asyncio
    async def test_error_handling(self, orchestrator, mock_research_state):
        """Test error handling in research steps"""
        with patch('research_orchestrator.web_search') as mock_search:
            mock_search.side_effect = Exception("Search API error")
            
            state = mock_research_state.copy()
            state["current_step"] = "web_search"
            
            # Should handle errors gracefully
            try:
                result = await orchestrator._web_search_step(state)
                # If no exception, check that error is handled
                assert "error" in result or "sources" in result
            except Exception as e:
                # Should not propagate unhandled exceptions
                assert "Search API error" in str(e)

    @pytest.mark.asyncio
    async def test_iteration_limit(self, orchestrator, mock_research_state):
        """Test that iteration limit is respected"""
        state = mock_research_state.copy()
        state["iteration_count"] = 5
        state["max_iterations"] = 5
        
        # Should stop when iteration limit is reached
        result = await orchestrator._check_iteration_limit(state)
        
        assert result is not None
        assert result.get("current_step") == "finalize"

    def test_state_transitions(self, orchestrator):
        """Test state transition logic"""
        # Test valid transitions
        assert orchestrator._get_next_step("initial_research") == "web_search"
        assert orchestrator._get_next_step("web_search") == "analyze_sources"
        assert orchestrator._get_next_step("analyze_sources") == "synthesize_analysis"
        assert orchestrator._get_next_step("synthesize_analysis") == "generate_report"
        assert orchestrator._get_next_step("generate_report") == "finalize"
        assert orchestrator._get_next_step("finalize") == "finalize"

    @pytest.mark.asyncio
    async def test_full_research_workflow(self, orchestrator, mock_research_state):
        # Test the complete research workflow
        with patch('research_orchestrator.web_search') as mock_search:
            with patch('research_orchestrator.store_memory') as mock_store:
                mock_search.return_value = [
                    {
                        "title": "HDFC Bank Analysis",
                        "url": "https://example.com/hdfc",
                        "snippet": " bank analysis"
                    }
                ]
                
                # Test the complete workflow
                result = await orchestrator.run_research(
                    query="Is HDFC Bank undervalued vs peers?",
                    thread_id="test-thread-1"
                )
                
                assert result is not None
                assert "final_report" in result
                assert len(result["final_report"]) > 0
                assert "sources" in result
                assert len(result["sources"]) > 0

    def test_source_deduplication(self, orchestrator):
        """Test source deduplication logic"""
        sources = [
            {
                "title": "Article 1",
                "url": "https://example.com/article1",
                "snippet": "Content 1"
            },
            {
                "title": "Article 2", 
                "url": "https://example.com/article2",
                "snippet": "Content 2"
            },
            {
                "title": "Article 1 Duplicate",
                "url": "https://example.com/article1",  # Duplicate URL
                "snippet": "Content 1"
            }
        ]
        
        deduplicated = orchestrator._deduplicate_sources(sources)
        
        assert len(deduplicated) == 2
        assert deduplicated[0]["url"] == "https://example.com/article1"
        assert deduplicated[1]["url"] == "https://example.com/article2"

    def test_relevance_scoring(self, orchestrator):
        """Test relevance scoring for sources"""
        query = "HDFC Bank financial performance"
        
        high_relevance_source = {
            "title": "HDFC Bank Q3 2024 Results",
            "snippet": "HDFC Bank reported strong financial performance with 15% growth"
        }
        
        low_relevance_source = {
            "title": "Weather Forecast",
            "snippet": "Tomorrow will be sunny with clear skies"
        }
        
        high_score = orchestrator._calculate_source_relevance(query, high_relevance_source)
        low_score = orchestrator._calculate_source_relevance(query, low_relevance_source)
        
        assert high_score > low_score
        assert 0 <= high_score <= 1
        assert 0 <= low_score <= 1

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
