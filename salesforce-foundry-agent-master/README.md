# Salesforce Foundry Agent

Connect your Microsoft Azure AI Foundry agent to Salesforce CRM using OpenAPI tools. This repo provides ready-to-use OpenAPI schemas and step-by-step instructions.

## 🎯 Learning Path

This guide offers **three approaches** to connect Azure AI Foundry agents to external APIs:

| Step | Approach | Best For |
|------|----------|----------|
| **Step 1** | [Portal: JSONPlaceholder](#-step-1-test-with-jsonplaceholder-free) | Learning how OpenAPI tools work |
| **Step 2** | [Portal: Salesforce](#-step-2-connect-to-salesforce) | Production setup via UI |
| **Step 3** | [Code: Python SDK](#-step-3-create-agents-with-python-code) | Automation & CI/CD |

---

## 🧪 Step 1: Test with JSONPlaceholder (FREE)

Before diving into Salesforce, let's make sure you understand how OpenAPI tools work in Azure AI Foundry using a free test API.

### What is JSONPlaceholder?
A free fake REST API with users, posts, comments, and todos. Perfect for testing!

### Create the Test Tool

1. Go to **Azure AI Foundry** → Your Agent → **Add Tool** → **Custom** → **OpenAPI**

2. Fill in the form:

| Field | Value |
|-------|-------|
| **Name** | `test-api` |
| **Description** | `Test API for learning. Has fake users, posts, and todos.` |
| **Authentication method** | `Connection` |
| **Connection** | Add a new connection |
| **Credential Key** | `X-Test-Header` |
| **Credential Value** | `test` |
| **OpenAPI 3.0+ schema** | Copy contents of [`openapi-schema/jsonplaceholder-test.json`](openapi-schema/jsonplaceholder-test.json) |

3. Click **Create tool**

### Test Your Agent

Ask your agent these questions to verify it works:

```
✅ "List all users"
✅ "Get user 3"
✅ "Show me posts by user 1"
✅ "What are the incomplete todos for user 2?"
✅ "Get comments on post 5"
```

### ✅ Success Criteria
If your agent returns user names, post titles, or todo items, **the OpenAPI tool integration is working!** You're ready for Salesforce.

---

## 🔗 Step 2: Connect to Salesforce

Now apply the same pattern to connect to Salesforce CRM.

### Which Integration Option?

| Option | Pros | Cons |
|--------|------|------|
| **Catalog (Logic Apps)** | Easiest setup, pre-built | Less control over operations |
| **Custom → OpenAPI** | Full control, all operations | Requires Salesforce token setup |

### Option A: Use Logic Apps Connector (Easiest)

1. Go to your agent → **Add Tool** → **Catalog**
2. Search for **"Salesforce"**
3. Follow the authentication prompts
4. Done!

### Option B: Use Custom OpenAPI (This Guide)

#### Form Fields

| Field | Value |
|-------|-------|
| **Name** | `salesforce-crm` |
| **Description** | `Query and manage Salesforce CRM data including accounts, contacts, leads, and opportunities.` |
| **Authentication method** | `Connection` |
| **Connection** | Add a new connection |
| **Credential Key** | `Authorization` |
| **Credential Value** | `Bearer YOUR_ACCESS_TOKEN` (see auth section below) |
| **OpenAPI 3.0+ schema** | Copy contents of [`openapi-schema/salesforce-sobjects.json`](openapi-schema/salesforce-sobjects.json) |

#### ⚠️ Before Pasting the Schema

Edit the server URL in the JSON - replace `YOUR_INSTANCE_NAME` with your Salesforce My Domain:

```json
"default": "YOUR_INSTANCE_NAME"
```

Example: If your Salesforce URL is `acme.my.salesforce.com`, use `acme`.

### Available Salesforce Operations

| Operation | What it does |
|-----------|--------------|
| `listObjects` | List all Salesforce objects in your org |
| `describeObject` | Get field metadata for Account, Contact, Lead, etc. |
| `executeQuery` | Run SOQL queries (e.g., `SELECT Name FROM Account`) |
| `getRecord` | Fetch a specific record by ID |
| `createRecord` | Create new records |
| `updateRecord` | Update existing records |
| `deleteRecord` | Delete records |

### Test Questions for Salesforce

Once connected, try these:

```
✅ "List all Salesforce objects"
✅ "Describe the Account object"
✅ "Query the first 10 accounts"
✅ "Show me contacts where LastName is Smith"
✅ "Get all open opportunities"
```

---

## 🔐 Setting Up Salesforce Authentication

Before using the OpenAPI tool, you need a Salesforce access token.

### Step 1: Create a Connected App in Salesforce

1. Go to **Setup** → **App Manager** → **New Connected App**
2. Fill in:
   - Connected App Name: `Azure AI Foundry Agent`
   - API Name: `Azure_AI_Foundry_Agent`
   - Contact Email: your email
3. Enable **OAuth Settings**:
   - Callback URL: `https://login.salesforce.com/services/oauth2/callback`
   - OAuth Scopes: Select `api`, `refresh_token`, `offline_access`
4. Save and wait 2-10 minutes for activation
5. Copy the **Consumer Key** and **Consumer Secret**

### Step 2: Get an Access Token

**Option A: Use the Helper Script (Recommended)**

We've included a Python script to make this easy:

```bash
# Install dependencies
pip install requests python-dotenv

# Copy and fill in your credentials
cp .env.example .env
# Edit .env with your Connected App credentials

# Run the token helper
python scripts/get_salesforce_token.py
```

The script will:
1. Authenticate with Salesforce
2. Display the access token
3. Show you exactly what to paste into Azure AI Foundry
4. Save the token to `salesforce_token.json`

**Option B: Using cURL (manual)**

```bash
curl -X POST https://login.salesforce.com/services/oauth2/token \
  -d "grant_type=password" \
  -d "client_id=YOUR_CONSUMER_KEY" \
  -d "client_secret=YOUR_CONSUMER_SECRET" \
  -d "username=YOUR_SALESFORCE_USERNAME" \
  -d "password=YOUR_PASSWORD_PLUS_SECURITY_TOKEN"
```

**Option C: Using OAuth 2.0 Web Flow (recommended for production)**

See the [Salesforce OAuth documentation](https://help.salesforce.com/s/articleView?id=sf.remoteaccess_oauth_web_server_flow.htm).

### Step 3: Configure in Foundry

In the OpenAPI tool form:
- **Credential Key**: `Authorization`
- **Credential Value**: `Bearer YOUR_ACCESS_TOKEN`

---

## 📖 Advanced: Generate Custom OpenAPI Spec from Salesforce

> **ℹ️ Most users don't need this section!** The pre-made schema in [`openapi-schema/salesforce-sobjects.json`](openapi-schema/salesforce-sobjects.json) works for standard Salesforce objects (Account, Contact, Lead, Opportunity, etc.).
>
> **Use this advanced method only if you need:**
> - Custom objects (e.g., `Custom_Order__c`, `Invoice__c`)
> - Custom fields specific to your Salesforce org
> - A schema that exactly matches your org's configuration

Salesforce provides a **beta feature** to generate an OpenAPI 3.0 spec directly from your org, which includes all your customizations.

### Step 1: Enable OpenAPI Generation in Salesforce

1. Log into Salesforce Setup
2. In Quick Find, search for **"User Interface"**
3. Enable **"Enable Salesforce Platform REST API, OpenAPI Spec Generation (Beta)"**
4. Accept the Beta Services Terms

### Step 2: Generate the OpenAPI Specification

Send a POST request to generate the OpenAPI document:

```bash
# Replace MyDomainName with your Salesforce instance
POST https://MyDomainName.my.salesforce.com/services/data/v65.0/async/specifications/oas3
Authorization: Bearer {your_access_token}
Content-Type: application/json

{
  "resources": ["*"]
}
```

Or for specific objects only (recommended for better performance):

```bash
{
  "resources": [
    "/sobjects/{sObject}",
    "/sobjects/{sObject}/{id}",
    "/sobjects/{sObject}/describe",
    "/query"
  ],
  "sobjects": {
    "include": ["Account", "Contact", "Lead", "Opportunity"]
  }
}
```

### Step 3: Retrieve the OpenAPI Document

The POST returns a locator ID. Use it to get the spec:

```bash
GET https://MyDomainName.my.salesforce.com/services/data/v65.0/async/specifications/oas3/{locatorId}/results
Authorization: Bearer {your_access_token}
```

Save the response as `salesforce-openapi.json`.

### Step 4: Import into Microsoft Foundry

1. Go to your agent in **Azure AI Foundry**
2. Click **Add Tool** → **Custom** → **OpenAPI**
3. Upload `salesforce-openapi.json`
4. Configure authentication (OAuth 2.0 with Salesforce credentials)
5. Save and test

### OpenAPI Document Coverage

The Salesforce OpenAPI spec includes these operations:

| Endpoint | Description |
|----------|-------------|
| `/sobjects` | List available objects and metadata |
| `/sobjects/{sObject}` | Get basic info or create records |
| `/sobjects/{sObject}/{id}` | Get, update, or delete specific records |
| `/sobjects/{sObject}/describe` | Full metadata for an object |
| `/sobjects/{sObject}/deleted` | List deleted records |
| `/sobjects/{sObject}/updated` | List updated records |
| `/query` | Execute SOQL queries |

---

## � Step 3: Create Agents with Python Code

For automation, CI/CD pipelines, or just preference, you can create agents entirely from code.

### Prerequisites

- **Python 3.8+**
- **Azure CLI** installed and logged in
- An **Azure AI Foundry project** with a deployed model (e.g., `gpt-4o`)

### Setup

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/salesforce-foundry-agent.git
cd salesforce-foundry-agent

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Login to Azure (required for authentication)
az login

# Configure environment
cp .env.example .env
# Edit .env with your AZURE_AI_ENDPOINT
```

> **📝 Note:** The scripts use `DefaultAzureCredential` for authentication, which automatically uses your Azure CLI login. No API keys needed!

### Option A: JSONPlaceholder Test Agent (Recommended First)

```bash
# Create the agent
python scripts/create_jsonplaceholder_agent.py

# Test the agent with a sample conversation
python scripts/create_jsonplaceholder_agent.py --test

# Delete and recreate if needed
python scripts/create_jsonplaceholder_agent.py --delete
python scripts/create_jsonplaceholder_agent.py
```

This will:
1. Connect to your Azure AI Foundry project
2. Load the JSONPlaceholder OpenAPI schema
3. Create an agent named `jsonplaceholder-agent` with the tool attached

### Option B: Salesforce Agent

```bash
# Create the agent
python scripts/create_salesforce_agent.py

# Test the agent
python scripts/create_salesforce_agent.py --test

# Delete if needed
python scripts/create_salesforce_agent.py --delete
```

> **Note:** For Salesforce, you need to:
> 1. Create a connection in the Azure AI Foundry portal
> 2. Add `SALESFORCE_CONNECTION_ID` to your `.env` file
> 3. Update `openapi-schema/salesforce-sobjects.json` with your Salesforce instance URL

### Script Commands Reference

| Script | Command | Description |
|--------|---------|-------------|
| `create_jsonplaceholder_agent.py` | (no args) | Create JSONPlaceholder agent |
| | `--test` | Test with sample conversation |
| | `--delete` | Delete existing agent |
| `create_salesforce_agent.py` | (no args) | Create Salesforce agent |
| | `--test` | Test with sample conversation |
| | `--delete` | Delete existing agent |

### How It Works

The script uses the Azure AI Projects SDK:

```python
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import OpenApiTool

# Connect to Azure AI Foundry
client = AIProjectClient(
    endpoint="https://your-project.services.ai.azure.com/...",
    credential=DefaultAzureCredential(),
)

# Load your OpenAPI schema
with open("openapi-schema/jsonplaceholder-test.json") as f:
    schema = json.load(f)

# Create an OpenAPI tool
tool = OpenApiTool(
    name="my_api",
    description="Description of the API",
    spec=schema,
    auth=OpenApiAnonymousAuthDetails(),  # or OpenApiConnectionAuthDetails
)

# Create the agent with the tool
agent = client.agents.create(
    name="my-agent",
    model="gpt-4o",
    instructions="You are a helpful assistant...",
    tools=[tool],
)
```

The same pattern works for any OpenAPI-compatible API - just swap the schema!

---

## �📁 Project Structure

```
salesforce-foundry-agent/
├── openapi-schema/
│   ├── jsonplaceholder-test.json    # 🧪 Step 1: Test API (free, no auth)
│   └── salesforce-sobjects.json     # 🔗 Step 2: Salesforce API
├── scripts/
│   ├── create_jsonplaceholder_agent.py  # 🐍 Create test agent via code
│   ├── create_salesforce_agent.py       # 🐍 Create Salesforce agent via code
│   └── get_salesforce_token.py          # Helper to get Salesforce access token
├── .env.example                     # Environment variables template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 📚 Resources

- [Salesforce REST API Developer Guide](https://developer.salesforce.com/docs/atlas.en-us.api_rest.meta/api_rest/intro_rest.htm)
- [Azure AI Foundry Documentation](https://learn.microsoft.com/en-us/azure/ai-services/agents/)
- [Salesforce sObject Describe](https://developer.salesforce.com/docs/atlas.en-us.api_rest.meta/api_rest/resources_sobject_describe.htm)
- [Salesforce OpenAPI 3.0 Generation (Beta)](https://developer.salesforce.com/docs/atlas.en-us.api_rest.meta/api_rest/openapi_beta.htm)
- [JSONPlaceholder - Free Test API](https://jsonplaceholder.typicode.com/)

---

## ❓ Troubleshooting

| Problem | Solution |
|---------|----------|
| "Authentication required" in Foundry | Make sure Credential Key is `Authorization` and Value starts with `Bearer ` |
| Tool not appearing in agent | Refresh the page, or check tool was saved successfully |
| Salesforce 401 error | Token may have expired - generate a new one |
| "Invalid OpenAPI schema" | Validate JSON at [editor.swagger.io](https://editor.swagger.io/) |

---

## 📄 License

MIT License
