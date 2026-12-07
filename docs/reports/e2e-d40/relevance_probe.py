#!/usr/bin/env python3
"""Đo phân bố relevance_score của RAG (hybrid) trên các index đã có. Chỉ đọc, không sửa repo RAG.

Dùng lại đúng các lớp RAG dùng trong multi_query.py (DenseRetriever, BM25Retriever, HybridRetriever) và công thức
relevance = 0.7 * dense + 0.3 * lexical (chuẩn hoá), ngưỡng 0.45. Cần DỪNG uvicorn trước vì Qdrant local khoá thư mục.

    RAG_DIR=/duong/dan/codebase-rag-service <RAG_DIR>/.venv/bin/python relevance_probe.py \
        --index A=idx_... --index B=idx_... --index SJS=idx_... --out relevance_probe.json

Không in hay ghi khoá API nào; không gọi LLM. Nếu RAG dùng embedding OpenRouter, câu hỏi chưa có trong cache sẽ gọi API.
"""
import argparse
import json
import os
import sys

ORIG_CWD = os.getcwd()
rag_dir = os.environ["RAG_DIR"]
os.chdir(rag_dir)
sys.path.insert(0, rag_dir)

from rag.config import get_settings  # noqa: E402
from rag.embeddings.cache import CachedEmbedder, SQLiteEmbeddingCache  # noqa: E402
from rag.embeddings.sentence_transformer import SentenceTransformerEmbedder  # noqa: E402
from rag.parsing.chunking import CHUNKER_VERSION  # noqa: E402
from rag.retrieval.bm25 import BM25Retriever  # noqa: E402
from rag.retrieval.dense import DenseRetriever  # noqa: E402
from rag.retrieval.hybrid import HybridRetriever  # noqa: E402
from rag.vectorstore.qdrant_store import QdrantVectorStore  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sjs_new_questions import SJS_NEW_QUESTIONS  # noqa: E402

GATE = 0.45
TOP_K = 8

# (nhãn câu hỏi, index cần đo, câu VI, câu EN, các đoạn "đúng": {index: [(đường dẫn/tiền tố, dòng đầu, dòng cuối)]})
A_FILE, B_FILE = "api/main.py", "client/orders.py"
CASES = [
    ("F05 (đáp án ở B)", "fixture",
     "Client Python lấy total_after_discount từ API như thế nào?",
     "How does the Python client get total_after_discount from the API?",
     {"A": [], "B": [(B_FILE, 4, 9)]}),
    ("F05b (đáp án ở B, không trùng token)", "fixture",
     "Client Python dùng thư viện HTTP nào và xử lý lỗi HTTP ra sao?",
     "Which HTTP library does the Python client use and how does it handle HTTP errors?",
     {"A": [], "B": [(B_FILE, 4, 9)]}),
    ("R03/F02 (đáp án ở A)", "fixture",
     "Model OrderResponse trong API định nghĩa những field nào và hàm load_order làm gì?",
     "Which fields does the OrderResponse model in the API define and what does load_order do?",
     {"A": [(A_FILE, 5, 7), (A_FILE, 23, 25)], "B": []}),
    ("VAT (không repo nào có)", "fixture",
     "Hàm tính thuế VAT nằm ở đâu?", "Where is the VAT calculation function?", {"A": [], "B": []}),
    ("BOTH (cần cả hai)", "fixture",
     "Trường total_after_discount đi từ API tới client như thế nào? Hàm get_order ở mỗi repo làm gì?",
     "How does total_after_discount travel from the API to the client? What does get_order do in each repo?",
     {"A": [(A_FILE, 13, 20), (A_FILE, 5, 7)], "B": [(B_FILE, 4, 9)]}),
    ("J1 routers", "SJS",
     "Backend có những router nào và mỗi router phụ trách việc gì?",
     "Which routers does the backend have and what is each router responsible for?",
     {"SJS": [("backend/app/main.py", 33, 38), ("backend/app/routers/", 1, 9999)]}),
    ("J2 create_access_token", "SJS",
     "Hàm create_access_token tạo token như thế nào?", "How does the create_access_token function create a token?",
     {"SJS": [("backend/app/services/auth_service.py", 21, 26)]}),
    ("J3 analyze flow", "SJS",
     "Khi gọi POST /api/entries/{id}/analyze thì backend xử lý những bước nào?",
     "What steps does the backend take when POST /api/entries/{id}/analyze is called?",
     {"SJS": [("backend/app/routers/entries.py", 87, 96), ("backend/app/services/ai_service.py", 30, 114)]}),
    ("J4 confirmed", "SJS",
     "Khi nào một tình trạng sức khỏe tâm thần của người dùng được đánh dấu confirmed?",
     "When is a user's mental health condition marked as confirmed?",
     {"SJS": [("backend/app/services/condition_service.py", 54, 460)]}),
    ("J5 triggered_emotions", "SJS",
     "Danh sách triggered_emotions được tính như thế nào và những nhãn cảm xúc nào bị loại?",
     "How is the triggered_emotions list computed and which emotion labels are excluded?",
     {"SJS": [("Module/api/services/module1.py", 21, 55)]}),
    ("J6 admin toggle", "SJS",
     "Admin vô hiệu hóa một người dùng như thế nào, có chặn tự vô hiệu hóa chính mình không?",
     "How does an admin deactivate a user, and is self-deactivation prevented?",
     {"SJS": [("backend/app/services/admin_service.py", 93, 115), ("backend/app/routers/admin.py", 41, 47)]}),
]


CASES += [(cid, "SJS", vi, en, {"SJS": exp}) for cid, vi, en, exp, _ in SJS_NEW_QUESTIONS]


def is_correct(chunk, expected):
    path, s, e = chunk["file_path"], int(chunk["start_line"]), int(chunk["end_line"])
    for p, lo, hi in expected:
        same = path.startswith(p) if p.endswith("/") else path == p
        if same and s <= hi and e >= lo:
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", action="append", required=True, help="NHÃN=index_id (A, B, SJS)")
    ap.add_argument("--out", default="relevance_probe.json")
    ap.add_argument("--deep-out", help="ghi thêm điểm của MỌI chunk đúng, kể cả chunk không lọt top-8")
    args = ap.parse_args()
    idx = dict(x.split("=", 1) for x in args.index)

    settings = get_settings()
    try:  # RAG có factory (PR #17): đo bằng đúng embedder mà service dùng
        from rag.embeddings.factory import build_embedder
    except ImportError:
        base = SentenceTransformerEmbedder(model_name=settings.embedding_model, device=settings.embedding_device)
    else:
        base = build_embedder(settings)
    print(f"embedder={type(base).__name__} model={base.model_name} dim={base.dim}")
    cache = SQLiteEmbeddingCache(settings.embedding_cache_path, chunker_version=CHUNKER_VERSION, header_enabled=False)
    store = QdrantVectorStore(path=settings.qdrant_path)
    dense = DenseRetriever(CachedEmbedder(base, cache), store)
    root = settings.index_storage_path

    rows, deep = [], []
    for label, group, vi, en, expected in CASES:
        for lang, q in (("vi", vi), ("en", en)):
            for ilabel, exp in expected.items():
                if ilabel not in idx:
                    continue
                bm25 = BM25Retriever(root)
                hybrid = HybridRetriever(dense, bm25)
                d = {r.chunk["chunk_id"]: r.relevance_score for r in dense.retrieve(idx[ilabel], q, top_k=TOP_K)}
                l = {r.chunk["chunk_id"]: r.relevance_score for r in bm25.retrieve(idx[ilabel], q, top_k=TOP_K)}
                if args.deep_out and exp:
                    # Điểm riêng của từng chunk đúng khi không cắt top-8. relevance_if_candidate chỉ là giả định:
                    # trong hệ thống thật, điểm dense/lexical của chunk ngoài top-8 danh sách đó được tính là 0.
                    every_d = dense.retrieve(idx[ilabel], q, top_k=1000)
                    every_l = {r.chunk["chunk_id"]: r for r in bm25.retrieve(idx[ilabel], q, top_k=1000)}
                    served = {r.chunk["chunk_id"]: r for r in hybrid.retrieve(idx[ilabel], q, top_k=TOP_K)}
                    for r in every_d:
                        if not is_correct(r.chunk, exp):
                            continue
                        cid = r.chunk["chunk_id"]
                        lx = every_l.get(cid)
                        deep.append({
                            "case": label, "lang": lang,
                            "file": f'{r.chunk["file_path"]}:{r.chunk["start_line"]}-{r.chunk["end_line"]}',
                            "dense": round(r.relevance_score, 4), "dense_rank": r.rank,
                            "lexical": round(lx.relevance_score, 4) if lx else 0.0, "lexical_rank": lx.rank if lx else None,
                            "relevance_if_candidate": round(0.7 * r.relevance_score + 0.3 * (lx.relevance_score if lx else 0.0), 4),
                            "in_top8": cid in served,
                            "served_rank": served[cid].rank if cid in served else None,
                            "served_relevance": round(served[cid].relevance_score, 4) if cid in served else None,
                        })
                for r in hybrid.retrieve(idx[ilabel], q, top_k=TOP_K):
                    cid = r.chunk["chunk_id"]
                    rows.append({
                        "case": label, "lang": lang, "index": ilabel, "rank": r.rank,
                        "file": f'{r.chunk["file_path"]}:{r.chunk["start_line"]}-{r.chunk["end_line"]}',
                        "relevance": round(r.relevance_score, 4),
                        "dense": round(d.get(cid, 0.0), 4), "lexical": round(l.get(cid, 0.0), 4),
                        "correct": is_correct(r.chunk, exp), "passes_gate": r.relevance_score >= GATE,
                    })
    with open(os.path.join(ORIG_CWD, args.out), "w") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    print(f"{len(rows)} dòng -> {args.out}")
    if args.deep_out:
        with open(os.path.join(ORIG_CWD, args.deep_out), "w") as f:
            json.dump(deep, f, ensure_ascii=False, indent=1)
        print(f"{len(deep)} dòng -> {args.deep_out}")


if __name__ == "__main__":
    main()
