"""Chạy RAG (api.main:app) kèm một lớp ghi log truy xuất và kết quả relevance gate, KHÔNG sửa code RAG.

Bọc rag.generation.multi_query._retrieve_for_index để ghi mỗi lần một index bị search
(index_id, số chunk, path/line, score/relevance/rerank) vào file JSONL (RETRIEVAL_LOG).
Dùng: cd codebase-rag-service && RETRIEVAL_LOG=/tmp/x.jsonl .venv/bin/python rag_probe_launcher.py --port 8001
"""
import json, os, sys, time, threading
sys.path.insert(0, os.getcwd())
import uvicorn
from rag.generation import multi_query as mq

LOG = os.environ.get("RETRIEVAL_LOG", "/tmp/rag_retrieval.jsonl")
_lock = threading.Lock()
_orig = mq._retrieve_for_index


def _wrapped(**kw):
    t0 = time.time()
    err = None
    res = []
    try:
        res = _orig(**kw)
        return res
    except Exception as exc:  # noqa: BLE001
        err = type(exc).__name__
        raise
    finally:
        rec = {
            "ts": t0, "index_id": kw.get("index_id"), "mode": kw.get("mode"), "rerank": kw.get("rerank"),
            "top_k": kw.get("top_k"), "error": err, "ms": int((time.time() - t0) * 1000),
            "chunks": [
                {"chunk_id": r.chunk.get("chunk_id"), "path": r.chunk.get("file_path") or r.chunk.get("path"), "language": r.chunk.get("language"), "start": r.chunk.get("start_line"), "end": r.chunk.get("end_line"),
                 "score": r.score, "relevance": r.relevance_score, "hybrid": r.hybrid_score, "rerank": r.rerank_score, "provider": getattr(r, "rerank_provider", None)}
                for r in (res or [])
            ],
        }
        with _lock, open(LOG, "a") as f:
            f.write(json.dumps(rec) + "\n")


mq._retrieve_for_index = _wrapped

# Ghi kết quả relevance gate: mỗi lần _relevant_results chạy, chunk nào giữ / loại.
_orig_gate = mq._relevant_results


def _gate(results):
    kept = _orig_gate(results)
    kept_ids = {id(x) for x in kept}
    rec = {"ts": time.time(), "event": "gate", "chunks": [
        {"chunk_id": r.chunk.get("chunk_id"), "path": r.chunk.get("file_path") or r.chunk.get("path"),
         "start": r.chunk.get("start_line"), "end": r.chunk.get("end_line"), "relevance": r.relevance_score,
         "rerank": r.rerank_score, "provider": getattr(r, "rerank_provider", None), "kept": id(r) in kept_ids}
        for r in results]}
    with _lock, open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")
    return kept


mq._relevant_results = _gate

# Ghi token của từng lượt sinh (để đối chiếu usage cộng dồn khi fallback sinh lại lần hai).
from rag.generation import openrouter as _orm  # noqa: E402


def _wrap_gen(name):
    orig = getattr(_orm.OpenRouterLanguageModel, name)

    def inner(self, **kw):
        t0 = time.time()
        err, res = None, None
        q0 = str(kw.get("question") or "")
        # Chỉ prompt của lượt sinh lại sau fallback do generation (v0.5) có hai câu này.
        is_fb = ("The first generation from Focus returned no evidence" in q0) or ("Câu trả lời trước từ Focus chưa đủ bằng chứng" in q0)
        try:
            # Tiêm lỗi chỉ cho lượt sinh fallback (lượt 2), không sửa code RAG: FAIL_FALLBACK_GENERATION=timeout|llm_error
            fault = os.environ.get("FAIL_FALLBACK_GENERATION")
            if is_fb and fault == "timeout":
                raise TimeoutError("injected fallback generation timeout")
            if is_fb and fault == "llm_error":
                from rag.generation.base import LLMError
                raise LLMError("injected fallback generation error")
            res = orig(self, **kw)
            return res
        except Exception as exc:  # noqa: BLE001
            err = type(exc).__name__
            raise
        finally:
            rec = {"ts": t0, "event": "generation", "method": name, "error": err, "ms": int((time.time() - t0) * 1000),
                   "fallback_prompt": is_fb,
                   "input_tokens": getattr(res, "input_tokens", None), "output_tokens": getattr(res, "output_tokens", None)}
            with _lock, open(LOG, "a") as f:
                f.write(json.dumps(rec) + "\n")
    setattr(_orm.OpenRouterLanguageModel, name, inner)


_wrap_gen("generate_with_timeout")

if __name__ == "__main__":
    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8001
    uvicorn.run("api.main:app", host="127.0.0.1", port=port, workers=1)
