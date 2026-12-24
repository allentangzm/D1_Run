#!/bin/bash
# Historical launcher for the next trial. Preflight and explicit GO confirmation are required.
cd "$(dirname "$0")" && /usr/bin/python3 d1run.py
echo; read -r -p "Press Enter to close this window"
