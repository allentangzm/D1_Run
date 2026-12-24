#!/bin/bash
# Historical stop request. Release control and return to prone (about 8 seconds).
cd "$(dirname "$0")" && /usr/bin/python3 d1run.py stop
echo; read -r -p "Press Enter to close this window"
