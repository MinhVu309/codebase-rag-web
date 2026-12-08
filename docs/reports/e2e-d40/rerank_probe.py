#!/usr/bin/env python3
"""Đo hạng và điểm rerank của CẢ 32 ứng viên hybrid (service chỉ xin 8 điểm đầu). Chỉ đọc, không sửa repo RAG.

Dùng đúng embedder, HybridRetriever và reranker mà service tạo từ .env, trên các index của lần chạy E2E.
Mỗi cặp (câu hỏi, index) gọi OpenRouter /rerank một lần với top_n = số ứng viên. Cần DỪNG uvicorn trước vì
Qdrant local khoá thư mục. Không ghi câu hỏi, khoá hay index id ra file.

    RAG_DIR=... QDRANT_PATH=... EMBEDDING_CACHE_PATH=... INDEX_STORAGE_PATH=... \\
        <RAG_DIR>/.venv/bin/python rerank_probe.py --index A=idx_... --index B=idx_... --index SJS=idx_... --out rerank_probe.json
"""
import argparse
import hashlib
import json
import os
import time

# relevance_probe tự chdir vào RAG_DIR và thêm vào sys.path; dùng lại bộ câu hỏi và đáp án của nó.
from relevance_probe import (CASES, CHUNKER_VERSION, ORIG_CWD, TOP_K, BM25Retriever, CachedEmbedder, DenseRetriever,
                             HybridRetriever, QdrantVectorStore, SQLiteEmbeddingCache, get_settings, is_correct)
from rag.embeddings.factory import build_embedder
from rag.retrieval.reranker_factory import build_reranker

CANDIDATES = TOP_K * 4  # như RerankingRetriever: min(top_k * 4, 50)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", action="append", required=True, help="NHÃN=index_id (A, B, SJS)")
    ap.add_argument("--out", default="rerank_probe.json")
    args = ap.parse_args()
    idx = dict(x.split("=", 1) for x in args.index)

    settings = get_settings()
    cache = SQLiteEmbeddingCache(settings.embedding_cache_path, chunker_version=CHUNKER_VERSION, header_enabled=False)
    dense = DenseRetriever(CachedEmbedder(build_embedder(settings), cache), QdrantVectorStore(path=settings.qdrant_path))
    reranker = build_reranker(settings)
    calls = []
    post = reranker._client.post

    def traced_post(url, **kw):
        started = time.perf_counter()
        response = post(url, **kw)
        calls.append({"status": response.status_code, "ms": int((time.perf_counter() - started) * 1000),
                      "usage": response.json().get("usage") if response.status_code == 200 else None})
        return response

    reranker._client.post = traced_post
    print(f"reranker={reranker.provider} model={reranker.model_name}")

    out = []
    for label, group, vi, en, expected in CASES:
        for lang, question in (("vi", vi), ("en", en)):
            for ilabel, exp in expected.items():
                if ilabel not in idx:
                    continue
                hybrid = HybridRetriever(dense, BM25Retriever(settings.index_storage_path))
                candidates = hybrid.retrieve(idx[ilabel], question, top_k=CANDIDATES)
                hybrid_rank = {c.chunk["chunk_id"]: c.rank for c in candidates}
                ranked = reranker.rerank(question, candidates, top_k=len(candidates))
                out.append({
                    "case": label, "lang": lang, "index": ilabel,
                    "question_sha256": hashlib.sha256(question.encode()).hexdigest(),
                    "has_answer": bool(exp),
                    "candidates": [{
                        "chunk_id": r.chunk["chunk_id"],
                        "file": f'{r.chunk["file_path"]}:{r.chunk["start_line"]}-{r.chunk["end_line"]}',
                        "hybrid_rank": hybrid_rank[r.chunk["chunk_id"]], "rerank_rank": r.rank,
                        "rerank_score": round(r.rerank_score, 4), "correct": is_correct(r.chunk, exp),
                    } for r in ranked],
                })
    with open(os.path.join(ORIG_CWD, args.out), "w") as f:
        json.dump({"calls": calls, "turns": out}, f, ensure_ascii=False, indent=1)
    print(f"{len(out)} lượt, {len(calls)} request /rerank -> {args.out}")


if __name__ == "__main__":
    main()
