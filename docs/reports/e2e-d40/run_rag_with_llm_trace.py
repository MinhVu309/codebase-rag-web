#!/usr/bin/env python3
"""Chạy RAG (uvicorn) như bình thường, ghi thêm đầu ra thô của LLM để phân biệt lỗi truy xuất, LLM hay hậu xử lý.

Không sửa file nào trong repo RAG: chỉ bọc validate_citations trong tiến trình. Không đổi kết quả trả về.
Mỗi lượt sinh câu trả lời ghi một dòng JSON vào LLM_TRACE: câu hỏi, các đoạn đã đưa vào ngữ cảnh (file, dòng),
đầu ra thô, số citation còn lại. Không ghi khoá, index id hay nội dung đoạn mã.

    RAG_DIR=... LLM_TRACE=/duong/dan/llm_trace.jsonl <RAG_DIR>/.venv/bin/python run_rag_with_llm_trace.py
"""
import json
import os
import sys

rag_dir = os.environ["RAG_DIR"]
trace_path = os.path.abspath(os.environ["LLM_TRACE"])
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


multi_query.validate_citations = traced("multi", multi_query.validate_citations)
service.validate_citations = traced("single", service.validate_citations)
settings = get_settings()
print(f"LLM provider={settings.llm_provider} models={settings.openrouter_model_list} "
      f"embedding={settings.embedding_model}", flush=True)

import uvicorn  # noqa: E402

uvicorn.run("api.main:app", host="127.0.0.1", port=int(os.environ.get("RAG_PORT", "8000")))
