#!/usr/bin/env python3
"""Chạy RAG (uvicorn) như bình thường, ghi thêm đầu ra thô của LLM để phân biệt lỗi truy xuất, LLM hay hậu xử lý.

Không sửa file nào trong repo RAG: chỉ bọc validate_citations trong tiến trình. Không đổi kết quả trả về.
Mỗi lượt sinh câu trả lời ghi một dòng JSON vào LLM_TRACE: mã băm của câu hỏi, các đoạn đã đưa vào ngữ cảnh (file, dòng),
đầu ra thô, số citation còn lại, thời gian gọi LLM. Không ghi câu hỏi, khoá, index id hay nội dung đoạn mã.

Nếu RAG có reranker (nhánh feat/openrouter-reranker-service):
- dòng log "Reranking status=..." của logger rag.retrieval.reranker được ghi thêm vào RERANK_LOG;
- mỗi lượt rerank ghi một dòng vào RERANK_TRACE: mã băm câu hỏi, các đoạn trước (hybrid) và sau rerank (file, dòng, điểm);
- mỗi lần gọi HTTP /rerank ghi một dòng vào RERANK_HTTP: thời gian, mã HTTP, provider, usage.

Mỗi lần gọi OpenRouter chat/completions ghi một dòng vào LLM_HTTP (mặc định <LLM_TRACE>.llm_http): model, mã HTTP, tên
exception khi gửi hoặc đọc body, các khoá của body, số choices, finish_reason, error.code/message, model/provider trả về,
độ dài (không phải nội dung) của câu trả lời. Khi code RAG ghi cảnh báo "failed"/"timed out", dòng riêng ghi tên
exception mà nó đang bắt. Không ghi prompt hay câu trả lời. Đặt LLM_TRACE_RAW=0 để LLM_TRACE cũng bỏ đầu ra thô.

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
import threading
import time

rag_dir = os.environ["RAG_DIR"]
trace_path = os.path.abspath(os.environ["LLM_TRACE"])
emb_trace_path = os.path.abspath(os.environ.get("EMB_TRACE", trace_path + ".embeddings"))
rerank_log_path = os.path.abspath(os.environ.get("RERANK_LOG", trace_path + ".rerank.log"))
rerank_trace_path = os.path.abspath(os.environ.get("RERANK_TRACE", trace_path + ".rerank"))
rerank_http_path = os.path.abspath(os.environ.get("RERANK_HTTP", trace_path + ".rerank_http"))
llm_http_path = os.path.abspath(os.environ.get("LLM_HTTP", trace_path + ".llm_http"))
keep_raw = os.environ.get("LLM_TRACE_RAW", "1") != "0"
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")
os.chdir(rag_dir)
sys.path.insert(0, rag_dir)

from rag.config import get_settings  # noqa: E402
from rag.generation import multi_query, service  # noqa: E402


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def append(path, row):
    with open(path, "a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


llm_ms = threading.local()


def traced(path_name, original):
    def wrapper(answer, sources, *, question=""):
        clean, citations = original(answer, sources, question=question)
        append(trace_path, {
            "at": time.time(), "path": path_name, "question_sha256": digest(question), "raw": answer if keep_raw else None,
            "citations_kept": len(citations), "llm_ms": getattr(llm_ms, "value", None),
            "context": [[s.ref_id, s.chunk.get("file_path"), s.chunk.get("start_line"), s.chunk.get("end_line")]
                        for s in sources],
        })
        llm_ms.value = None
        return clean, citations
    return wrapper


def trace_llm_latency():
    try:
        from rag.generation.openrouter import OpenRouterLanguageModel
    except ImportError:
        return
    original = OpenRouterLanguageModel.generate_with_timeout  # generate() cũng đi qua hàm này

    def generate_with_timeout(self, *args, **kwargs):
        started = time.perf_counter()
        try:
            return original(self, *args, **kwargs)
        finally:
            llm_ms.value = int((time.perf_counter() - started) * 1000)

    OpenRouterLanguageModel.generate_with_timeout = generate_with_timeout


def body_shape(response):
    """Hình dạng của body chat/completions, không lấy nội dung."""
    row = {"body_bytes": len(response.content), "content_type": response.headers.get("content-type")}
    try:
        body = response.json()
    except Exception as exc:
        row.update(json_error=type(exc).__name__, blank_body=not response.content.strip())
        return row
    if not isinstance(body, dict):
        row["body_type"] = type(body).__name__
        return row
    choices = body.get("choices")
    row.update(keys=sorted(body), model=body.get("model"), provider=body.get("provider"),
               choices=len(choices) if isinstance(choices, list) else None)
    error = body.get("error")
    if isinstance(error, dict):
        row["error_code"], row["error_message"] = error.get("code"), str(error.get("message"))[:300]
    if isinstance(choices, list) and choices and isinstance(choices[0], dict):
        first = choices[0]
        message = first.get("message") if isinstance(first.get("message"), dict) else {}
        content = message.get("content")
        row.update(finish_reason=first.get("finish_reason"), native_finish_reason=first.get("native_finish_reason"),
                   message_keys=sorted(message), content_type_py=type(content).__name__,
                   content_chars=len(content) if isinstance(content, str) else None,
                   reasoning_chars=len(message["reasoning"]) if isinstance(message.get("reasoning"), str) else None)
        if isinstance(first.get("error"), dict):
            row["choice_error_code"] = first["error"].get("code")
            row["choice_error_message"] = str(first["error"].get("message"))[:300]
    usage = body.get("usage") if isinstance(body.get("usage"), dict) else {}
    details = usage.get("completion_tokens_details") or {}
    row.update(prompt_tokens=usage.get("prompt_tokens"), completion_tokens=usage.get("completion_tokens"),
               reasoning_tokens=details.get("reasoning_tokens"))
    return row


def trace_openrouter_chat():
    try:
        from rag.generation import openrouter
    except ImportError:
        return
    original_init = openrouter.OpenRouterLanguageModel.__init__

    def init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        post = self._client.post

        def traced_post(url, **kw):
            payload = kw.get("json") or {}
            row = {"at": time.time(), "model_requested": payload.get("model"), "max_tokens": payload.get("max_tokens")}
            started = time.perf_counter()
            try:
                response = post(url, **kw)
                row["status"] = response.status_code
                row.update(body_shape(response))
                return response
            except Exception as exc:  # gồm cả lỗi đứt kết nối khi đang đọc body
                row["exception"] = type(exc).__name__
                row["exception_message"] = str(exc)[:300]
                raise
            finally:
                row["ms"] = int((time.perf_counter() - started) * 1000)
                append(llm_http_path, row)

        self._client.post = traced_post

    openrouter.OpenRouterLanguageModel.__init__ = init

    class Caught(logging.Handler):
        def emit(self, record):
            exc = sys.exc_info()[1]  # cảnh báo được ghi ngay trong khối except của code RAG
            if record.levelno >= logging.WARNING and exc is not None:
                append(llm_http_path, {"at": time.time(), "rag_caught": type(exc).__name__,
                                       "detail": str(exc)[:300], "log": record.getMessage()})

    openrouter.logger.addHandler(Caught())


def trace_reranking():
    try:
        from rag.retrieval import reranker as reranker_module
        from rag.retrieval.openrouter_reranker import OpenRouterReranker
    except ImportError:
        return
    if not hasattr(reranker_module, "logger"):
        return
    handler = logging.FileHandler(rerank_log_path)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    handler.addFilter(lambda record: record.getMessage().startswith("Reranking status="))
    reranker_module.logger.addHandler(handler)
    reranker_module.logger.setLevel(logging.INFO)

    def chunk_row(item):
        c = item.chunk
        return [c.get("chunk_id"), c.get("file_path"), c.get("start_line"), c.get("end_line")]

    original_retrieve = reranker_module.RerankingRetriever.retrieve

    def retrieve(self, index_id, query, top_k=10):
        seen = {}
        inner = self.retriever

        class Spy:
            def retrieve(_, *args, **kwargs):
                seen["candidates"] = inner.retrieve(*args, **kwargs)
                seen["hybrid_ms"] = int((time.perf_counter() - started) * 1000)
                return seen["candidates"]

        # RerankingRetriever được tạo mới cho mỗi lượt, nên thay retriever bên trong không ảnh hưởng lượt khác.
        self.retriever = Spy()
        started = time.perf_counter()
        try:
            results = original_retrieve(self, index_id, query, top_k=top_k)
        finally:
            self.retriever = inner
        append(rerank_trace_path, {
            "at": time.time(), "question_sha256": digest(query), "top_k": top_k,
            "reranked": any(r.rerank_score is not None for r in results),
            "hybrid_ms": seen.get("hybrid_ms"), "total_ms": int((time.perf_counter() - started) * 1000),
            "candidates": [chunk_row(c) for c in seen.get("candidates", [])],
            "results": [chunk_row(r) + [r.rerank_score, r.relevance_score] for r in results],
        })
        return results

    reranker_module.RerankingRetriever.retrieve = retrieve

    original_init = OpenRouterReranker.__init__

    def init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        post = self._client.post

        def traced_post(url, **kw):
            payload = kw.get("json") or {}
            row = {"at": time.time(), "question_sha256": digest(payload.get("query", "")),
                   "documents": len(payload.get("documents") or []), "top_n": payload.get("top_n")}
            started = time.perf_counter()
            try:
                response = post(url, **kw)
                row["status"] = response.status_code
                row["provider_header"] = {k: v for k, v in response.headers.items() if "provider" in k.lower()}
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
                append(rerank_http_path, row)

        self._client.post = traced_post

    OpenRouterReranker.__init__ = init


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
trace_reranking()
trace_llm_latency()
trace_openrouter_chat()
multi_query.validate_citations = traced("multi", multi_query.validate_citations)
service.validate_citations = traced("single", service.validate_citations)
settings = get_settings()
print(f"LLM provider={settings.llm_provider} models={settings.openrouter_model_list} "
      f"embedding_provider={getattr(settings, 'embedding_provider', 'local')} "
      f"embedding_model={settings.openrouter_embedding_model if getattr(settings, 'embedding_provider', 'local') == 'openrouter' else settings.embedding_model}",
      f" reranker_provider={getattr(settings, 'reranker_provider', None)} "
      f"reranker_model={getattr(settings, 'openrouter_reranker_model', None)}",
      flush=True)

import uvicorn  # noqa: E402

uvicorn.run("api.main:app", host="127.0.0.1", port=int(os.environ.get("RAG_PORT", "8000")))
