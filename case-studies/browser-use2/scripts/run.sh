#!/usr/bin/env bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "=== Running JavaScript Hello World ==="
node "$SCRIPT_DIR/hello.js"
echo "=== Running Python Hello World ==="
python3 "$SCRIPT_DIR/hello.py"
