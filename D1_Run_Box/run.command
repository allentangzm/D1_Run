#!/bin/bash
# 双击：跑排期里的下一趟。会先检查，输入「走」才动。
cd "$(dirname "$0")" && /usr/bin/python3 d1run.py
echo; read -r -p "按回车关闭这个窗口"
