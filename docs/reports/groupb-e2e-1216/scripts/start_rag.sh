#!/bin/zsh
# Khởi động RAG (PR 32, 51c18b9) ở cổng 8001 trên bản sao storage, kèm launcher ghi log truy xuất. $1 = giá trị FAIL_FALLBACK_GENERATION (rỗng = không tiêm lỗi)
S=/private/tmp/claude-501/s/834774238757/scratchpad/ragstore
cd "/Users/phamminhvu/specialized project/codebase-rag-service"
[ -f /tmp/v32/rag.pid ] && kill $(cat /tmp/v32/rag.pid) 2>/dev/null; sleep 2
QDRANT_PATH=$S/qdrant INDEX_STORAGE_PATH=$S/indexes INDEX_REGISTRY_PATH=$S/index_registry.sqlite EMBEDDING_CACHE_PATH=$S/embedding_cache.sqlite \
RETRIEVAL_LOG=/tmp/v32/retrieval.jsonl FAIL_FALLBACK_GENERATION="$1" \
nohup .venv/bin/python /tmp/v32/harness/rag_probe_launcher.py --port 8001 >> /tmp/v32/rag_8001.log 2>&1 &
echo $! > /tmp/v32/rag.pid
for i in {1..30}; do curl -sf http://127.0.0.1:8001/v1/health >/dev/null && echo up && exit 0; sleep 1; done; echo fail
