"""VS Code bridge. Read source from stdin only."""
import asyncio
import json
import sys
from .detector import analyze_files

if __name__ == "__main__":
    print(json.dumps(asyncio.run(analyze_files([("editor.txt", sys.stdin.read(2_000_001))],private=True))))
