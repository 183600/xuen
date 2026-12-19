#!/usr/bin/env python3
import sys

def main():
    if len(sys.argv) < 2:
        print("Usage: write_section.py [idea|artifact]", file=sys.stderr)
        sys.exit(1)
    
    section_type = sys.argv[1]
    content = sys.stdin.read()
    
    if section_type == "idea":
        print(f"<!-- IDEA:START -->\n{content}<!-- IDEA:END -->")
    elif section_type == "artifact":
        print(f"<!-- ARTIFACT:START -->\n{content}<!-- ARTIFACT:END -->")
    else:
        print(f"Unknown section type: {section_type}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()