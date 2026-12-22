#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$HOME/factory"
pkill -f chatbot_handoff.py 2>/dev/null || true
[ -d "$HOME/chatbot_handoff" ] && mv "$HOME/chatbot_handoff" "$HOME/chatbot_handoff.retired.$(date +%s)" 2>/dev/null || true
mkdir -p data/inbox data/processed data/quarantine data/artifacts
pip install -q -r requirements.txt
python3 -m py_compile factory/*.py factory/adapters/*.py tests/*.py
python3 -m pytest -q
install -m 755 factory_start.sh "$PREFIX/bin/factory-start"
echo "INSTALL COMPLETE — start with: factory-start"
