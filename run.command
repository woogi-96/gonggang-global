#!/bin/bash
# 더블클릭하면 앱을 켜고 브라우저를 연다. 끄려면 이 창에서 Control+C.
cd "$(dirname "$0")" || exit 1
PORT="${PORT:-8520}"
URL="http://localhost:$PORT"
if curl -s -o /dev/null --max-time 2 "$URL/_stcore/health"; then open "$URL"; exit 0; fi
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -c "import streamlit" 2>/dev/null || .venv/bin/python -m pip install -r requirements.txt || exit 1
exec .venv/bin/python -m streamlit run app.py --server.port "$PORT" ${HEADLESS:+--server.headless true}
