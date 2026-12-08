#!/usr/bin/env python3
import sys
import re

def write_section(section_type):
    content = sys.stdin.read()
    
    with open('/home/runner/work/xuen/xuen/workspace/research.md', 'r') as f:
        data = f.read()
    
    start_marker = f'<!-- IDEA:START -->' if section_type == 'idea' else f'<!-- ARTIFACT:START -->'
    end_marker = f'<!-- IDEA:END -->' if section_type == 'idea' else f'<!-- ARTIFACT:END -->'
    
    start_idx = data.find(start_marker)
    end_idx = data.find(end_marker)
    
    if start_idx == -1 or end_idx == -1:
        print(f"Error: markers not found for {section_type}", file=sys.stderr)
        sys.exit(1)
    
    new_content = data[:start_idx] + start_marker + '\n' + content + '\n' + end_marker + data[end_idx + len(end_marker):]
    
    with open('/home/runner/work/xuen/xuen/workspace/research.md', 'w') as f:
        f.write(new_content)
    
    print(f"Successfully wrote {section_type} section")

if __name__ == '__main__':
    if len(sys.argv) != 2:
        print("Usage: python write_section.py <idea|artifact>", file=sys.stderr)
        sys.exit(1)
    write_section(sys.argv[1])