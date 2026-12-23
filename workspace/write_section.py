#!/usr/bin/env python3
import sys

def main():
    if len(sys.argv) < 2:
        print("Usage: write_section.py <idea|artifact>")
        sys.exit(1)
    
    mode = sys.argv[1]
    content = sys.stdin.read()
    
    filepath = "/home/runner/work/xuen/xuen/workspace/research.md"
    
    with open(filepath, 'r') as f:
        lines = f.readlines()
    
    if mode == "idea":
        start_marker = "<!-- IDEA:START -->\n"
        end_marker = "<!-- IDEA:END -->\n"
    else:
        start_marker = "<!-- ARTIFACT:START -->\n"
        end_marker = "<!-- ARTIFACT:END -->\n"
    
    new_content = []
    in_block = False
    skip_until_end = True
    
    i = 0
    while i < len(lines):
        line = lines[i]
        if line == start_marker:
            new_content.append(line)
            new_content.append(content)
            in_block = True
            skip_until_end = True
        if skip_until_end and line == end_marker:
            new_content.append(line)
            skip_until_end = False
            in_block = False
        elif not skip_until_end:
            new_content.append(line)
        i += 1
    
    if skip_until_end:
        new_content.append(start_marker)
        new_content.append(content)
        new_content.append(end_marker)
    
    with open(filepath, 'w') as f:
        f.writelines(new_content)

if __name__ == "__main__":
    main()