#!/usr/bin/env python3
# Demo script for HDFC Bank analysis

import requests
import json
import time
import sys
from typing import Dict, Any, List

class FinanceResearchDemo:
    
    def __init__(self, base_url: str = "http://localhost:3001", agent_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.agent_url = agent_url
        self.auth_token = None
        self.user_id = None
        self.thread_id = None
        
    def check_services(self) -> bool:
        print("Checking service health...")
        
        try:
            # Check backend
            response = requests.get(f"{self.base_url}/", timeout=5)
            if response.status_code != 200:
                print("Backend service is not running")
                return False
            print("Backend service is healthy")
            
            # Check agent
            response = requests.get(f"{self.agent_url}/health", timeout=5)
            if response.status_code != 200:
                print("Agent service is not running")
                return False
            print("Agent service is healthy")
            
            return True
        except requests.exceptions.RequestException as e:
            print(f"Service check failed: {e}")
            return False
    
    def register_user(self) -> bool:
        # Register a demo user
        print("\nRegistering demo user...")
        
        user_data = {
            "email": "demo_$(date +%s)@deqode.com",
            "password": "demo123456"
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/auth/register",
                json=user_data
            )
            
            if response.status_code == 201:
                data = response.json()
                self.auth_token = data["token"]
                self.user_id = data["user"]["id"]
                print(" User registered successfully")
                return True
            elif response.status_code == 400 and "already exists" in response.text:
                print("ℹ️  User already exists, attempting login...")
                return self.login_user()
            else:
                print(f" Registration failed: {response.text}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f" Registration error: {e}")
            return False
    
    def login_user(self) -> bool:
        # Login demo user
        print("\nLogging in demo user...")
        
        user_data = {
            "email": "demo_$(date +%s)@deqode.com",
            "password": "demo123456"
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/auth/login",
                json=user_data
            )
            
            if response.status_code == 200:
                data = response.json()
                self.auth_token = data["token"]
                self.user_id = data["user"]["id"]
                print(" User logged in successfully")
                return True
            else:
                print(f" Login failed: {response.text}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f" Login error: {e}")
            return False
    
    def create_thread(self) -> bool:
        """Create a new thread for the analysis"""
        print("\n Creating analysis thread...")
        
        thread_data = {
            "title": "HDFC Bank Valuation Analysis - Q3 2024"
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/threads",
                headers={"Authorization": f"Bearer {self.auth_token}"},
                json=thread_data
            )
            
            if response.status_code == 201:
                data = response.json()
                self.thread_id = data["id"]
                print(f" Thread created: {data['title']}")
                return True
            else:
                print(f" Thread creation failed: {response.text}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f" Thread creation error: {e}")
            return False
    
    def add_user_message(self, content: str) -> bool:
        """Add a user message to the thread"""
        try:
            response = requests.post(
                f"{self.base_url}/messages/{self.thread_id}/user",
                headers={"Authorization": f"Bearer {self.auth_token}"},
                json={"content": content}
            )
            
            if response.status_code == 201:
                print(f" User message added: {content[:50]}...")
                return True
            else:
                print(f" Message addition failed: {response.text}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f" Message addition error: {e}")
            return False
    
    def stream_chat_response(self, query: str) -> bool:
        """Stream chat response from the agent"""
        print(f"\n Sending query to agent: {query}")
        print(" Streaming response...")
        
        chat_data = {"query": query}
        
        try:
            response = requests.post(
                f"{self.base_url}/agent/threads/{self.thread_id}/stream",
                headers={"Authorization": f"Bearer {self.auth_token}"},
                json=chat_data,
                stream=True
            )
            
            if response.status_code == 200:
                print("\n" + "="*60)
                print("THINKING PROCESS:")
                print("="*60)
                
                thinking_steps = []
                answer = ""
                sources = []
                
                for line in response.iter_lines(decode_unicode=True):
                    if line:
                        if line.startswith("event: thinking"):
                            continue
                        elif line.startswith("data: ") and "thinking" in line:
                            try:
                                data = json.loads(line[6:])
                                thinking_steps.append(data.get("text", ""))
                                print(f"💭 {data.get('text', '')}")
                            except json.JSONDecodeError:
                                pass
                        elif line.startswith("event: token"):
                            continue
                        elif line.startswith("data: ") and "token" in line:
                            try:
                                data = json.loads(line[6:])
                                answer += data.get("text", "")
                                print(data.get("text", ""), end="", flush=True)
                            except json.JSONDecodeError:
                                pass
                        elif line.startswith("event: sources"):
                            continue
                        elif line.startswith("data: ") and "sources" in line:
                            try:
                                data = json.loads(line[6:])
                                sources = data.get("items", [])
                            except json.JSONDecodeError:
                                pass
                        elif line.startswith("event: done"):
                            break
                
                print("\n\n" + "="*60)
                print(" RESEARCH SOURCES:")
                print("="*60)
                
                for i, source in enumerate(sources, 1):
                    print(f"\n{i}. {source.get('title', 'No title')}")
                    print(f"   URL: {source.get('url', 'No URL')}")
                    if source.get('snippet'):
                        print(f"   Snippet: {source.get('snippet', '')[:200]}...")
                
                print("\n" + "="*60)
                print(" Analysis completed successfully!")
                print("="*60)
                
                return True
            else:
                print(f" Chat streaming failed: {response.text}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f" Chat streaming error: {e}")
            return False
    
    def get_thread_messages(self) -> List[Dict[str, Any]]:
        """Get all messages from the thread"""
        try:
            response = requests.get(
                f"{self.base_url}/messages/{self.thread_id}",
                headers={"Authorization": f"Bearer {self.auth_token}"}
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f" Failed to get messages: {response.text}")
                return []
                
        except requests.exceptions.RequestException as e:
            print(f" Error getting messages: {e}")
            return []
    
    def export_report(self, format: str = "markdown") -> bool:
        """Export the analysis report"""
        print(f"\n Exporting {format.upper()} report...")
        
        messages = self.get_thread_messages()
        if not messages:
            print(" No messages to export")
            return False
        
        # Create report content
        report_content = self.create_report_content(messages, format)
        
        # Save to file
        filename = f"hdfc_bank_analysis_{int(time.time())}.{format}"
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(report_content)
            print(f" Report exported to: {filename}")
            return True
        except Exception as e:
            print(f" Export failed: {e}")
            return False
    
    def create_report_content(self, messages: List[Dict[str, Any]], format: str) -> str:
        """Create report content from messages"""
        if format == "markdown":
            content = "# HDFC Bank Valuation Analysis Report\n\n"
            content += f"**Generated on:** {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
            content += f"**Thread ID:** {self.thread_id}\n\n"
            
            for message in messages:
                if message["role"] == "user":
                    content += f"## User Query\n\n{message['content']}\n\n"
                elif message["role"] == "assistant":
                    content += f"## Analysis\n\n{message['content']}\n\n"
            
            content += "---\n"
            content += "*Report generated by Finance Research Chatbot*\n"
            
        else:  # HTML
            content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>HDFC Bank Valuation Analysis Report</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; line-height: 1.6; color: #333; }}
        h1 {{ color: #1976d2; border-bottom: 2px solid #1976d2; padding-bottom: 10px; }}
        h2 {{ color: #1976d2; margin-top: 30px; }}
        .meta {{ background: #f5f5f5; padding: 15px; border-radius: 8px; margin: 20px 0; }}
        .analysis {{ background: #f8f9fa; padding: 20px; border-radius: 8px; margin: 20px 0; white-space: pre-wrap; }}
        .footer {{ text-align: center; color: #666; margin-top: 40px; font-style: italic; }}
    </style>
</head>
<body>
    <h1>HDFC Bank Valuation Analysis Report</h1>
    
    <div class="meta">
        <strong>Generated on:</strong> {time.strftime('%Y-%m-%d %H:%M:%S')}<br>
        <strong>Thread ID:</strong> {self.thread_id}
    </div>
"""
            
            for message in messages:
                if message["role"] == "user":
                    content += f"<h2>User Query</h2><p>{message['content']}</p>"
                elif message["role"] == "assistant":
                    content += f"<h2>Analysis</h2><div class='analysis'>{message['content']}</div>"
            
            content += """
    <div class="footer">
        Report generated by Finance Research Chatbot
    </div>
</body>
</html>
"""
        
        return content
    
    def run_demo(self) -> bool:
        # Run the complete demo
        print("Starting HDFC Bank Analysis Demo")
        print("=" * 60)
        
        # Check services
        if not self.check_services():
            return False
        
        # Register/Login user
        if not self.register_user():
            return False
        
        # Create thread
        if not self.create_thread():
            return False
        
        # Add user message
        user_query = "Is HDFC Bank undervalued vs peers in last 2 quarters? Provide detailed analysis with sources."
        if not self.add_user_message(user_query):
            return False
        
        # Stream chat response
        if not self.stream_chat_response(user_query):
            return False
        
        # Wait a bit for processing
        print("\n⏳ Waiting for analysis to complete...")
        time.sleep(5)
        
        # Export report
        if not self.export_report("markdown"):
            return False
        
        if not self.export_report("html"):
            return False
        
        print("\n" + "=" * 60)
        print(" Demo completed successfully!")
        print("=" * 60)
        print("\n Demo Summary:")
        print("    Service health checks passed")
        print("    User authentication successful")
        print("    Thread creation successful")
        print("    Chat streaming successful")
        print("    Report export successful")
        print("\nAccess the application at: http://localhost:3000")
        print("Check exported reports in the current directory")
        
        return True

def main():
    """Main function"""
    demo = FinanceResearchDemo()
    
    try:
        success = demo.run_demo()
        if success:
            print("\n Demo completed successfully!")
            sys.exit(0)
        else:
            print("\nDemo failed!")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n Demo error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
