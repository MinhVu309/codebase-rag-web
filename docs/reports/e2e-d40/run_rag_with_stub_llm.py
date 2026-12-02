#!/usr/bin/env python3
"""Chạy RAG (uvicorn) nhưng trỏ endpoint OpenRouter sang stub_llm.py. Không sửa file nào trong repo RAG.

RAG_DIR=/duong/dan/codebase-rag-service python3 run_rag_with_stub_llm.py   (dùng python trong .venv của RAG)
"""
import os
import sys

rag_dir = os.environ["RAG_DIR"]
os.chdir(rag_dir)
sys.path.insert(0, rag_dir)
from rag.generation.openrouter import OpenRouterLanguageModel  # noqa: E402

OpenRouterLanguageModel.endpoint = os.environ.get("STUB_LLM_URL", "http://127.0.0.1:4011/v1/chat/completions")
import uvicorn  # noqa: E402

uvicorn.run("api.main:app", host="127.0.0.1", port=8000)
