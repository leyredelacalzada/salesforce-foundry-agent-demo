#!/usr/bin/env python3
"""
Salesforce OAuth Token Helper for Azure AI Foundry

This script helps you obtain a Salesforce access token to use with
your OpenAPI tool in Microsoft Azure AI Foundry.

Usage:
    python get_salesforce_token.py

Requirements:
    pip install requests python-dotenv
"""

import os
import sys
import json
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlencode, parse_qs, urlparse
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration - Set these in .env file or environment variables
SALESFORCE_CLIENT_ID = os.getenv("SALESFORCE_CLIENT_ID", "")
SALESFORCE_CLIENT_SECRET = os.getenv("SALESFORCE_CLIENT_SECRET", "")
SALESFORCE_USERNAME = os.getenv("SALESFORCE_USERNAME", "")
SALESFORCE_PASSWORD = os.getenv("SALESFORCE_PASSWORD", "")
SALESFORCE_SECURITY_TOKEN = os.getenv("SALESFORCE_SECURITY_TOKEN", "")
SALESFORCE_INSTANCE_URL = os.getenv("SALESFORCE_INSTANCE_URL", "https://login.salesforce.com")

# For sandbox environments, use: https://test.salesforce.com


def get_token_password_flow():
    """
    Get access token using Username-Password OAuth flow.
    Best for: Testing, automation, service accounts
    """
    print("\n🔐 Attempting Username-Password Flow...")
    
    if not all([SALESFORCE_CLIENT_ID, SALESFORCE_CLIENT_SECRET, 
                SALESFORCE_USERNAME, SALESFORCE_PASSWORD]):
        print("❌ Missing credentials. Please set environment variables:")
        print("   SALESFORCE_CLIENT_ID")
        print("   SALESFORCE_CLIENT_SECRET")
        print("   SALESFORCE_USERNAME")
        print("   SALESFORCE_PASSWORD")
        print("   SALESFORCE_SECURITY_TOKEN (optional, may be required)")
        return None
    
    # Password may need security token appended
    password = SALESFORCE_PASSWORD
    if SALESFORCE_SECURITY_TOKEN:
        password += SALESFORCE_SECURITY_TOKEN
    
    token_url = f"{SALESFORCE_INSTANCE_URL}/services/oauth2/token"
    
    payload = {
        "grant_type": "password",
        "client_id": SALESFORCE_CLIENT_ID,
        "client_secret": SALESFORCE_CLIENT_SECRET,
        "username": SALESFORCE_USERNAME,
        "password": password
    }
    
    try:
        response = requests.post(token_url, data=payload)
        response.raise_for_status()
        token_data = response.json()
        return token_data
    except requests.exceptions.HTTPError as e:
        print(f"❌ Error: {e}")
        if response.text:
            error_data = response.json()
            print(f"   {error_data.get('error_description', response.text)}")
        return None


class OAuthCallbackHandler(BaseHTTPRequestHandler):
    """Handle OAuth callback"""
    
    def do_GET(self):
        """Process the OAuth callback"""
        query = parse_qs(urlparse(self.path).query)
        
        if 'code' in query:
            self.server.auth_code = query['code'][0]
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(b"""
                <html><body style="font-family: Arial; text-align: center; padding: 50px;">
                <h1>&#10004; Authorization Successful!</h1>
                <p>You can close this window and return to the terminal.</p>
                </body></html>
            """)
        else:
            self.server.auth_code = None
            error = query.get('error', ['Unknown error'])[0]
            self.send_response(400)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(f"<html><body><h1>Error: {error}</h1></body></html>".encode())
    
    def log_message(self, format, *args):
        """Suppress HTTP server logs"""
        pass


def get_token_web_flow():
    """
    Get access token using Web Server OAuth flow.
    Best for: Interactive use, production applications
    """
    print("\n🌐 Starting Web Server OAuth Flow...")
    
    if not all([SALESFORCE_CLIENT_ID, SALESFORCE_CLIENT_SECRET]):
        print("❌ Missing credentials. Please set environment variables:")
        print("   SALESFORCE_CLIENT_ID")
        print("   SALESFORCE_CLIENT_SECRET")
        return None
    
    # Local callback server
    redirect_uri = "http://localhost:8080/callback"
    
    # Build authorization URL
    auth_params = {
        "response_type": "code",
        "client_id": SALESFORCE_CLIENT_ID,
        "redirect_uri": redirect_uri,
        "scope": "api refresh_token"
    }
    auth_url = f"{SALESFORCE_INSTANCE_URL}/services/oauth2/authorize?{urlencode(auth_params)}"
    
    print(f"📂 Opening browser for authorization...")
    print(f"   If browser doesn't open, visit: {auth_url}")
    webbrowser.open(auth_url)
    
    # Start local server to receive callback
    server = HTTPServer(('localhost', 8080), OAuthCallbackHandler)
    server.auth_code = None
    
    print("⏳ Waiting for authorization (timeout: 120 seconds)...")
    server.timeout = 120
    server.handle_request()
    
    if not server.auth_code:
        print("❌ Authorization failed or timed out")
        return None
    
    # Exchange code for token
    token_url = f"{SALESFORCE_INSTANCE_URL}/services/oauth2/token"
    payload = {
        "grant_type": "authorization_code",
        "code": server.auth_code,
        "client_id": SALESFORCE_CLIENT_ID,
        "client_secret": SALESFORCE_CLIENT_SECRET,
        "redirect_uri": redirect_uri
    }
    
    try:
        response = requests.post(token_url, data=payload)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        print(f"❌ Token exchange failed: {e}")
        return None


def print_token_info(token_data):
    """Display token information"""
    print("\n" + "="*60)
    print("✅ SUCCESS! Here's your Salesforce access token:")
    print("="*60)
    
    access_token = token_data.get('access_token', '')
    instance_url = token_data.get('instance_url', '')
    
    print(f"\n📍 Instance URL: {instance_url}")
    print(f"\n🔑 Access Token (first 50 chars): {access_token[:50]}...")
    
    print("\n" + "-"*60)
    print("📋 FOR AZURE AI FOUNDRY - Copy these values:")
    print("-"*60)
    print(f"\nCredential Key:   Authorization")
    print(f"Credential Value: Bearer {access_token}")
    
    print("\n" + "-"*60)
    print("📝 Update your OpenAPI schema server URL:")
    print("-"*60)
    # Extract instance name from URL
    if instance_url:
        instance_name = instance_url.replace("https://", "").replace(".my.salesforce.com", "")
        print(f'\n"default": "{instance_name}"')
    
    # Save to file for convenience
    output_file = "salesforce_token.json"
    with open(output_file, 'w') as f:
        json.dump({
            "access_token": access_token,
            "instance_url": instance_url,
            "token_type": token_data.get('token_type', 'Bearer'),
            "refresh_token": token_data.get('refresh_token', ''),
            "foundry_credential_key": "Authorization",
            "foundry_credential_value": f"Bearer {access_token}"
        }, f, indent=2)
    print(f"\n💾 Full token saved to: {output_file}")
    print("   ⚠️  Keep this file secure and don't commit to git!")


def main():
    """Main entry point"""
    print("="*60)
    print("🔗 Salesforce Token Helper for Azure AI Foundry")
    print("="*60)
    
    print("\nChoose authentication method:")
    print("  1. Username-Password Flow (automated, for testing)")
    print("  2. Web Server Flow (interactive, opens browser)")
    print("  3. Exit")
    
    choice = input("\nEnter choice (1/2/3): ").strip()
    
    token_data = None
    
    if choice == "1":
        token_data = get_token_password_flow()
    elif choice == "2":
        token_data = get_token_web_flow()
    elif choice == "3":
        print("Goodbye!")
        sys.exit(0)
    else:
        print("Invalid choice")
        sys.exit(1)
    
    if token_data:
        print_token_info(token_data)
    else:
        print("\n❌ Failed to obtain token. Please check your credentials.")
        sys.exit(1)


if __name__ == "__main__":
    main()
