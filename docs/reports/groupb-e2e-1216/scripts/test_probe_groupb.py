"""Ca thử mức hàm cho relevance gate Group B (PR #32), chạy trên code RAG ở 51c18b9, không sửa code RAG.

B05/B06: biên 0.449 / 0.450 (OpenRouter và legacy). B07: có rerank_score nhưng thiếu relevance_score -> fail closed.
Thêm: provider được gắn qua RerankingRetriever; rerank lỗi -> quay về Hybrid và dùng cổng legacy.
Chạy: cd codebase-rag-service && .venv/bin/pytest -q /tmp/v32/harness/test_probe_groupb.py
"""
from rag.generation.multi_query import _relevant_results
from rag.retrieval.dense import RetrievedChunk
from rag.retrieval.reranker import RerankingRetriever


def ck(i, *, score=0.0, rel=None, rr=None, prov=None, text="def f(): pass"):
    return RetrievedChunk(chunk={"chunk_id": f"c{i}", "text": text}, score=score, rank=i,
                          relevance_score=rel, rerank_score=rr, rerank_provider=prov)


def kept(items):
    return [x.chunk["chunk_id"] for x in _relevant_results(items)]


def test_b05_openrouter_0449_rejected():
    assert kept([ck(1, score=0.449, rel=0.449, rr=0.449, prov="openrouter")]) == []


def test_b06_openrouter_0450_accepted():
    assert kept([ck(1, score=0.45, rel=0.45, rr=0.45, prov="openrouter")]) == ["c1"]


def test_b05_b06_legacy_boundary():
    assert kept([ck(1, score=0.449), ck(2, score=0.45), ck(3, rel=0.449, score=0.9), ck(4, rel=0.45, score=0.0)]) == ["c2", "c4"]


def test_b07_rerank_without_relevance_fails_closed():
    assert kept([ck(1, score=0.99, rr=0.99, prov="openrouter"), ck(2, score=0.99, rr=0.99, prov=None)]) == []


def test_r03_and_vat_scores_from_e2e():
    items = [ck(1, rel=0.77, rr=0.77, prov="openrouter"), ck(2, rel=0.60, rr=0.60, prov="openrouter"),
             ck(3, rel=0.43, rr=0.43, prov="openrouter"), ck(4, rel=0.35, rr=0.35, prov="openrouter"),
             ck(5, rel=0.29, rr=0.29, prov="openrouter")]
    assert kept(items) == ["c1", "c2"]


def test_empty_text_never_evidence():
    assert kept([ck(1, rel=0.9, rr=0.9, prov="openrouter", text="  ")]) == []


class _Base:
    def __init__(self, items):
        self.items = items

    def retrieve(self, index_id, question, top_k=8):
        return self.items[:top_k]


class _FakeOpenRouter:
    provider = "openrouter"
    model_name = "fake"

    def __init__(self, scores=None, fail=False):
        self.scores, self.fail = scores, fail

    def rerank(self, query, candidates, *, top_k):
        if self.fail:
            raise TimeoutError("rerank timeout")
        out = []
        for r, (c, s) in enumerate(sorted(zip(candidates, self.scores), key=lambda p: -p[1]), start=1):
            out.append(RetrievedChunk(chunk=c.chunk, score=s, rank=r, relevance_score=s, hybrid_score=c.score, rerank_score=s))
        return out[:top_k]


def test_provider_attached_and_gate_uses_openrouter_threshold():
    base = [ck(i, score=0.03, rel=0.9) for i in range(1, 4)]
    rr = RerankingRetriever(_Base(base), _FakeOpenRouter(scores=[0.80, 0.449, 0.45]))
    res = rr.retrieve("idx", "q", top_k=3)
    assert {x.rerank_provider for x in res} == {"openrouter"}
    assert sorted(kept(res)) == ["c1", "c3"]


def test_rerank_failure_falls_back_to_hybrid_with_legacy_gate():
    base = [ck(1, score=0.03, rel=0.62), ck(2, score=0.02, rel=0.30)]
    rr = RerankingRetriever(_Base(base), _FakeOpenRouter(fail=True))
    res = rr.retrieve("idx", "q", top_k=2)
    assert all(x.rerank_score is None for x in res)
    assert kept(res) == ["c1"]
