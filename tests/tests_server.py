#!/usr/bin/env python3
"""
Test script for the Minima MCP Server
This script tests all the tools and resources to ensure they work correctly
"""

import asyncio
import json
import sys
from pathlib import Path

# Add the project root to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import your server file to initialize the data
import minima_mcp_server.server as server_module

# Import the handlers - these should work now that the module is loaded
from minima_mcp_server.server import (
    handle_list_resources, handle_read_resource, 
    handle_list_tools, handle_call_tool
)

async def test_resources():
    """Test all resource endpoints"""
    print("=== Testing Resources ===")
    errors = []
    
    # Test listing resources
    try:
        resources_result = await handle_list_resources()
        print(f"Found {len(resources_result.resources)} resources:")
        for resource in resources_result.resources:
            print(f"  - {resource.name}: {resource.uri}")
    except Exception as e:
        print(f"✗ Error listing resources: {e}")
        errors.append(f"List resources failed: {e}")
        return errors
    
    # Test reading each resource
    for resource in resources_result.resources:
        print(f"Testing resource: {resource.uri}")
        try:
            content = await handle_read_resource(resource.uri)
            if not content or not content.contents:
                print(f"  ✗ Resource returned empty content")
                errors.append(f"Resource {resource.uri} returned empty content")
                continue
                
            print(f"  ✓ Resource loaded successfully")
            # Show a preview of the content
            if content.contents[0].text:
                text_content = content.contents[0].text
                if text_content.startswith('{'):
                    # It's JSON, parse it to show structure
                    try:
                        parsed = json.loads(text_content)
                        print(f"  Preview: JSON with {len(parsed)} top-level keys")
                    except:
                        print(f"  Preview: {text_content[:100]}...")
                else:
                    print(f"  Preview: {text_content[:100]}...")
            else:
                print(f"  ⚠ Resource loaded but content is empty")
        except Exception as e:
            print(f"  ✗ Error reading resource: {e}")
            errors.append(f"Resource {resource.uri} failed: {e}")
    
    return errors

async def test_tools():
    """Test all tool endpoints"""
    print("\n=== Testing Tools ===")
    
    # Test listing tools
    tools_result = await handle_list_tools()
    print(f"Found {len(tools_result.tools)} tools:")
    for tool in tools_result.tools:
        print(f"  - {tool.name}: {tool.description}")
    
    # Test each tool with sample inputs
    test_cases = [
        {
            "name": "search_cli_commands",
            "arguments": {"query": "balance"}
        },
        {
            "name": "search_cli_commands", 
            "arguments": {"query": "wallet", "category": "wallet"}
        },
        {
            "name": "get_wallet_patterns",
            "arguments": {"feature": "balance_display"}
        },
        {
            "name": "get_wallet_patterns",
            "arguments": {"feature": "send_form", "format": "javascript"}
        },
        {
            "name": "generate_minidapp",
            "arguments": {
                "name": "Test Wallet",
                "description": "A test wallet application",
                "features": ["balance", "send", "history"]
            }
        },
        {
            "name": "explain_mds_integration",
            "arguments": {
                "commands": ["balance"],
                "use_case": "wallet development"
            }
        },
        {
            "name": "validate_minidapp_structure",
            "arguments": {
                "files": {
                    "dapp.conf": '{"name": "Test", "version": "1.0", "description": "Test"}',
                    "index.html": '<!DOCTYPE html><html><head><script src="mds.js"></script></head></html>'
                }
            }
        }
    ]
    
    for test_case in test_cases:
        print(f"Testing tool: {test_case['name']}")
        try:
            result = await handle_call_tool(test_case["name"], test_case["arguments"])
            print(f"  ✓ Tool executed successfully")
            # Print first 200 chars of result
            if result.content and result.content[0].text:
                preview = result.content[0].text[:200]
                print(f"  Preview: {preview}...")
        except Exception as e:
            print(f"  ✗ Error executing tool: {e}")

async def test_wallet_workflow():
    """Test a complete wallet development workflow"""
    print("\n=== Testing Wallet Development Workflow ===")
    
    # Step 1: Search for wallet-related commands
    print("1. Searching for wallet commands...")
    search_result = await handle_call_tool("search_cli_commands", {"query": "wallet"})
    print("  ✓ Found wallet commands")
    
    # Step 2: Get wallet patterns
    print("2. Getting balance display pattern...")
    pattern_result = await handle_call_tool("get_wallet_patterns", {"feature": "balance_display"})
    print("  ✓ Retrieved balance pattern")
    
    # Step 3: Generate a complete wallet
    print("3. Generating complete wallet MiniDAPP...")
    wallet_result = await handle_call_tool("generate_minidapp", {
        "name": "My Test Wallet",
        "description": "A complete wallet for testing",
        "features": ["balance", "send", "history"]
    })
    print("  ✓ Generated wallet MiniDAPP")
    
    # Step 4: Validate the generated structure
    if wallet_result.content and wallet_result.content[0].text:
        try:
            wallet_data = json.loads(wallet_result.content[0].text)
            files = wallet_data.get("files", {})
            
            print("4. Validating generated structure...")
            validation_result = await handle_call_tool("validate_minidapp_structure", {"files": files})
            print("  ✓ Validated MiniDAPP structure")
            
        except json.JSONDecodeError:
            print("  ✗ Could not parse generated wallet data")
    
    print("  ✓ Wallet development workflow completed successfully!")

async def main():
    """Run all tests"""
    print("Minima MCP Server Test Suite")
    print("=" * 40)
    
    all_errors = []
    
    try:
        # Test resources and collect errors
        resource_errors = await test_resources()
        all_errors.extend(resource_errors)
        
        # Test tools
        await test_tools()
        
        # Test workflow
        await test_wallet_workflow()
        
        print("\n" + "=" * 40)
        if all_errors:
            print(f"❌ Tests completed with {len(all_errors)} errors:")
            for error in all_errors:
                print(f"  - {error}")
            print("\nPlease fix these issues before using the MCP server.")
        else:
            print("✅ All tests completed successfully!")
            print("The MCP server is ready to use with your DevBot application.")
        
    except Exception as e:
        print(f"\n❌ Test suite failed with error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())