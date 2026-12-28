#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:$HOME/.local/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
export HN_LOCAL_SELECTOR=${HN_LOCAL_SELECTOR:-1}
url=http://127.0.0.1:8850
db=http://127.0.0.1:6406
if curl -fs "$url/api/stats" | grep '"candidates"' >/dev/null; then open "$url"; exit 0; fi
tmp=.local/qdrant
mkdir -p "$tmp"
python=.venv/bin/python
if [[ ! -x "$python" ]]; then
 uv venv --python 3.12 .venv
 uv pip install --python "$python" -r requirements.txt
fi
if ! shasum -a 256 -c models.sha256 >/dev/null 2>&1; then
 "$python" export_models.py
 shasum -a 256 -c models.sha256
fi
if [[ -z "${QDRANT_URL:-}" ]]; then
if ! curl -fs "$db/readyz" >/dev/null; then
 (
 cd "$tmp"
 if [[ ! -x ./qdrant ]]; then
   curl -fsSL 'https://github.com/qdrant/qdrant/releases/download/v1.20.4/qdrant-aarch64-apple-darwin.tar.gz' -o q.tar.gz
   echo '35dd9ce3b22d4f5b6404997032b7fae0fc20fcce522d81ecaafb9a084658bea8  q.tar.gz' | shasum -a 256 -c -
   tar xzf q.tar.gz
 fi
 export QDRANT__SERVICE__HOST=127.0.0.1 QDRANT__SERVICE__HTTP_PORT=6406 QDRANT__SERVICE__GRPC_PORT=6407 QDRANT__TELEMETRY_DISABLED=true
 exec ./qdrant
 ) >"$tmp/service.log" 2>&1 &
 pid=$!
 echo "Started Hater News Qdrant process $pid"
 for i in {1..90}; do curl -fs "$db/readyz" >/dev/null && break; sleep 1; done
fi
curl -fs "$db/collections/haternews_v3" | grep '"points_count":6272465' >/dev/null || { echo "Hater News index missing. See README.md."; exit 1; }
fi
(for i in {1..90}; do if curl -fs "$url/api/stats" >/dev/null; then open "$url"; break; fi; sleep 1; done) &
"$python" -m uvicorn app:app --host 127.0.0.1 --port 8850
