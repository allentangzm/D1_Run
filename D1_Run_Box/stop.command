#!/bin/bash
# 双击：叫停。松杆、蹲下、趴平，大约 8 秒。
cd "$(dirname "$0")" && /usr/bin/python3 d1run.py stop
echo; read -r -p "按回车关闭这个窗口"
