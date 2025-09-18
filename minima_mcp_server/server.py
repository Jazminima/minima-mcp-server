#!/usr/bin/env python3
"""
Minima Development MCP Server
Educational tools for building MiniDAPPs on the Minima blockchain

This server provides tools and context to help developers learn 
and build MiniDAPPs, specifically wallet applications.
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Any, Optional
from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.types import (
    Resource, Tool, TextContent, ImageContent, EmbeddedResource,
    CallToolResult, ListResourcesResult, ListToolsResult, ReadResourceResult,
    TextResourceContents
)

# Initialize the MCP server
server = Server("minima-dev-assistant")

# Store CLI commands and templates
CLI_COMMANDS = {}
TEMPLATES = {}
WALLET_PATTERNS = {}

# Data directory path - resolve relative to this file and make absolute
DATA_DIR = Path(__file__).parent.parent / "data"
DATA_DIR = DATA_DIR.resolve()  # Convert to absolute path

def load_json_file(filename: str) -> dict:
    """Load JSON data from mcp_data directory"""
    file_path = DATA_DIR / filename
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Warning: {filename} not found in {DATA_DIR}")
        return {}
    except json.JSONDecodeError as e:
        print(f"Error parsing {filename}: {e}")
        return {}

def create_text_resource(uri_str: str, data: dict) -> TextResourceContents:
    """Helper function to create TextResourceContents with consistent structure"""
    return TextResourceContents(
        type="text",
        text=json.dumps(data, indent=2),
        uri=uri_str
    )

def get_mds_api_docs() -> str:
    """Get MDS API documentation"""
    return """# MDS JavaScript API Reference

The MDS (MiniDAPP System) provides a JavaScript API for interacting with the Minima blockchain.

## Core Functions

### MDS.init(callback)
Initialize the MDS system and set up event handling.

### MDS.cmd(command, callback)  
Execute Minima CLI commands from JavaScript.

### MDS.sql(query, callback)
Execute SQL queries on the MiniDAPP's database.

## Examples

```javascript
// Initialize MDS
MDS.init(function(msg) {
    if (msg.event === 'inited') {
        console.log('MDS ready');
    }
});

// Get balance
MDS.cmd('balance', function(response) {
    if (response.status) {
        console.log('Balance:', response.response);
    }
});

// Send transaction  
MDS.cmd('send address:0x1234... amount:10', function(response) {
    console.log('Transaction result:', response);
});
```
"""

def load_cli_commands():
    """Load and parse Minima CLI commands from JSON files in data folder"""
    # Load CLI commands from JSON file
    cli_data = load_json_file('cli_commands.json')
    
    # Convert the loaded data to the expected format
    for cmd_name, cmd_info in cli_data.items():
        CLI_COMMANDS[cmd_name] = {
            "description": cmd_info.get("description", ""),
            "usage": cmd_info.get("usage", ""),
            "examples": cmd_info.get("examples", []),
            "category": cmd_info.get("category", "general"),
            "related": cmd_info.get("related_commands", []),
            "parameters": cmd_info.get("parameters", {})
        }

def load_wallet_patterns():
    """Load common wallet UI patterns and code snippets from JSON file"""
    # Load wallet patterns from JSON file
    patterns_data = load_json_file('wallet_patterns.json')
    
    # Update the global WALLET_PATTERNS with loaded data
    WALLET_PATTERNS.update(patterns_data)

def load_templates():
    """Load MiniDAPP templates from JSON file"""
    # Load templates from JSON file
    templates_data = load_json_file('templates.json')
    
    # Update the global TEMPLATES with loaded data
    TEMPLATES.update(templates_data)

# Initialize data on server start
load_cli_commands()
load_wallet_patterns()
load_templates()

@server.list_resources()
async def handle_list_resources() -> ListResourcesResult:
    """List available resources for Minima development"""
    return ListResourcesResult(
        resources=[
            Resource(
                uri="minima://cli-commands",
                name="Minima CLI Commands",
                description="Complete reference of Minima terminal commands",
                mimeType="application/json"
            ),
            Resource(
                uri="minima://wallet-patterns", 
                name="Wallet UI Patterns",
                description="Common UI patterns and code snippets for wallet functionality",
                mimeType="application/json"
            ),
            Resource(
                uri="minima://templates",
                name="MiniDAPP Templates",
                description="Complete MiniDAPP templates for different use cases",
                mimeType="application/json"  
            ),
            Resource(
                uri="minima://mds-api",
                name="MDS API Reference",
                description="MDS JavaScript API documentation and examples",
                mimeType="text/markdown"
            )
        ]
    )

@server.read_resource()
async def handle_read_resource(uri: str) -> ReadResourceResult:
    """Read resource content"""
    # Convert URI to string if it's a pydantic AnyUrl object
    uri_str = str(uri)
    
    # Resource data mapping for efficient lookup
    resource_data = {
        "minima://cli-commands": CLI_COMMANDS,
        "minima://wallet-patterns": WALLET_PATTERNS,
        "minima://templates": TEMPLATES,
    }
    
    # Check if it's a JSON resource
    if uri_str in resource_data:
        return ReadResourceResult(contents=[create_text_resource(uri_str, resource_data[uri_str])])
    elif uri_str == "minima://mds-api":
        return ReadResourceResult(contents=[
            TextResourceContents(
                type="text",
                text=get_mds_api_docs(),
                uri=uri_str
            )
        ])
    else:
        raise ValueError(f"Unknown resource: {uri}")

@server.list_tools()
async def handle_list_tools() -> ListToolsResult:
    """List available development tools"""
    return ListToolsResult(
        tools=[
            Tool(
                name="search_cli_commands",
                description="Search Minima CLI commands by functionality or keyword",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query (e.g., 'balance', 'send tokens', 'wallet')"
                        },
                        "category": {
                            "type": "string", 
                            "description": "Filter by category (optional)",
                            "enum": ["wallet", "network", "backup", "scripts"]
                        }
                    },
                    "required": ["query"]
                }
            ),
            Tool(
                name="get_wallet_patterns",
                description="Get code patterns and snippets for wallet functionality",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "feature": {
                            "type": "string",
                            "description": "Wallet feature (e.g., 'balance_display', 'send_form', 'transaction_history')"
                        },
                        "format": {
                            "type": "string",
                            "description": "Code format preference",
                            "enum": ["html", "javascript", "both"]
                        }
                    },
                    "required": ["feature"]
                }
            ),
            Tool(
                name="generate_minidapp",
                description="Generate a complete MiniDAPP based on requirements",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "Name of the MiniDAPP"
                        },
                        "description": {
                            "type": "string", 
                            "description": "Description of the MiniDAPP"
                        },
                        "features": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of features (e.g., ['balance', 'send', 'history'])"
                        },
                        "template": {
                            "type": "string",
                            "description": "Base template to use",
                            "default": "basic_wallet"
                        }
                    },
                    "required": ["name", "features"]
                }
            ),
            Tool(
                name="validate_minidapp_structure", 
                description="Validate MiniDAPP structure and suggest improvements",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "files": {
                            "type": "object",
                            "description": "MiniDAPP files to validate (filename: content)"
                        }
                    },
                    "required": ["files"]
                }
            ),
            Tool(
                name="explain_mds_integration",
                description="Explain how to integrate specific MDS commands into a MiniDAPP",
                inputSchema={
                    "type": "object", 
                    "properties": {
                        "commands": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "MDS/CLI commands to explain integration for"
                        },
                        "use_case": {
                            "type": "string",
                            "description": "Specific use case or context"
                        }
                    },
                    "required": ["commands"]
                }
            )
        ]
    )

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> CallToolResult:
    """Handle tool execution"""
    
    if name == "search_cli_commands":
        query = arguments.get("query", "").lower()
        category = arguments.get("category")
        
        results = []
        for cmd_name, cmd_info in CLI_COMMANDS.items():
            # Search in command name, description, and examples
            if (query in cmd_name.lower() or 
                query in cmd_info["description"].lower() or
                any(query in example.lower() for example in cmd_info.get("examples", []))):
                
                if not category or cmd_info.get("category") == category:
                    results.append({
                        "command": cmd_name,
                        **cmd_info
                    })
        
        return CallToolResult(
            content=[
                TextContent(
                    type="text",
                    text=f"Found {len(results)} commands matching '{query}':\n\n" + 
                         json.dumps(results, indent=2)
                )
            ]
        )
    
    elif name == "get_wallet_patterns":
        feature = arguments.get("feature")
        format_type = arguments.get("format", "both")
        
        if feature in WALLET_PATTERNS:
            pattern = WALLET_PATTERNS[feature]
            
            result = {
                "feature": feature,
                "description": pattern["description"],
                "mds_commands": pattern.get("mds_commands", [])
            }
            
            if format_type in ["html", "both"]:
                result["html"] = pattern.get("html_snippet", "")
            
            if format_type in ["javascript", "both"]:  
                result["javascript"] = pattern.get("js_snippet", "")
                
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=json.dumps(result, indent=2)
                    )
                ]
            )
        else:
            available = list(WALLET_PATTERNS.keys())
            return CallToolResult(
                content=[
                    TextContent(
                        type="text", 
                        text=f"Pattern '{feature}' not found. Available patterns: {', '.join(available)}"
                    )
                ]
            )
    
    elif name == "generate_minidapp":
        name = arguments.get("name", "My Wallet")
        description = arguments.get("description", "A Minima wallet application")
        features = arguments.get("features", ["balance", "send"])
        template = arguments.get("template", "basic_wallet")
        
        if template in TEMPLATES:
            template_data = TEMPLATES[template]
            
            # Generate files by replacing placeholders
            generated_files = {}
            for filename, content in template_data["files"].items():
                generated_content = content.replace("{{name}}", name)
                generated_content = generated_content.replace("{{description}}", description)
                generated_files[filename] = generated_content
            
            # Add MDS.js file reference
            generated_files["README.md"] = f"""# {name}

{description}

## Features
- {chr(10).join(f"- {feature.replace('_', ' ').title()}" for feature in features)}

## Required MDS Commands
- {chr(10).join(f"- `{cmd}`" for cmd in template_data.get("required_commands", []))}

## Installation
1. Package these files into a .zip archive
2. Install via MDS: `mds action:install file:your-wallet.zip`
"""
            
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=json.dumps({
                            "name": name,
                            "description": description, 
                            "files": generated_files,
                            "instructions": "Package these files into a ZIP archive for installation as a MiniDAPP"
                        }, indent=2)
                    )
                ]
            )
        else:
            available = list(TEMPLATES.keys())
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=f"Template '{template}' not found. Available templates: {', '.join(available)}"
                    )
                ]
            )
    
    elif name == "explain_mds_integration":
        commands = arguments.get("commands", [])
        use_case = arguments.get("use_case", "general development")
        
        explanations = []
        
        for cmd in commands:
            if cmd in CLI_COMMANDS:
                cmd_info = CLI_COMMANDS[cmd]
                explanation = f"""
## Integrating '{cmd}' Command

**Purpose**: {cmd_info['description']}

**JavaScript Integration**:
```javascript
MDS.cmd('{cmd}', function(response) {{
    if (response.status) {{
        // Command successful
        console.log('Result:', response.response);
        // Process the response data here
    }} else {{
        // Handle error
        console.error('Error:', response.error);
    }}
}});
```

**Usage Examples**:
{chr(10).join(f"- `{example}`" for example in cmd_info.get('examples', []))}

**Related Commands**: {', '.join(cmd_info.get('related', []))}

**Use Case ({use_case})**:
This command is essential for {use_case.lower()} as it allows you to {cmd_info['description'].lower()}.
"""
                explanations.append(explanation)
            else:
                explanations.append(f"Command '{cmd}' not found in documentation.")
        
        return CallToolResult(
            content=[
                TextContent(
                    type="text",
                    text="\n".join(explanations)
                )
            ]
        )
    
    elif name == "validate_minidapp_structure":
        files = arguments.get("files", {})
        
        validation_results = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "suggestions": []
        }
        
        # Check required files
        required_files = ["dapp.conf", "index.html"]
        for req_file in required_files:
            if req_file not in files:
                validation_results["errors"].append(f"Missing required file: {req_file}")
                validation_results["valid"] = False
        
        # Validate dapp.conf
        if "dapp.conf" in files:
            try:
                conf = json.loads(files["dapp.conf"])
                required_fields = ["name", "version", "description"]
                for field in required_fields:
                    if field not in conf:
                        validation_results["errors"].append(f"dapp.conf missing required field: {field}")
                        validation_results["valid"] = False
            except json.JSONDecodeError:
                validation_results["errors"].append("dapp.conf is not valid JSON")
                validation_results["valid"] = False
        
        # Check for MDS integration
        html_content = files.get("index.html", "")
        js_content = files.get("app.js", "")
        
        if "mds.js" not in html_content:
            validation_results["warnings"].append("index.html should include mds.js script")
        
        if "MDS.init" not in js_content and "MDS.init" not in html_content:
            validation_results["warnings"].append("No MDS.init() found - MDS may not be properly initialized")
        
        # Suggestions
        if validation_results["valid"]:
            validation_results["suggestions"].extend([
                "Consider adding error handling for all MDS commands",
                "Add loading states for better user experience",
                "Include CSS for better visual design",
                "Test with different screen sizes for responsiveness"
            ])
        
        return CallToolResult(
            content=[
                TextContent(
                    type="text",
                    text=json.dumps(validation_results, indent=2)
                )
            ]
        )
    
    else:
        return CallToolResult(
            content=[
                TextContent(
                    type="text",
                    text=f"Unknown tool: {name}"
                )
            ]
        )

async def main():
    # Import here to avoid issues with event loops
    from mcp.server.stdio import stdio_server
    
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="minima-dev-assistant",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())