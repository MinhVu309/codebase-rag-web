#!/bin/zsh
# Khởi động RAG (14d43d3) ở cổng 8001 trên bản sao storage, kèm launcher ghi log truy xuất. $1 = giá trị FAIL_FALLBACK_GENERATION (rỗng = không tiêm lỗi)
S=${RAG_STORE_COPY:?đặt RAG_STORE_COPY = thư mục bản sao storage/ của RAG}
cd "${RAG_DIR:?đặt RAG_DIR = thư mục codebase-rag-service}"
[ -f /tmp/v05/rag.pid ] && kill $(cat /tmp/v05/rag.pid) 2>/dev/null; sleep 2
QDRANT_PATH=$S/qdrant INDEX_STORAGE_PATH=$S/indexes INDEX_REGISTRY_PATH=$S/index_registry.sqlite EMBEDDING_CACHE_PATH=$S/embedding_cache.sqlite \
RETRIEVAL_LOG=/tmp/v05/retrieval.jsonl FAIL_FALLBACK_GENERATION="$1" \
nohup .venv/bin/python /tmp/v05/harness/rag_probe_launcher.py --port 8001 >> /tmp/v05/rag_8001.log 2>&1 &
echo $! > /tmp/v05/rag.pid
for i in {1..30}; do curl -sf http://127.0.0.1:8001/v1/health >/dev/null && echo up && exit 0; sleep 1; done; echo fail
