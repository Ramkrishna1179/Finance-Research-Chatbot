"""
Research Orchestrator using LangGraph for deep finance research
"""

import json
import asyncio
from typing import Dict, List, Any, Optional, TypedDict, Annotated
from datetime import datetime
import operator

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver

from main import (
    get_llm_client,
    web_search,
    store_memory,
    retrieve_relevant_memories,
    calculate_relevance_score,
    is_english_content
)

class ResearchState(TypedDict):
    """State for the research orchestration"""
    messages: Annotated[list, add_messages]
    query: str
    thread_id: str
    research_steps: List[Dict[str, Any]]
    sources: List[Dict[str, Any]]
    analysis: str
    final_report: str
    current_step: str
    max_iterations: int
    iteration_count: int

class FinanceResearchOrchestrator:
    """Deep finance research orchestrator using LangGraph"""
    
    def __init__(self):
        self.llm_client, self.model = get_llm_client()
        self.memory = MemorySaver()
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the research orchestration graph"""
        workflow = StateGraph(ResearchState)
        
        # Add nodes
        workflow.add_node("analyze_query", self._analyze_query)
        workflow.add_node("search_sources", self._search_sources)
        workflow.add_node("evaluate_sources", self._evaluate_sources)
        workflow.add_node("deep_analysis", self._deep_analysis)
        workflow.add_node("synthesize_findings", self._synthesize_findings)
        workflow.add_node("generate_report", self._generate_report)
        workflow.add_node("check_completion", self._check_completion)
        
        # Define the flow
        workflow.set_entry_point("analyze_query")
        
        workflow.add_edge("analyze_query", "search_sources")
        workflow.add_edge("search_sources", "evaluate_sources")
        workflow.add_edge("evaluate_sources", "deep_analysis")
        workflow.add_edge("deep_analysis", "synthesize_findings")
        workflow.add_edge("synthesize_findings", "check_completion")
        
        # Conditional edges
        workflow.add_conditional_edges(
            "check_completion",
            self._should_continue,
            {
                "continue": "search_sources",
                "complete": "generate_report",
                "end": END
            }
        )
        
        workflow.add_edge("generate_report", END)
        
        return workflow.compile(checkpointer=self.memory)
    
    async def _analyze_query(self, state: ResearchState) -> ResearchState:
        """Analyze the research query and plan the approach"""
        query = state["query"]
        thread_id = state["thread_id"]
        
        # Retrieve relevant memories
        memories = retrieve_relevant_memories(thread_id, query, 5)
        memory_context = "\n".join([m["content"] for m in memories]) if memories else "No relevant memories found."
        
        analysis_prompt = f"""
        You are a financial research analyst. Analyze the following query and create a research plan:
        
        Query: {query}
        
        Relevant Context from Previous Research:
        {memory_context}
        
        Create a detailed research plan that includes:
        1. Key research questions to answer
        2. Specific data points needed
        3. Sources to investigate
        4. Analysis methodology
        5. Expected deliverables
        
        Respond in JSON format with the following structure:
        {{
            "research_questions": ["question1", "question2", ...],
            "data_points": ["data1", "data2", ...],
            "sources_to_investigate": ["source1", "source2", ...],
            "methodology": "detailed methodology",
            "deliverables": ["deliverable1", "deliverable2", ...]
        }}
        """
        
        try:
            response = self.llm_client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": analysis_prompt}],
                temperature=0.3
            )
            
            analysis_result = response.choices[0].message.content
            
            # Parse JSON response
            try:
                analysis_data = json.loads(analysis_result)
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                analysis_data = {
                    "research_questions": [query],
                    "data_points": ["financial metrics", "peer comparison", "market trends"],
                    "sources_to_investigate": ["financial reports", "market data", "analyst reports"],
                    "methodology": "comprehensive financial analysis",
                    "deliverables": ["analysis report", "recommendations"]
                }
            
            state["research_steps"].append({
                "step": "query_analysis",
                "timestamp": datetime.utcnow().isoformat(),
                "result": analysis_data
            })
            
            state["current_step"] = "query_analyzed"
            
        except Exception as e:
            print(f"Query analysis failed: {e}")
            state["research_steps"].append({
                "step": "query_analysis",
                "timestamp": datetime.utcnow().isoformat(),
                "error": str(e)
            })
        
        return state
    
    async def _search_sources(self, state: ResearchState) -> ResearchState:
        """Search for relevant sources"""
        query = state["query"]
        research_steps = state["research_steps"]
        
        # Get research questions from analysis
        search_queries = [query]
        if research_steps and "query_analysis" in [step["step"] for step in research_steps]:
            analysis = research_steps[-1]["result"]
            if "research_questions" in analysis:
                search_queries.extend(analysis["research_questions"][:3])  # Limit to 3 additional queries
        
        all_sources = []
        
        for search_query in search_queries:
            try:
                sources = await web_search(search_query, 5)
                all_sources.extend(sources)
            except Exception as e:
                print(f"Search failed for query '{search_query}': {e}")
        
        # Deduplicate sources
        seen_urls = set()
        unique_sources = []
        for source in all_sources:
            if source["url"] not in seen_urls:
                seen_urls.add(source["url"])
                unique_sources.append(source)
        
        state["sources"] = unique_sources[:10]  # Limit to 10 sources
        state["current_step"] = "sources_searched"
        
        return state
    
    async def _evaluate_sources(self, state: ResearchState) -> ResearchState:
        """Evaluate and filter sources for relevance"""
        sources = state["sources"]
        query = state["query"]
        
        evaluated_sources = []
        
        for source in sources:
            # Calculate relevance score
            relevance_score = calculate_relevance_score(query, source["title"] + " " + source.get("snippet", ""))
            
            # Check if content is in English
            is_english = is_english_content(source["title"] + " " + source.get("snippet", ""))
            
            if relevance_score > 0.3 and is_english:
                source["relevance_score"] = relevance_score
                source["is_english"] = is_english
                evaluated_sources.append(source)
        
        # Sort by relevance score
        evaluated_sources.sort(key=lambda x: x["relevance_score"], reverse=True)
        
        state["sources"] = evaluated_sources[:5]  # Keep top 5 most relevant sources
        state["current_step"] = "sources_evaluated"
        
        return state
    
    async def _deep_analysis(self, state: ResearchState) -> ResearchState:
        """Perform deep analysis using the sources"""
        sources = state["sources"]
        query = state["query"]
        thread_id = state["thread_id"]
        
        # Prepare source context
        source_context = "\n\n".join([
            f"Source {i+1}: {source['title']}\nURL: {source['url']}\nSnippet: {source.get('snippet', '')}"
            for i, source in enumerate(sources)
        ])
        
        analysis_prompt = f"""
        You are a senior financial analyst conducting deep research. Analyze the following query using the provided sources:
        
        Query: {query}
        
        Sources:
        {source_context}
        
        Provide a comprehensive analysis that includes:
        1. Executive Summary
        2. Key Findings
        3. Financial Metrics Analysis
        4. Peer Comparison (if applicable)
        5. Risk Assessment
        6. Investment Thesis
        7. Recommendations
        
        Be specific, data-driven, and cite sources where appropriate.
        """
        
        try:
            response = self.llm_client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": analysis_prompt}],
                temperature=0.2
            )
            
            analysis = response.choices[0].message.content
            
            # Store analysis in memory
            store_memory(thread_id, f"Analysis for query '{query}': {analysis}")
            
            state["analysis"] = analysis
            state["current_step"] = "analysis_completed"
            
        except Exception as e:
            print(f"Deep analysis failed: {e}")
            state["analysis"] = f"Analysis failed: {str(e)}"
            state["current_step"] = "analysis_failed"
        
        return state
    
    async def _synthesize_findings(self, state: ResearchState) -> ResearchState:
        """Synthesize findings from multiple iterations"""
        query = state["query"]
        analysis = state["analysis"]
        sources = state["sources"]
        
        synthesis_prompt = f"""
        You are a financial research director. Synthesize the following research findings into a coherent analysis:
        
        Original Query: {query}
        
        Current Analysis:
        {analysis}
        
        Sources Used:
        {len(sources)} sources analyzed
        
        Create a synthesis that:
        1. Addresses the original query directly
        2. Incorporates key insights from the analysis
        3. Provides clear conclusions
        4. Identifies any gaps or limitations
        5. Suggests next steps if needed
        
        Be concise but comprehensive.
        """
        
        try:
            response = self.llm_client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": synthesis_prompt}],
                temperature=0.1
            )
            
            synthesis = response.choices[0].message.content
            state["analysis"] = synthesis
            state["current_step"] = "findings_synthesized"
            
        except Exception as e:
            print(f"Synthesis failed: {e}")
            state["current_step"] = "synthesis_failed"
        
        return state
    
    async def _check_completion(self, state: ResearchState) -> ResearchState:
        """Check if research is complete or needs more iterations"""
        state["iteration_count"] += 1
        
        # Check if we've reached max iterations
        if state["iteration_count"] >= state["max_iterations"]:
            state["current_step"] = "max_iterations_reached"
            return state
        
        # Check if analysis is comprehensive enough
        analysis = state["analysis"]
        sources = state["sources"]
        
        # Simple heuristics for completion
        if len(analysis) > 500 and len(sources) >= 3:
            state["current_step"] = "research_complete"
        else:
            state["current_step"] = "needs_more_research"
        
        return state
    
    def _should_continue(self, state: ResearchState) -> str:
        """Determine if research should continue"""
        current_step = state["current_step"]
        
        if current_step == "max_iterations_reached":
            return "complete"
        elif current_step == "research_complete":
            return "complete"
        elif current_step == "needs_more_research":
            return "continue"
        else:
            return "end"
    
    async def _generate_report(self, state: ResearchState) -> ResearchState:
        """Generate the final research report"""
        query = state["query"]
        analysis = state["analysis"]
        sources = state["sources"]
        research_steps = state["research_steps"]
        
        report_prompt = f"""
        You are a financial research report writer. Create a professional research report based on the following:
        
        Query: {query}
        
        Analysis:
        {analysis}
        
        Sources ({len(sources)} sources):
        {chr(10).join([f"- {source['title']} ({source['url']})" for source in sources])}
        
        Research Process:
        {len(research_steps)} steps completed
        
        Create a comprehensive report with:
        1. Executive Summary
        2. Methodology
        3. Key Findings
        4.  Analysis
        5. Conclusions
        6. Recommendations
        7. Sources and Citations
        
        Format the report in Markdown with proper headings and structure.
        """
        
        try:
            response = self.llm_client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": report_prompt}],
                temperature=0.1
            )
            
            final_report = response.choices[0].message.content
            state["final_report"] = final_report
            state["current_step"] = "report_generated"
            
        except Exception as e:
            print(f"Report generation failed: {e}")
            state["final_report"] = f"Report generation failed: {str(e)}"
            state["current_step"] = "report_failed"
        
        return state
    
    async def conduct_research(self, query: str, thread_id: str, max_iterations: int = 3) -> Dict[str, Any]:
        """Conduct deep research using the orchestration graph"""
        initial_state = ResearchState(
            messages=[],
            query=query,
            thread_id=thread_id,
            research_steps=[],
            sources=[],
            analysis="",
            final_report="",
            current_step="initialized",
            max_iterations=max_iterations,
            iteration_count=0
        )
        
        try:
            # Run the research graph
            final_state = await self.graph.ainvoke(initial_state)
            
            return {
                "success": True,
                "query": query,
                "thread_id": thread_id,
                "analysis": final_state["analysis"],
                "final_report": final_state["final_report"],
                "sources": final_state["sources"],
                "research_steps": final_state["research_steps"],
                "iterations": final_state["iteration_count"],
                "current_step": final_state["current_step"]
            }
            
        except Exception as e:
            print(f"Research orchestration failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "query": query,
                "thread_id": thread_id
            }

# Global orchestrator instance
orchestrator = FinanceResearchOrchestrator()
