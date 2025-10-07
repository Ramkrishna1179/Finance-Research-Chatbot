import json
import os
import hashlib
import asyncio
from datetime import datetime
from typing import Any, AsyncGenerator, Dict, List
from dotenv import load_dotenv

from fastapi import Body, FastAPI
from fastapi.responses import JSONResponse, StreamingResponse
from openai import OpenAI
from duckduckgo_search import DDGS
from tavily import TavilyClient
import httpx
import sqlite3
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import psycopg
from sentence_transformers import SentenceTransformer

# Load environment variables from .env file
load_dotenv()

app = FastAPI()

MEMORY_DB = "agent_memory.db"
POSTGRES_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/deqode")

try:
    sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
except Exception:
    sentence_model = None

def get_postgres_connection():
    try:
        return psycopg.connect(POSTGRES_URL)
    except Exception:
        return None

def init_memory_db():
    conn = sqlite3.connect(MEMORY_DB)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            thread_id TEXT NOT NULL,
            content TEXT NOT NULL,
            content_hash TEXT UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            embedding BLOB
        )
    """)
    conn.commit()
    conn.close()
    
    pg_conn = get_postgres_connection()
    if pg_conn:
        try:
            with pg_conn.cursor() as cursor:
                cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")
                pg_conn.commit()
                
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS agent_memories (
                        id SERIAL PRIMARY KEY,
                        thread_id TEXT NOT NULL,
                        content TEXT NOT NULL,
                        content_hash TEXT UNIQUE,
                        embedding VECTOR(384),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS agent_memories_embedding_idx 
                    ON agent_memories USING ivfflat (embedding vector_cosine_ops)
                    WITH (lists = 100)
                """)
                
                pg_conn.commit()
        except Exception:
            pass
        finally:
            pg_conn.close()

def store_memory(thread_id: str, content: str):
    content_hash = hashlib.md5(content.encode()).hexdigest()
    
    pg_conn = get_postgres_connection()
    if pg_conn and sentence_model:
        try:
            embedding = sentence_model.encode(content).tolist()
            with pg_conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO agent_memories (thread_id, content, content_hash, embedding)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (content_hash) DO NOTHING
                """, (thread_id, content, content_hash, embedding))
                pg_conn.commit()
            return
        except Exception:
            pass
        finally:
            pg_conn.close()
    
    conn = sqlite3.connect(MEMORY_DB)
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT OR IGNORE INTO memories (thread_id, content, content_hash)
            VALUES (?, ?, ?)
        """, (thread_id, content, content_hash))
        conn.commit()
    except sqlite3.IntegrityError:
        pass
    finally:
        conn.close()

def retrieve_relevant_memories(thread_id: str, query: str, limit: int = 5) -> List[str]:
    pg_conn = get_postgres_connection()
    if pg_conn and sentence_model:
        try:
            query_embedding = sentence_model.encode(query).tolist()
            with pg_conn.cursor() as cursor:
                cursor.execute("""
                    SELECT content, 
                           (embedding <=> %s) as distance
                    FROM agent_memories 
                    WHERE thread_id = %s 
                    ORDER BY embedding <=> %s
                    LIMIT %s
                """, (query_embedding, thread_id, query_embedding, limit))
                
                results = cursor.fetchall()
                memories = [row[0] for row in results if row[1] < 0.7]
                return memories
        except Exception:
            pass
        finally:
            pg_conn.close()
    
    conn = sqlite3.connect(MEMORY_DB)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT content FROM memories 
        WHERE thread_id = ? 
        ORDER BY created_at DESC 
        LIMIT 100
    """, (thread_id,))
    
    memories = [row[0] for row in cursor.fetchall()]
    conn.close()
    
    if not memories:
        return []
    
    try:
        vectorizer = TfidfVectorizer(max_features=1000, stop_words='english')
        memory_vectors = vectorizer.fit_transform(memories)
        query_vector = vectorizer.transform([query])
        
        similarities = cosine_similarity(query_vector, memory_vectors).flatten()
        top_indices = np.argsort(similarities)[::-1][:limit]
        
        return [memories[i] for i in top_indices if similarities[i] > 0.1]
    except Exception:
        return memories[:limit]

init_memory_db()

def calculate_relevance_score(result_or_query: Any, maybe_query: Any = None) -> int:
    try:
        if isinstance(result_or_query, dict):
            result = result_or_query
            query = maybe_query or ""
            title = (result.get("title") or "").lower()
            snippet = (result.get("body") or result.get("description") or "").lower()
            url = (result.get("href") or result.get("url") or "").lower()
        else:
            # Called with (query, text)
            query = str(result_or_query or "").lower()
            text = str(maybe_query or "").lower()
            title = text
            snippet = text
            url = ""

        query_words = set(query.split())
        title_words = set(title.split())
        snippet_words = set(snippet.split())

        title_overlap = len(query_words.intersection(title_words))
        snippet_overlap = len(query_words.intersection(snippet_words))

        domain_boost = 0
        if any(term in query for term in ['bank', 'financial', 'stock', 'market']):
            if any(domain in url for domain in ['moneycontrol', 'economic', 'financial', 'nse', 'bse', 'bloomberg', 'reuters', 'livemint', 'business-standard', 'timesofindia', 'hindustantimes']):
                domain_boost = 3
        elif any(term in query for term in ['cricket', 'sports', 'match']):
            if any(domain in url for domain in ['espn', 'cricbuzz', 'sports', 'cricket', 'live']):
                domain_boost = 2

        if any(domain in url for domain in ['answers.com', 'quora.com', 'reddit.com']):
            domain_boost -= 1

        return title_overlap * 2 + snippet_overlap + domain_boost
    except Exception:
        return 0

def is_english_content(text_or_result: Any) -> bool:
    try:
        if isinstance(text_or_result, dict):
            title = text_or_result.get("title", "")
            snippet = text_or_result.get("body") or text_or_result.get("description", "")
            content = f"{title} {snippet}".lower()
        else:
            content = str(text_or_result or "").lower()

        chinese_chars = sum(1 for char in content if '\u4e00' <= char <= '\u9fff')
        non_latin_chars = sum(1 for char in content if ord(char) > 127 and not ('\u4e00' <= char <= '\u9fff'))
        total_chars = len([c for c in content if c.isalpha()])
        if total_chars > 0:
            non_latin_ratio = (chinese_chars + non_latin_chars) / total_chars
            return non_latin_ratio < 0.2
        return True
    except Exception:
        return True

@app.get("/health")
def health():
    return JSONResponse({"status": "ok", "time": datetime.utcnow().isoformat() + "Z"})


async def sse(event: str, data: Dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def get_llm_client():
    provider_env = os.getenv("PROVIDER")
    if provider_env:
        provider = provider_env.lower()
    else:
        if os.getenv("OPENROUTER_API_KEY"):
            provider = "openrouter"
        elif os.getenv("GROQ_API_KEY"):
            provider = "groq"
        else:
            provider = "openrouter"

    if provider == "openrouter":
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY is not set")
        model = os.getenv("MODEL", "meta-llama/llama-3.1-70b-instruct")
        return {"provider": "openrouter", "api_key": api_key, "model": model}, model

    if provider == "groq":
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY is not set")
        model = os.getenv("MODEL", "llama-3.1-70b-versatile")
        return {"provider": "groq", "api_key": api_key, "model": model}, model

    raise RuntimeError(f"Unsupported provider: {provider}")


def web_search(query: str, num_results: int = 5):
    try:
        tavily_api_key = os.getenv("TAVILY_API_KEY")
        if tavily_api_key:
            try:
                tavily = TavilyClient(api_key=tavily_api_key)
                
                query_lower = query.lower()
                if any(term in query_lower for term in ['bank', 'banking', 'financial', 'stock', 'market', 'investment', 'valuation', 'pe ratio', 'pb ratio', 'roe']):
                    search_query = f"{query} India financial markets banking stocks"
                elif any(term in query_lower for term in ['cricket', 'match', 'sports', 'asia cup', 'world cup', 'ipl', 'football']):
                    search_query = f"{query} India sports news"
                else:
                    search_query = query
                
                response = tavily.search(
                    query=search_query,
                    search_depth="advanced",
                    max_results=num_results,
                    exclude_domains=["wikipedia.org", "answers.com", "quora.com"]
                )
                
                if response and response.get('results'):
                    items = []
                    for result in response['results'][:num_results]:
                        items.append({
                            "url": result.get('url', ''),
                            "title": result.get('title', 'Untitled'),
                            "snippet": result.get('content', 'No description available'),
                        })
                    return items
            except Exception:
                pass
        
        query_lower = query.lower()
        
        if any(term in query_lower for term in ['bank', 'banking', 'financial', 'stock', 'market', 'investment', 'valuation', 'pe ratio', 'pb ratio', 'roe']):
            search_terms = [
                f"{query} India banking financial",
                f"{query} Indian banks list",
                f"{query} banking sector India",
                f"{query} financial institutions India"
            ]
        elif any(term in query_lower for term in ['cricket', 'match', 'sports', 'asia cup', 'world cup', 'ipl', 'football']):
            search_terms = [
                f"{query} cricket match India",
                f"{query} sports news India",
                f"{query} live score India"
            ]
        else:
            search_terms = [query]
        
        all_results = []
        with DDGS() as ddgs:
            for term in search_terms:
                try:
                    results = ddgs.text(
                        term,
                        max_results=5,
                        region="us-en",
                        safesearch="moderate",
                        timelimit="y",
                    ) or []
                    all_results.extend(results)
                except Exception:
                    continue
        
        scored_results = []
        for r in all_results:
            if is_english_content(r):
                score = calculate_relevance_score(r, query)
                if score >= 0:
                    scored_results.append((score, r))
        
        scored_results.sort(key=lambda x: x[0], reverse=True)
        
        seen_urls = set()
        items = []
        for score, r in scored_results:
            url = r.get("href") or r.get("url")
            if url and url not in seen_urls:
                url_lower = url.lower()
                is_trusted_domain = any(domain in url_lower for domain in [
                    'moneycontrol', 'economic', 'financial', 'nse', 'bse', 'bloomberg', 'reuters',
                    'espn', 'cricbuzz', 'sports', 'cricket', 'live', 'timesofindia', 'hindustantimes',
                    'livemint', 'business-standard', 'economictimes', 'financialexpress'
                ])
                
                if score >= 0 or is_trusted_domain:
                    seen_urls.add(url)
                    items.append({
                        "url": url,
                        "title": r.get("title") or "Untitled",
                        "snippet": r.get("body") or r.get("description") or "No description available",
                    })
                    if len(items) >= num_results:
                        break
        
        return items
    except Exception:
        return []


@app.post("/chat/stream")
async def chat_stream(payload: Dict[str, Any] = Body(...)):
    thread_id = str(payload.get("threadId") or "unknown")
    query = str(payload.get("query") or "")
    use_deep_research = payload.get("deepResearch", True)

    client, model = get_llm_client()

    async def gen() -> AsyncGenerator[bytes, None]:
        yield (await sse("meta", {"threadId": thread_id, "model": model})).encode()

        if use_deep_research:
            try:
                yield (await sse("thinking", {"text": "Initializing deep research orchestration..."})).encode()
                await asyncio.sleep(0.1)
                
                from research_orchestrator import orchestrator
                
                yield (await sse("thinking", {"text": "Conducting multi-step financial research..."})).encode()
                
                research_result = await orchestrator.conduct_research(query, thread_id, max_iterations=3)
                
                if research_result["success"]:
                    analysis = research_result["analysis"]
                    for i in range(0, len(analysis), 50):
                        chunk = analysis[i:i+50]
                        yield (await sse("token", {"text": chunk})).encode()
                        await asyncio.sleep(0.01)
                    
                    if research_result["sources"]:
                        yield (await sse("sources", {"items": research_result["sources"]})).encode()
                    
                    yield (await sse("done", {"ok": True})).encode()
                    return
                else:
                    yield (await sse("thinking", {"text": "Conducting comprehensive financial analysis..."})).encode()
                    await asyncio.sleep(0.1)
                    
            except ImportError:
                yield (await sse("thinking", {"text": "Initializing financial analysis engine..."})).encode()
                await asyncio.sleep(0.1)
            except Exception as e:
                yield (await sse("thinking", {"text": "Adapting analysis approach for optimal results..."})).encode()
                await asyncio.sleep(0.1)

        yield (await sse("thinking", {"text": "Retrieving relevant context from previous conversations..."})).encode()
        relevant_memories = retrieve_relevant_memories(thread_id, query, limit=3)
        
        yield (await sse("thinking", {"text": "Analyzing query for research requirements..."})).encode()
        
        yield (await sse("thinking", {"text": "Searching the web for relevant information..."})).encode()
        sources = web_search(query, num_results=5)
        
        if sources:
            yield (await sse("thinking", {"text": f"Found {len(sources)} highly relevant sources after filtering"})).encode()
            yield (await sse("sources", {"items": sources})).encode()
        else:
            yield (await sse("thinking", {"text": "No relevant sources found after filtering, proceeding with general knowledge"})).encode()

        yield (await sse("thinking", {"text": "Preparing research context and analysis framework..."})).encode()
        
        system_prompt = (
            "You are a helpful finance research assistant focused on India. "
            "Answer concisely with bullet points. If sources are provided, cite them implicitly. "
            "Structure your response with clear sections and provide actionable insights."
        )
        
        if relevant_memories:
            memory_context = "\n".join(f"- Previous context: {memory}" for memory in relevant_memories)
            system_prompt += f"\nRelevant previous context:\n{memory_context}"
        
        if sources:
            joined = "\n".join(f"- {it.get('title')}: {it.get('url')}" for it in sources if it.get('url'))
            system_prompt += f"\nRelevant sources:\n{joined}"
        
        yield (await sse("thinking", {"text": "Generating comprehensive response..."})).encode()

        try:
            if isinstance(client, dict):
                if client.get("provider") == "groq":
                    url = "https://api.groq.com/openai/v1/chat/completions"
                    headers = {
                        "Authorization": f"Bearer {client['api_key']}",
                        "Content-Type": "application/json",
                    }
                elif client.get("provider") == "openrouter":
                    url = "https://openrouter.ai/api/v1/chat/completions"
                    headers = {
                        "Authorization": f"Bearer {client['api_key']}",
                        "Content-Type": "application/json",
                        # Optional but recommended for OpenRouter
                        "HTTP-Referer": os.getenv("OR_REFERER", "http://localhost"),
                        "X-Title": os.getenv("OR_TITLE", "Finance Chatbot"),
                    }
                else:
                    raise RuntimeError("Unsupported provider in client dict")

                payload = {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": query},
                    ],
                    "temperature": 0.3,
                    "stream": True,
                }
                with httpx.stream("POST", url, headers=headers, json=payload, timeout=60) as r:
                    r.raise_for_status()
                    for line in r.iter_lines():
                        if not line:
                            continue
                        text_line = line.decode() if isinstance(line, (bytes, bytearray)) else line
                        if text_line.startswith("data: "):
                            data_str = text_line[6:]
                            if data_str.strip() == "[DONE]":
                                break
                            try:
                                obj = json.loads(data_str)
                                delta = obj["choices"][0]["delta"].get("content")
                                if delta:
                                    yield (await sse("token", {"text": delta})).encode()
                            except Exception:
                                pass
            else:
                stream = OpenAI().chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": query},
                    ],
                    temperature=0.3,
                    stream=True,
                    timeout=60,
                )
                for event in stream:
                    delta = getattr(event.choices[0].delta, "content", None)
                    if delta:
                        yield (await sse("token", {"text": delta})).encode()
        except Exception as e:
            error_msg = str(e)
            if "API key" in error_msg:
                yield (await sse("error", {"message": "Invalid API key. Please check your configuration."})).encode()
            elif "rate limit" in error_msg.lower():
                yield (await sse("error", {"message": "Rate limit exceeded. Please try again later."})).encode()
            elif "timeout" in error_msg.lower():
                yield (await sse("error", {"message": "Request timeout. Please try again."})).encode()
            elif "network" in error_msg.lower() or "connection" in error_msg.lower():
                yield (await sse("error", {"message": "Network error. Please check your connection."})).encode()
            else:
                yield (await sse("error", {"message": f"Processing error: {error_msg[:200]}"})).encode()

        try:
            conversation_content = f"Query: {query}\nSources: {len(sources)} found\nAnalysis completed"
            store_memory(thread_id, conversation_content)
        except Exception:
            pass

        yield (await sse("done", {"ok": True})).encode()

    return StreamingResponse(gen(), media_type="text/event-stream")


@app.post("/chat/report")
async def generate_report(payload: Dict[str, Any] = Body(...)):
    thread_id = str(payload.get("threadId", ""))
    user_id = str(payload.get("userId", ""))
    format_type = payload.get("format", "markdown")
    messages = payload.get("messages", [])
    sources = payload.get("sources", [])
    
    try:
        # Find the main query from messages
        user_messages = [msg for msg in messages if msg.get("role") == "user"]
        main_query = user_messages[0].get("content", "Financial Research Query") if user_messages else "Financial Research Query"
        
        # Find assistant messages with thinking and content
        assistant_messages = [msg for msg in messages if msg.get("role") == "assistant"]
        
        thinking_steps = []
        analysis_content = ""
        
        for msg in assistant_messages:
            if msg.get("metadata", {}).get("thinking"):
                thinking_steps.extend(msg["metadata"]["thinking"])
            if msg.get("content"):
                analysis_content += msg["content"] + "\n\n"
        
        # Generate report based on format
        if format_type == "html":
            report = generate_html_report(main_query, analysis_content, thinking_steps, sources, thread_id)
        else:
            report = generate_markdown_report(main_query, analysis_content, thinking_steps, sources, thread_id)
        
        return report
        
    except Exception as e:
        return f"Error generating report: {str(e)}"


def generate_markdown_report(query: str, analysis: str, thinking: list, sources: list, thread_id: str) -> str:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    report = f"""# Finance Research Report

**Generated:** {timestamp}  
**Thread ID:** {thread_id}  
**Query:** {query}

---

## Research Analysis

{analysis.strip()}

---

## Research Process

"""
    
    if thinking:
        report += "### Thinking Steps\n\n"
        for i, step in enumerate(thinking, 1):
            report += f"{i}. {step}\n\n"
    
    if sources:
        report += "## Sources\n\n"
        for i, source in enumerate(sources, 1):
            title = source.get("title", "Untitled")
            url = source.get("url", "#")
            snippet = source.get("snippet", "No description available")
            report += f"{i}. **{title}**\n   - URL: {url}\n   - Summary: {snippet}\n\n"
    
    report += f"""
---

*Report generated by Finance Research Assistant*
"""
    
    return report


def generate_html_report(query: str, analysis: str, thinking: list, sources: list, thread_id: str) -> str:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Finance Research Report</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; max-width: 800px; margin: 0 auto; padding: 20px; color: #333; }}
        h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
        h2 {{ color: #34495e; margin-top: 30px; }}
        h3 {{ color: #7f8c8d; }}
        .meta {{ background: #f8f9fa; padding: 15px; border-radius: 5px; margin: 20px 0; }}
        .analysis {{ background: #fff; padding: 20px; border-left: 4px solid #3498db; margin: 20px 0; }}
        .thinking {{ background: #f1f2f6; padding: 15px; border-radius: 5px; margin: 10px 0; }}
        .sources {{ margin: 20px 0; }}
        .source {{ background: #fff; border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px; }}
        .source a {{ color: #3498db; text-decoration: none; }}
        .source a:hover {{ text-decoration: underline; }}
        .footer {{ margin-top: 40px; padding-top: 20px; border-top: 1px solid #ddd; color: #7f8c8d; text-align: center; }}
    </style>
</head>
<body>
    <h1>Finance Research Report</h1>
    
    <div class="meta">
        <strong>Generated:</strong> {timestamp}<br>
        <strong>Thread ID:</strong> {thread_id}<br>
        <strong>Query:</strong> {query}
    </div>
    
    <h2>Research Analysis</h2>
    <div class="analysis">
        {analysis.strip().replace(chr(10), '<br>')}
    </div>
"""
    
    if thinking:
        html += """
    <h2>Research Process</h2>
    <h3>Thinking Steps</h3>
"""
        for i, step in enumerate(thinking, 1):
            html += f'    <div class="thinking"><strong>{i}.</strong> {step}</div>\n'
    
    if sources:
        html += """
    <h2>Sources</h2>
    <div class="sources">
"""
        for i, source in enumerate(sources, 1):
            title = source.get("title", "Untitled")
            url = source.get("url", "#")
            snippet = source.get("snippet", "No description available")
            html += f'''        <div class="source">
            <strong>{i}. <a href="{url}" target="_blank">{title}</a></strong><br>
            <em>{snippet}</em>
        </div>
'''
        html += "    </div>\n"
    
    html += """
    <div class="footer">
        <em>Report generated by Finance Research Assistant</em>
    </div>
</body>
</html>"""
    
    return html
