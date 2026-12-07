#!/usr/bin/env python3
"""Chạy RAG (uvicorn) như bình thường, ghi thêm đầu ra thô của LLM để phân biệt lỗi truy xuất, LLM hay hậu xử lý.

Không sửa file nào trong repo RAG: chỉ bọc validate_citations trong tiến trình. Không đổi kết quả trả về.
Mỗi lượt sinh câu trả lời ghi một dòng JSON vào LLM_TRACE: câu hỏi, các đoạn đã đưa vào ngữ cảnh (file, dòng),
đầu ra thô, số citation còn lại. Không ghi khoá, index id hay nội dung đoạn mã.

Nếu RAG dùng embedding qua OpenRouter, mỗi lần gọi HTTP /embeddings (kể cả lần retry) ghi một dòng vào EMB_TRACE
(mặc định <LLM_TRACE>.embeddings): thời gian, mã HTTP, số đầu vào, token, sha256 của từng đầu vào (không ghi nội dung).
Log INFO được bật để thấy request của httpx và việc nạp model sentence-transformers (nếu có).

    RAG_DIR=... LLM_TRACE=/duong/dan/llm_trace.jsonl <RAG_DIR>/.venv/bin/python run_rag_with_llm_trace.py
"""
import hashlib
import json
import logging
import os
import sys
import time

rag_dir = os.environ["RAG_DIR"]
trace_path = os.path.abspath(os.environ["LLM_TRACE"])
emb_trace_path = os.path.abspath(os.environ.get("EMB_TRACE", trace_path + ".embeddings"))
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")
os.chdir(rag_dir)
sys.path.insert(0, rag_dir)

from rag.config import get_settings  # noqa: E402
from rag.generation import multi_query, service  # noqa: E402


def traced(path_name, original):
    def wrapper(answer, sources, *, question=""):
        clean, citations = original(answer, sources, question=question)
        with open(trace_path, "a") as f:
            f.write(json.dumps({
                "path": path_name, "question": question, "raw": answer, "citations_kept": len(citations),
                "context": [[s.ref_id, s.chunk.get("file_path"), s.chunk.get("start_line"), s.chunk.get("end_line")]
                            for s in sources],
            }, ensure_ascii=False) + "\n")
        return clean, citations
    return wrapper


def trace_openrouter_embeddings():
    try:
        from rag.embeddings.openrouter import OpenRouterEmbedder
    except ImportError:
        return
    original_init = OpenRouterEmbedder.__init__

    def init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        post = self._client.post

        def traced_post(url, **kw):
            texts = (kw.get("json") or {}).get("input") or []
            row = {"at": time.time(), "inputs": len(texts),
                   "sha256": [hashlib.sha256(t.encode()).hexdigest() for t in texts]}
            started = time.perf_counter()
            try:
                response = post(url, **kw)
                row["status"] = response.status_code
                try:
                    body = response.json()
                    row["usage"] = body.get("usage")
                    row["provider"] = body.get("provider")
                    if body.get("error"):
                        row["error"] = str(body["error"].get("message"))[:200]
                except ValueError:
                    row["error"] = "response is not JSON"
                return response
            except Exception as exc:
                row["error"] = type(exc).__name__
                raise
            finally:
                row["ms"] = int((time.perf_counter() - started) * 1000)
                with open(emb_trace_path, "a") as f:
                    f.write(json.dumps(row) + "\n")

        self._client.post = traced_post

    OpenRouterEmbedder.__init__ = init


trace_openrouter_embeddings()
multi_query.validate_citations = traced("multi", multi_query.validate_citations)
service.validate_citations = traced("single", service.validate_citations)
settings = get_settings()
print(f"LLM provider={settings.llm_provider} models={settings.openrouter_model_list} "
      f"embedding_provider={getattr(settings, 'embedding_provider', 'local')} "
      f"embedding_model={settings.openrouter_embedding_model if getattr(settings, 'embedding_provider', 'local') == 'openrouter' else settings.embedding_model}",
      flush=True)

import uvicorn  # noqa: E402

uvicorn.run("api.main:app", host="127.0.0.1", port=int(os.environ.get("RAG_PORT", "8000")))
