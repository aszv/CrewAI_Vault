"""
CrewAI Vault - Research Collaboration Example
Demonstrates a Hybrid RAG workflow: 
1. Human-in-the-loop retrieval & validation.
2. Agentic analysis with historical consensus as context.
3. Automated knowledge persistence back to the Vault.
"""

import os
import sys
from dotenv import load_dotenv

# Ensure the project root is in the Python path for SDK discovery
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sdk.client import VaultClient
from sdk.session import VaultSession
from sdk.tools.crewai_v import VaultSearchTool
from crewai import Agent, Task, Crew, LLM

# Load environment variables (API keys, URLs) from .env file
load_dotenv()

# Configuration Constants
VAULT_API_URL = os.getenv("VAULT_API_URL", "http://localhost:8000")
RESEARCH_MODEL = "gemini/gemini-2.5-flash"

def main():
    """Main execution loop for the Research Vault workflow."""
    
    # Initialize SDK Components
    client = VaultClient(api_url=VAULT_API_URL)
    session = VaultSession(client)
    vault_tool = None
    
    # Define the core research query
    user_query = "Modernizing legacy data centers through a cloud-native serverless architecture"
    
    print(f"🚀 Initializing Research Task: {user_query}")
    print("-" * 60)

    # PHASE 1: Human-in-the-Loop Retrieval
    # Handles pagination, local markdown generation, and consensus voting
    existing_record, need_agent = session.run_interactive(user_query)
    
    # Termination if the user finds existing knowledge sufficient
    if not need_agent:
        print("\n✅ Task Complete: Sufficient knowledge retrieved from Vault.")
        return

    # PHASE 2: Agentic Analysis (Augmentative Research)
    print("\n[System] Launching CrewAI Agent for deep research...")
    
    # Inject VaultClient into the search tool for agentic lookup(default off)
    # vault_tool = VaultSearchTool(client=client)
    
    # Initialize LLM with Gemini
    llm = LLM(model=RESEARCH_MODEL)

    # Dynamic Backstory: Adjust context based on existing Vault records
    if existing_record:
        backstory = (
            "You are a Senior Technical Consultant. An existing report was found in the vault, "
            "but it is deemed insufficient. Your goal is to supplement and refine the following "
            f"context:\n\n{existing_record['response_content'][:1000]}"
        )
    else:
        backstory = (
            "You are a Senior Technical Consultant. No prior records exist for this topic. "
            "Conduct a comprehensive first-principles analysis."
        )

    # Agent Definition
    if (vault_tool):
        analyst = Agent(
            role="Lead Technology Analyst",
            goal=f"Provide a forward-looking analysis report for: '{user_query}'",
            backstory=backstory,
            llm=llm,
            tools=[vault_tool], # Agent can autonomously query the Vault during thought process
            verbose=True
        )
    else:
        analyst = Agent(
            role="Lead Technology Analyst",
            goal=f"Provide a forward-looking analysis report for: '{user_query}'",
            backstory=backstory,
            llm=llm,
            verbose=True
        )

    # Task Definition
    research_task = Task(
        description=(
            f"Write a structured report on: {user_query}. "
            "Include cost-benefit analysis and technical barriers to entry."
        ),
        expected_output="A high-quality Markdown technical analysis report.",
        agent=analyst
    )

    # Assemble and Execute the Research Crew
    crew = Crew(agents=[analyst], tasks=[research_task])
    result = crew.kickoff()

    print("\n" + "="*40)
    print("✨ Agent Research Phase Complete ✨")
    print("="*40)
    print(result.raw)

    # PHASE 3: Knowledge Recirculation (Persistence)
    save_choice = input("\n💾 Store this new report in the Knowledge Vault? (y/n): ").strip().lower()
    if save_choice == 'y':
        voter_email = input("📧 Your Email (Optional): ").strip() or None
        
        # PERSIST: Send the new report to the server
        response = client.save(
            query=user_query,
            content=str(result.raw),
            model=RESEARCH_MODEL,
            trace={"creator": voter_email}
        )
        
        if response.status_code == 200:
            print(f"✅ Record successfully persisted. ID: {response.json().get('id')}")
        else:
            print(f"❌ Storage failed: {response.text}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Session terminated by user.")
        sys.exit(0)