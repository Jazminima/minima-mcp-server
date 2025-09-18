#!/usr/bin/env python3
"""
Parser for Minima CLI documentation
Converts the markdown format to structured JSON for the MCP server

This script processes your terminal-commands.mdx file and extracts:
- Command names and descriptions  
- Usage patterns and parameters
- Examples
- Categories and relationships
"""

import re
import json
import requests
from typing import Dict, List, Any, Optional
from pathlib import Path

class MinimaCliParser:
    def __init__(self):
        self.commands = {}
        self.current_category = None
        
    def parse_markdown_file(self, filepath_or_url: str) -> Dict[str, Any]:
        """Parse the markdown CLI documentation file from local file or URL"""
        
        if filepath_or_url.startswith(('http://', 'https://')):
            # Fetch content from URL
            try:
                response = requests.get(filepath_or_url)
                response.raise_for_status()
                content = response.text
            except requests.RequestException as e:
                raise FileNotFoundError(f"Could not fetch content from URL: {e}")
        else:
            # Read from local file
            with open(filepath_or_url, 'r', encoding='utf-8') as file:
                content = file.read()
        
        # Split into sections by ## headers
        sections = re.split(r'^## (.+)$', content, flags=re.MULTILINE)
        
        for i in range(1, len(sections), 2):
            section_title = sections[i].strip()
            section_content = sections[i + 1] if i + 1 < len(sections) else ""
            
            self.current_category = self._normalize_category(section_title)
            self._parse_section(section_content)
        
        return self.commands
    
    def _normalize_category(self, title: str) -> str:
        """Normalize section titles to categories"""
        title_lower = title.lower()
        
        if any(word in title_lower for word in ['general', 'command']):
            return 'general'
        elif 'backup' in title_lower:
            return 'backup'
        elif any(word in title_lower for word in ['minidapp', 'mds']):
            return 'minidapp'
        elif 'network' in title_lower:
            return 'network'
        elif 'maxima' in title_lower:
            return 'maxima'
        elif 'script' in title_lower:
            return 'scripts'
        elif 'search' in title_lower:
            return 'search'
        elif 'send' in title_lower:
            return 'transactions'
        elif 'signature' in title_lower:
            return 'signatures'
        elif 'transaction' in title_lower:
            return 'transactions'
        else:
            return 'other'
    
    def _parse_section(self, content: str):
        """Parse a section to extract command information"""
        
        # Find accordion blocks <Accordion title="command">
        accordion_pattern = r'<Accordion title="([^"]+)">(.*?)</Accordion>'
        accordions = re.findall(accordion_pattern, content, re.DOTALL)
        
        for command_name, accordion_content in accordions:
            self._parse_command(command_name, accordion_content)
    
    def _parse_command(self, command_name: str, content: str):
        """Parse individual command information"""
        
        command_info = {
            'name': command_name,
            'category': self.current_category,
            'description': '',
            'usage': '',
            'parameters': {},
            'examples': [],
            'related_commands': []
        }
        
        # Extract description (first paragraph, often in backticks)
        desc_match = re.search(r'`([^`]+)`', content)
        if desc_match:
            command_info['description'] = desc_match.group(1)
        else:
            # Fallback: first line before any XML tags
            lines = content.split('\n')
            for line in lines:
                line = line.strip()
                if line and not line.startswith('<') and not line.startswith('```'):
                    command_info['description'] = line
                    break
        
        # Extract parameters from CommandTable
        self._extract_parameters(content, command_info)
        
        # Extract examples
        command_info['examples'] = self._extract_examples(content)
        
        # Store the command
        self.commands[command_name] = command_info
    
    def _extract_parameters(self, content: str, command_info: Dict):
        """Extract parameter information from CommandTable sections"""
        
        # Look for parameter definitions in the content
        # This is a simplified approach - you might need to adjust based on exact format
        param_pattern = r'(\w+):\s*{\s*description:\s*["\']([^"\']+)["\']'
        params = re.findall(param_pattern, content)
        
        for param_name, param_desc in params:
            command_info['parameters'][param_name] = {
                'description': param_desc,
                'required': '(Optional)' not in param_desc
            }
    
    def _extract_examples(self, content: str) -> List[str]:
        """Extract code examples from the content"""
        examples = []
        
        # Find code blocks with bash/terminal
        code_blocks = re.findall(r'```(?:bash|terminal)[^`]*?```', content, re.DOTALL)
        
        for block in code_blocks:
            # Extract individual command lines
            lines = block.split('\n')
            for line in lines:
                line = line.strip()
                # Skip empty lines and comment lines
                if line and not line.startswith('```') and not line.startswith('#'):
                    examples.append(line)
        
        return examples
    
    def categorize_wallet_commands(self) -> List[str]:
        """Identify commands most relevant for wallet development"""
        wallet_keywords = [
            'balance', 'send', 'receive', 'address', 'transaction', 
            'history', 'coin', 'token', 'key', 'sign'
        ]
        
        wallet_commands = []
        for cmd_name, cmd_info in self.commands.items():
            # Check if command is wallet-related
            if any(keyword in cmd_name.lower() or 
                   keyword in cmd_info['description'].lower() 
                   for keyword in wallet_keywords):
                wallet_commands.append(cmd_name)
        
        return wallet_commands
    
    def save_processed_data(self, output_dir: str):
        """Save processed data in different formats for the MCP server"""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        # Save complete command reference
        with open(output_path / 'cli_commands.json', 'w') as f:
            json.dump(self.commands, f, indent=2)
        
        # Save wallet-specific commands
        wallet_commands = self.categorize_wallet_commands()
        wallet_data = {cmd: self.commands[cmd] for cmd in wallet_commands if cmd in self.commands}
        
        with open(output_path / 'wallet_commands.json', 'w') as f:
            json.dump(wallet_data, f, indent=2)
        
        # Create command index by category
        categories = {}
        for cmd_name, cmd_info in self.commands.items():
            category = cmd_info['category']
            if category not in categories:
                categories[category] = []
            categories[category].append(cmd_name)
        
        with open(output_path / 'command_categories.json', 'w') as f:
            json.dump(categories, f, indent=2)
        
        print(f"Processed {len(self.commands)} commands")
        print(f"Found {len(wallet_commands)} wallet-related commands")
        print(f"Output saved to {output_path}")

def main():
    """Main function to process CLI documentation"""
    parser = MinimaCliParser()
    
    # Parse your markdown file
    # You can use either a local file path or a public URL
    # Examples:
    # markdown_file = "terminal-commands.mdx"  # Local file
    # markdown_file = "https://your-domain.com/terminal-commands.mdx"  # Public URL
    markdown_file = "https://raw.githubusercontent.com/minima-global/docs/refs/heads/main/content/docs/development/terminal-commands.mdx"
    
    try:
        commands = parser.parse_markdown_file(markdown_file)
        parser.save_processed_data("./data")
        
        # Print some statistics
        print(f"\nProcessing Summary:")
        print(f"Total commands: {len(commands)}")
        
        categories = {}
        for cmd in commands.values():
            cat = cmd['category']
            categories[cat] = categories.get(cat, 0) + 1
        
        print("Commands by category:")
        for cat, count in sorted(categories.items()):
            print(f"  {cat}: {count}")
            
    except FileNotFoundError:
        print(f"Error: Could not find {markdown_file}")
        print("Please update the file path in the script")
    except Exception as e:
        print(f"Error processing file: {e}")

if __name__ == "__main__":
    main()