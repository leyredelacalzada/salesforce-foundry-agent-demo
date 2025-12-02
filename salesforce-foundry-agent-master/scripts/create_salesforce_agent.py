#!/usr/bin/env python3
"""
================================================================================
Create a Salesforce CRM Agent in Azure AI Foundry
================================================================================

This script creates an AI agent that can query and manage your Salesforce data.
Run create_jsonplaceholder_agent.py first to learn the basics!

WHAT'S DIFFERENT FROM THE TEST AGENT?
-------------------------------------
The main difference is AUTHENTICATION:
- JSONPlaceholder: No auth needed (public API)
- Salesforce: Requires OAuth 2.0 authentication (secure API)

To handle Salesforce authentication, we use Azure AI Foundry "Connections".
A Connection stores your Salesforce credentials securely in Azure.

PREREQUISITES:
--------------
1. Update openapi-schema/salesforce-sobjects.json with your Salesforce instance name
2. Get a Salesforce access token (use scripts/get_salesforce_token.py)
3. Create a Connection in Azure AI Foundry portal with the token
4. Add SALESFORCE_CONNECTION_ID to your .env file

Usage:
    python scripts/create_salesforce_agent.py          # Create the agent
    python scripts/create_salesforce_agent.py --test   # Test the agent
    python scripts/create_salesforce_agent.py --delete # Delete the agent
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
    OpenApiAgentTool,                      # Wrapper that tells the agent "this is an API tool"
    OpenApiFunctionDefinition,             # Defines the API: name, description, schema, and auth
    OpenApiAnonymousAuthDetails,           # Auth type: "anonymous" = no authentication
    OpenApiProjectConnectionAuthDetails,   # Auth type: uses an Azure AI Foundry Connection
    PromptAgentDefinition,                 # Defines the agent: model, instructions, and tools
)

from dotenv import load_dotenv  # Loads variables from .env file

# Load environment variables from .env file
load_dotenv()

# =============================================================================
# CONFIGURATION - Settings you can customize
# =============================================================================

# Your Azure AI Foundry project endpoint (loaded from .env file)
# This tells the script WHERE to create the agent
AZURE_AI_ENDPOINT = os.getenv("AZURE_AI_ENDPOINT", "")

# The Connection ID for Salesforce authentication (loaded from .env file)
# This is the ID of the Connection you create in Azure AI Foundry portal
# The Connection stores your Salesforce credentials securely
SALESFORCE_CONNECTION_ID = os.getenv("SALESFORCE_CONNECTION_ID", "")

# The name of the agent - you'll see this in the Azure AI Foundry portal
AGENT_NAME = "salesforce-agent"

# The AI model to use - this must be deployed in your Azure AI Foundry project
AGENT_MODEL = "gpt-4o"

# Path to the OpenAPI schema file that describes the Salesforce API
SCHEMA_FILE = "openapi-schema/salesforce-sobjects.json"

# =============================================================================
# AGENT INSTRUCTIONS - This is the "system prompt" for the agent
# =============================================================================
# These instructions tell the AI how to behave and what it can do with Salesforce.
# It includes information about:
# - What operations are available
# - What Salesforce objects exist (Account, Contact, etc.)
# - Examples of SOQL queries
# - Safety guidelines (confirm before deleting!)

AGENT_INSTRUCTIONS = """You are a Salesforce CRM assistant that helps users query and manage their Salesforce data.

When users ask about CRM data, use your tools to interact with Salesforce.

Available operations:
- List all Salesforce objects in the org (listObjects)
- Describe object metadata like fields and relationships (describeObject)
- Execute SOQL queries to find records (executeQuery)
- Get a specific record by ID (getRecord)
- Create new records (createRecord)
- Update existing records (updateRecord)
- Delete records (deleteRecord)

Common Salesforce objects:
- Account: Companies and organizations
- Contact: People associated with accounts
- Lead: Potential customers
- Opportunity: Sales deals
- Case: Customer support issues

SOQL Query Examples:
- SELECT Id, Name, Industry FROM Account LIMIT 10
- SELECT Id, FirstName, LastName, Email FROM Contact WHERE AccountId = 'xxx'
- SELECT Id, Name, StageName, Amount FROM Opportunity WHERE IsClosed = false

Important:
- Always confirm before creating, updating, or deleting records
- Use LIMIT in queries to avoid returning too much data
- When users ask about "customers", check both Account and Contact objects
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
    Load the Salesforce OpenAPI schema from a JSON file.
    
    Also checks if the Salesforce instance name has been configured.
    You need to replace 'YOUR_INSTANCE_NAME' with your actual Salesforce My Domain.
    """
    schema_path = get_repo_root() / SCHEMA_FILE
    
    if not schema_path.exists():
        print(f"❌ Schema file not found: {schema_path}")
        sys.exit(1)
    
    with open(schema_path, "r", encoding="utf-8") as f:
        schema = json.load(f)
    
    # -------------------------------------------------------------------------
    # Check if the Salesforce instance name has been configured
    # -------------------------------------------------------------------------
    # The schema has a "servers" section with a variable for the instance name.
    # If it's still "YOUR_INSTANCE_NAME", remind the user to update it.
    
    servers = schema.get("servers", [])
    if servers:
        url = servers[0].get("url", "")
        variables = servers[0].get("variables", {})
        instance = variables.get("instance", {}).get("default", "")
        
        if instance == "YOUR_INSTANCE_NAME":
            print("⚠️  Warning: Salesforce instance not configured!")
            print()
            print("   Edit openapi-schema/salesforce-sobjects.json")
            print("   Change 'YOUR_INSTANCE_NAME' to your Salesforce My Domain")
            print("   Example: 'acme' for acme.my.salesforce.com")
            print()
    
    return schema


def get_client() -> AIProjectClient:
    """
    Create and return the Azure AI Project client.
    
    This client is our "connection" to Azure AI Foundry.
    It uses DefaultAzureCredential which automatically uses your 'az login' session.
    """
    if not AZURE_AI_ENDPOINT:
        print("❌ AZURE_AI_ENDPOINT not set!")
        print()
        print("Set it in your .env file:")
        print("  AZURE_AI_ENDPOINT=https://your-resource.services.ai.azure.com/api/projects/your-project")
        print()
        print("You can find this in Azure AI Foundry portal → Your Project → Overview")
        sys.exit(1)
    
    return AIProjectClient(
        endpoint=AZURE_AI_ENDPOINT,
        credential=DefaultAzureCredential(),
    )


# =============================================================================
# MAIN FUNCTIONS - Create, Test, and Delete the agent
# =============================================================================

def create_agent():
    """
    Create the Salesforce agent in Azure AI Foundry.
    
    This function does 4 main things:
    1. Loads the OpenAPI schema (Salesforce API description)
    2. Sets up authentication (using Azure AI Foundry Connection)
    3. Creates a "tool" from the schema + auth
    4. Creates an "agent" that can use that tool
    """
    print()
    print("=" * 60)
    print("🔗 Creating Salesforce CRM Agent")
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
        print(f"   To test it: python scripts/create_salesforce_agent.py --test")
        return existing
    except Exception:
        pass  # Agent doesn't exist, continue creating it
    
    # -------------------------------------------------------------------------
    # STEP 1: Load the OpenAPI schema
    # -------------------------------------------------------------------------
    print(f"📄 Loading schema: {SCHEMA_FILE}")
    schema = load_schema()
    print(f"   ✓ Title: {schema.get('info', {}).get('title')}")
    print(f"   ✓ Endpoints: {len(schema.get('paths', {}))}")
    print()
    
    # -------------------------------------------------------------------------
    # STEP 2: Set up authentication
    # -------------------------------------------------------------------------
    # This is the KEY DIFFERENCE from the JSONPlaceholder agent!
    #
    # Salesforce requires OAuth 2.0 authentication. We handle this by:
    # 1. Creating a "Connection" in Azure AI Foundry portal (stores credentials)
    # 2. Using OpenApiProjectConnectionAuthDetails to reference that Connection
    #
    # The Connection ID is stored in .env as SALESFORCE_CONNECTION_ID
    
    if SALESFORCE_CONNECTION_ID:
        # Use the Connection for authentication
        print(f"🔐 Using connection: {SALESFORCE_CONNECTION_ID}")
        auth = OpenApiProjectConnectionAuthDetails(connection_id=SALESFORCE_CONNECTION_ID)
    else:
        # No Connection configured - warn the user
        print("⚠️  No SALESFORCE_CONNECTION_ID set!")
        print()
        print("   The agent will be created but won't be able to authenticate.")
        print("   To fix this:")
        print("   1. Get a Salesforce token: python scripts/get_salesforce_token.py")
        print("   2. Create a connection in Azure AI Foundry portal")
        print("   3. Add SALESFORCE_CONNECTION_ID to your .env file")
        print("   4. Delete and recreate this agent")
        print()
        print("   Creating agent anyway (you can configure auth in the portal)...")
        auth = OpenApiAnonymousAuthDetails()  # This won't work for Salesforce, but allows creation
    
    print()
    
    # -------------------------------------------------------------------------
    # STEP 3: Create the OpenAPI Tool
    # -------------------------------------------------------------------------
    # Same structure as JSONPlaceholder, but with different auth
    #
    # OpenApiAgentTool = "This is an API tool"
    #   └── OpenApiFunctionDefinition = "Here's how the API works"
    #         ├── name: Internal name for the tool
    #         ├── description: What the tool does
    #         ├── spec: The OpenAPI schema (JSON)
    #         └── auth: Connection-based auth (not anonymous!)
    
    print("🔧 Creating OpenAPI tool...")
    tool = OpenApiAgentTool(
        openapi=OpenApiFunctionDefinition(
            name="salesforce_api",
            description="Query and manage Salesforce CRM data including accounts, contacts, leads, and opportunities",
            spec=schema,
            auth=auth,  # Uses the Connection we set up above
        )
    )
    
    # -------------------------------------------------------------------------
    # STEP 4: Create the Agent
    # -------------------------------------------------------------------------
    # Same structure as JSONPlaceholder
    
    print("🚀 Creating agent...")
    agent = client.agents.create(
        name=AGENT_NAME,
        definition=PromptAgentDefinition(
            model=AGENT_MODEL,
            instructions=AGENT_INSTRUCTIONS,
            tools=[tool],
        ),
    )
    
    print()
    print("=" * 60)
    print("✅ Agent Created Successfully!")
    print("=" * 60)
    print(f"   Name: {agent.name}")
    print()
    print("Next steps:")
    if not SALESFORCE_CONNECTION_ID:
        print("   ⚠️  Configure authentication in Azure AI Foundry portal")
    print(f"   1. Test it: python scripts/create_salesforce_agent.py --test")
    print(f"   2. Or use it in the Azure AI Foundry portal")
    print()
    
    return agent


def test_agent():
    """
    Send a test message to the Salesforce agent and display the response.
    
    Note: This will only work if:
    1. The Salesforce instance is configured in the schema
    2. The Connection is set up with valid Salesforce credentials
    """
    print()
    print("=" * 60)
    print("🧪 Testing Salesforce Agent")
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
        print(f"   Create it first: python scripts/create_salesforce_agent.py")
        sys.exit(1)
    
    # -------------------------------------------------------------------------
    # Send a test message
    # -------------------------------------------------------------------------
    test_message = "What Salesforce objects are available? List a few common ones."
    print(f"\n💬 Sending: \"{test_message}\"")
    print("\n⏳ Waiting for response...\n")
    
    openai_client = client.get_openai_client()
    
    try:
        response = openai_client.responses.create(
            input=[{"role": "user", "content": test_message}],
            extra_body={"agent": {"name": agent.name, "type": "agent_reference"}},
        )
        
        print("─" * 60)
        print("🤖 Agent Response:")
        print("─" * 60)
        print(response.output_text)
        print("─" * 60)
        print()
        print("✅ Test complete!")
        
    except Exception as e:
        # If there's an error, it's likely an authentication issue
        print(f"❌ Error: {e}")
        print()
        print("This might be an authentication issue.")
        print("Make sure you've configured the Salesforce connection properly.")
    print()


def delete_agent():
    """
    Delete the Salesforce agent from Azure AI Foundry.
    
    Useful if you want to recreate it with different settings.
    """
    print()
    print("=" * 60)
    print("🗑️  Deleting Salesforce Agent")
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
        description="Create a Salesforce CRM agent in Azure AI Foundry",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/create_salesforce_agent.py          # Create the agent
  python scripts/create_salesforce_agent.py --test   # Test the agent
  python scripts/create_salesforce_agent.py --delete # Delete the agent

Before running:
  1. Update openapi-schema/salesforce-sobjects.json with your instance
  2. Get a token: python scripts/get_salesforce_token.py
  3. Create a connection in Azure AI Foundry portal
  4. Add SALESFORCE_CONNECTION_ID to .env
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
