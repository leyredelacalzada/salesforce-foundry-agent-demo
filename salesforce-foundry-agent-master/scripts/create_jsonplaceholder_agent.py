#!/usr/bin/env python3
"""
================================================================================
Create a JSONPlaceholder Test Agent in Azure AI Foundry
================================================================================

This script creates an AI agent that can query a free test API (JSONPlaceholder).
Use this to learn how OpenAPI tools work before connecting to Salesforce.

WHAT IS AN AGENT?
-----------------
An "agent" is an AI assistant (like ChatGPT) that can use external tools.
In this case, the tool is an API that the agent can call to get real data.

WHAT IS OpenAPI?
----------------
OpenAPI is a standard format to describe how an API works - what endpoints
exist, what parameters they accept, and what data they return. Azure AI Foundry
can read this specification and automatically give the agent the ability to
call those API endpoints.

Usage:
    python scripts/create_jsonplaceholder_agent.py          # Create the agent
    python scripts/create_jsonplaceholder_agent.py --test   # Test the agent
    python scripts/create_jsonplaceholder_agent.py --delete # Delete the agent
"""

# =============================================================================
# IMPORTS - Libraries we need
# =============================================================================

import json                          # For reading JSON files (our OpenAPI schema)
import os                            # For reading environment variables
import sys                           # For exiting the script on errors
from pathlib import Path             # For working with file paths

# Azure SDK imports
from azure.identity import DefaultAzureCredential  # Handles Azure login (uses 'az login')
from azure.ai.projects import AIProjectClient      # Main client to talk to Azure AI Foundry

# These are the building blocks for creating an agent with an API tool
from azure.ai.projects.models import (
    OpenApiAgentTool,           # Wrapper that tells the agent "this is an API tool"
    OpenApiFunctionDefinition,  # Defines the API: name, description, schema, and auth
    OpenApiAnonymousAuthDetails,# Auth type: "anonymous" = no authentication needed
    PromptAgentDefinition,      # Defines the agent: model, instructions, and tools
)

from dotenv import load_dotenv  # Loads variables from .env file

# Load environment variables from .env file
# This reads AZURE_AI_ENDPOINT from the .env file
load_dotenv()

# =============================================================================
# CONFIGURATION - Settings you can customize
# =============================================================================

# Your Azure AI Foundry project endpoint (loaded from .env file)
# This tells the script WHERE to create the agent
AZURE_AI_ENDPOINT = os.getenv("AZURE_AI_ENDPOINT", "")

# The name of the agent - you'll see this in the Azure AI Foundry portal
AGENT_NAME = "jsonplaceholder-agent"

# The AI model to use - this must be deployed in your Azure AI Foundry project
# Common options: "gpt-4o", "gpt-4o-mini", "gpt-4"
AGENT_MODEL = "gpt-4o"

# Path to the OpenAPI schema file that describes the API
SCHEMA_FILE = "openapi-schema/jsonplaceholder-test.json"

# =============================================================================
# AGENT INSTRUCTIONS - This is the "system prompt" for the agent
# =============================================================================
# These instructions tell the AI how to behave and what it can do.
# Think of it as giving the agent a "job description".

AGENT_INSTRUCTIONS = """You are a helpful assistant that can query a test API with users, posts, comments, and todos.

When users ask about data, use your tools to fetch it from the JSONPlaceholder API.

Available operations:
- List all users or get a specific user (IDs 1-10)
- List posts or get posts by a specific user
- Get comments on posts
- List todos, filter by user or completion status
- Create new posts (simulated - data won't persist)

Always provide clear, formatted responses with the data you retrieve.

Example queries you can help with:
- "List all users"
- "Get user 3"
- "Show posts by user 1"
- "What todos does user 2 have?"
- "Get comments on post 5"
"""


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_repo_root() -> Path:
    """
    Get the repository root directory.
    This helps us find files relative to the project root, not the script location.
    """
    return Path(__file__).parent.parent


def load_schema() -> dict:
    """
    Load the OpenAPI schema from a JSON file.
    
    The schema describes:
    - What endpoints the API has (e.g., /users, /posts)
    - What parameters each endpoint accepts
    - What data each endpoint returns
    
    Azure AI Foundry reads this schema and understands how to call the API.
    """
    schema_path = get_repo_root() / SCHEMA_FILE
    
    if not schema_path.exists():
        print(f"❌ Schema file not found: {schema_path}")
        sys.exit(1)
    
    with open(schema_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_client() -> AIProjectClient:
    """
    Create and return the Azure AI Project client.
    
    This client is our "connection" to Azure AI Foundry.
    It uses DefaultAzureCredential which automatically uses your 'az login' session.
    
    No API keys needed! Just run 'az login' before using this script.
    """
    if not AZURE_AI_ENDPOINT:
        print("❌ AZURE_AI_ENDPOINT not set!")
        print()
        print("Set it in your .env file:")
        print("  AZURE_AI_ENDPOINT=https://your-resource.services.ai.azure.com/api/projects/your-project")
        print()
        print("You can find this in Azure AI Foundry portal → Your Project → Overview")
        sys.exit(1)
    
    # Create the client
    # - endpoint: WHERE to connect (your Azure AI Foundry project)
    # - credential: HOW to authenticate (using your 'az login' session)
    return AIProjectClient(
        endpoint=AZURE_AI_ENDPOINT,
        credential=DefaultAzureCredential(),
    )


# =============================================================================
# MAIN FUNCTIONS - Create, Test, and Delete the agent
# =============================================================================

def create_agent():
    """
    Create the JSONPlaceholder agent in Azure AI Foundry.
    
    This function does 3 main things:
    1. Loads the OpenAPI schema (API description)
    2. Creates a "tool" from that schema
    3. Creates an "agent" that can use that tool
    """
    print()
    print("=" * 60)
    print("🧪 Creating JSONPlaceholder Test Agent")
    print("=" * 60)
    print(f"📍 Endpoint: {AZURE_AI_ENDPOINT}")
    print(f"🤖 Agent Name: {AGENT_NAME}")
    print(f"🔧 Model: {AGENT_MODEL}")
    print()
    
    # Connect to Azure AI Foundry
    client = get_client()
    
    # -------------------------------------------------------------------------
    # Check if agent already exists
    # -------------------------------------------------------------------------
    try:
        existing = client.agents.get(agent_name=AGENT_NAME)
        print(f"⚠️  Agent '{AGENT_NAME}' already exists!")
        print(f"   Use --delete first if you want to recreate it.")
        print()
        print(f"   To test it: python scripts/create_jsonplaceholder_agent.py --test")
        return existing
    except Exception:
        pass  # Agent doesn't exist, continue creating it
    
    # -------------------------------------------------------------------------
    # STEP 1: Load the OpenAPI schema
    # -------------------------------------------------------------------------
    # The schema is a JSON file that describes the API endpoints.
    # Azure AI Foundry will read this and understand how to call the API.
    
    print(f"📄 Loading schema: {SCHEMA_FILE}")
    schema = load_schema()
    print(f"   ✓ Title: {schema.get('info', {}).get('title')}")
    print(f"   ✓ Endpoints: {len(schema.get('paths', {}))}")
    print()
    
    # -------------------------------------------------------------------------
    # STEP 2: Create the OpenAPI Tool
    # -------------------------------------------------------------------------
    # A "tool" is something the agent can use. In this case, it's an API.
    #
    # OpenApiAgentTool = "This is an API tool"
    #   └── OpenApiFunctionDefinition = "Here's how the API works"
    #         ├── name: Internal name for the tool
    #         ├── description: What the tool does (helps the AI decide when to use it)
    #         ├── spec: The OpenAPI schema (JSON)
    #         └── auth: How to authenticate (anonymous = no auth needed)
    
    print("🔧 Creating OpenAPI tool...")
    tool = OpenApiAgentTool(
        openapi=OpenApiFunctionDefinition(
            name="jsonplaceholder_api",
            description="Query fake users, posts, comments and todos from JSONPlaceholder test API",
            spec=schema,
            auth=OpenApiAnonymousAuthDetails(),  # No authentication needed for this API
        )
    )
    
    # -------------------------------------------------------------------------
    # STEP 3: Create the Agent
    # -------------------------------------------------------------------------
    # Now we create the actual agent that will use the tool.
    #
    # PromptAgentDefinition = "Here's what the agent is"
    #   ├── model: Which AI model to use (e.g., gpt-4o)
    #   ├── instructions: The system prompt (how the agent should behave)
    #   └── tools: List of tools the agent can use
    
    print("🚀 Creating agent...")
    agent = client.agents.create(
        name=AGENT_NAME,  # The name you'll see in the portal
        definition=PromptAgentDefinition(
            model=AGENT_MODEL,
            instructions=AGENT_INSTRUCTIONS,
            tools=[tool],  # Give the agent our API tool
        ),
    )
    
    print()
    print("=" * 60)
    print("✅ Agent Created Successfully!")
    print("=" * 60)
    print(f"   Name: {agent.name}")
    print()
    print("Next steps:")
    print(f"   1. Test it: python scripts/create_jsonplaceholder_agent.py --test")
    print(f"   2. Or use it in the Azure AI Foundry portal")
    print()
    
    return agent


def test_agent():
    """
    Send a test message to the agent and display the response.
    
    This shows you how to interact with the agent programmatically.
    The agent will:
    1. Receive your message
    2. Decide it needs to call the API to answer
    3. Call the JSONPlaceholder API
    4. Format the response and reply
    """
    print()
    print("=" * 60)
    print("🧪 Testing JSONPlaceholder Agent")
    print("=" * 60)
    print()
    
    client = get_client()
    
    # -------------------------------------------------------------------------
    # Find the agent
    # -------------------------------------------------------------------------
    try:
        agent = client.agents.get(agent_name=AGENT_NAME)
        print(f"✓ Found agent: {agent.name}")
    except Exception:
        print(f"❌ Agent '{AGENT_NAME}' not found!")
        print(f"   Create it first: python scripts/create_jsonplaceholder_agent.py")
        sys.exit(1)
    
    # -------------------------------------------------------------------------
    # Send a test message
    # -------------------------------------------------------------------------
    test_message = "List all users and show me their names and email addresses"
    print(f"\n💬 Sending: \"{test_message}\"")
    print("\n⏳ Waiting for response...\n")
    
    # Get an OpenAI-compatible client to chat with the agent
    openai_client = client.get_openai_client()
    
    # Send the message to the agent
    # The agent will automatically call the API if needed
    response = openai_client.responses.create(
        input=[{"role": "user", "content": test_message}],
        extra_body={"agent": {"name": agent.name, "type": "agent_reference"}},
    )
    
    # -------------------------------------------------------------------------
    # Display the response
    # -------------------------------------------------------------------------
    print("─" * 60)
    print("🤖 Agent Response:")
    print("─" * 60)
    print(response.output_text)
    print("─" * 60)
    print()
    print("✅ Test complete! The agent is working.")
    print()


def delete_agent():
    """
    Delete the agent from Azure AI Foundry.
    
    Useful if you want to recreate it with different settings,
    or just clean up when you're done testing.
    """
    print()
    print("=" * 60)
    print("🗑️  Deleting JSONPlaceholder Agent")
    print("=" * 60)
    print()
    
    client = get_client()
    
    try:
        client.agents.delete(agent_name=AGENT_NAME)
        print(f"✅ Agent '{AGENT_NAME}' deleted successfully!")
    except Exception as e:
        print(f"❌ Could not delete agent: {e}")
    print()


# =============================================================================
# SCRIPT ENTRY POINT
# =============================================================================

def main():
    """
    Main entry point - handles command line arguments.
    
    --test:   Test the agent with a sample query
    --delete: Delete the agent
    (no args): Create the agent
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Create a JSONPlaceholder test agent in Azure AI Foundry",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/create_jsonplaceholder_agent.py          # Create the agent
  python scripts/create_jsonplaceholder_agent.py --test   # Test the agent
  python scripts/create_jsonplaceholder_agent.py --delete # Delete the agent
        """
    )
    
    parser.add_argument("--test", action="store_true", help="Test the agent with a sample query")
    parser.add_argument("--delete", action="store_true", help="Delete the agent")
    
    args = parser.parse_args()
    
    if args.delete:
        delete_agent()
    elif args.test:
        test_agent()
    else:
        create_agent()


# This runs the main() function when you execute the script directly
if __name__ == "__main__":
    main()
