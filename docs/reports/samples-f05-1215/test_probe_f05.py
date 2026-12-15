import time
from pathlib import Path
import pytest, yaml
from tests.test_multi_query import setup, make_chunk, make_result
from rag.generation.multi_query import run_multi_query
from rag.generation.base import LLMError
from rag.retrieval.dense import RetrievedChunk

def G(text, i=3, o=2):
    return type("G", (), {"text": text, "input_tokens": i, "output_tokens": o})()

class Seq:
    def __init__(self, steps):
        self.steps = list(steps); self.calls = 0; self.prompts = []
    def generate(self, *, question, context):
        self.calls += 1; self.prompts.append((question, context))
        s = self.steps.pop(0)
        return s() if callable(s) else s

SCOPE = [
    {"repository_id": "repo-focus", "index_id": "idx_focus", "display_name": "Focused Repo"},
    {"repository_id": "repo-scope", "index_id": "idx_scope", "display_name": "Scope Repo"},
]
ROWS = {"idx_focus": {"status": "ready", "commit_sha": "a"*40},
        "idx_scope": {"status": "ready", "commit_sha": "b"*40},
        "idx_outside": {"status": "ready", "commit_sha": "c"*40}}

def run(tmp_path, model, chunks=None, timeout=60.0, rerank_like=False):
    def r(cid, txt, sc):
        if rerank_like:
            return RetrievedChunk(make_chunk(cid, txt), score=sc, rank=1, rerank_score=sc)
        return make_result(make_chunk(cid, txt), score=sc)
    chunks = chunks or {
        "idx_focus": [r("focus1", "focus chunk", 0.91)],
        "idx_scope": [r("scope1", "scope chunk", 0.93)],
        "idx_outside": [r("out1", "outside chunk", 0.99)],
    }
    root, service, _m, registry = setup(tmp_path, chunks, ROWS)
    seen = []
    orig = service.retriever.retrieve
    def spy(index_id, question, top_k=10):
        seen.append(index_id); return orig(index_id, question, top_k)
    service.retriever.retrieve = spy
    service.language_model = model
    res = run_multi_query(question="Where is the requested behavior implemented?",
        scope=SCOPE, focus_repository_ids=["repo-focus"], top_k=8, mode="dense",
        rerank=False, query_service=service, registry=registry,
        index_storage_path=root, timeout_seconds=timeout)
    return res, seen

def test_p1_second_llm_error_turns_no_evidence_into_502(tmp_path):
    def boom(): raise LLMError("provider down")
    m = Seq([G("NO_EVIDENCE"), boom])
    with pytest.raises(LLMError):
        run(tmp_path, m)

def test_p2_slow_first_generation(tmp_path):
    def slow(): time.sleep(1.2); return G("NO_EVIDENCE")
    m = Seq([slow, G("x [2]")])
    res, seen = run(tmp_path, m, timeout=1.0)
    print("P2", res["execution_status"], res["answer_status"], res["focus"], [(o["repository_id"],o["outcome"],o["reason"]) for o in res["repository_outcomes"]])

def test_p3_fallback_reason_not_in_contract_enum(tmp_path):
    res, _ = run(tmp_path, Seq([G("NO_EVIDENCE"), G("Found [2].")]))
    spec = yaml.safe_load(Path("contracts/openapi.yaml").read_text(encoding="utf-8"))
    def find(o):
        if isinstance(o, dict):
            if "fallback_reason" in o and isinstance(o["fallback_reason"], dict) and "enum" in o["fallback_reason"]:
                return o["fallback_reason"]["enum"]
            for v in o.values():
                e = find(v)
                if e: return e
    enum = find(spec)
    print("enum", enum, "got", res["focus"]["fallback_reason"])
    assert res["focus"]["fallback_reason"] not in enum

def test_p4_usage_counts_only_second_call(tmp_path):
    res, _ = run(tmp_path, Seq([G("NO_EVIDENCE", 100, 50), G("Found [2].", 7, 5)]))
    print("usage", res["usage"])
    assert res["usage"] == {"input_tokens": 7, "output_tokens": 5}

def test_p5_scope_limit_kept(tmp_path):
    res, seen = run(tmp_path, Seq([G("NO_EVIDENCE"), G("Found [2].")]))
    print("seen", seen, "answer", res["answer"][:200], res["citations"])
    assert "idx_outside" not in seen and sorted(set(seen)) == ["idx_focus", "idx_scope"]
    assert seen.count("idx_scope") == 1

def test_p6_focus_answered_no_fallback(tmp_path):
    m = Seq([G("Focus answer [1].")])
    res, seen = run(tmp_path, m)
    assert m.calls == 1 and seen == ["idx_focus"]
    assert res["focus"]["fallback_triggered"] is False

def test_p7_rerank_like_focus_wrong_answer_still_no_fallback(tmp_path):
    # rerank_score set, relevance_score None: gate bypassed, Focus "has evidence".
    m = Seq([G("Wrong but cited [1].")])
    res, seen = run(tmp_path, m, rerank_like=True, chunks={
        "idx_focus": [RetrievedChunk(make_chunk("f", "unrelated"), score=0.05, rank=1, rerank_score=0.05)],
        "idx_scope": [RetrievedChunk(make_chunk("s", "right"), score=0.9, rank=1, rerank_score=0.9)]})
    print(res["repository_outcomes"])
    assert res["focus"]["fallback_triggered"] is False and seen == ["idx_focus"]

def test_p8_rerank_like_focus_noevidence_now_falls_back(tmp_path):
    m = Seq([G("[[NO_EVIDENCE]]"), G("Found [2].")])
    res, seen = run(tmp_path, m, chunks={
        "idx_focus": [RetrievedChunk(make_chunk("f", "unrelated"), score=0.05, rank=1, rerank_score=0.05)],
        "idx_scope": [RetrievedChunk(make_chunk("s", "right"), score=0.9, rank=1, rerank_score=0.9)]})
    print(res["focus"], res["answer_status"], res["answer"][:160])
    assert res["focus"]["fallback_triggered"] and res["answer_status"] == "answered"

def test_p9_fallback_no_evidence_in_scope(tmp_path):
    m = Seq([G("NO_EVIDENCE")])
    res, seen = run(tmp_path, m, chunks={
        "idx_focus": [make_result(make_chunk("f", "focus"), score=0.9)],
        "idx_scope": [make_result(make_chunk("s", "weak"), score=0.1)]})
    print(res["focus"], res["answer_status"], [ (o["repository_id"],o["outcome"]) for o in res["repository_outcomes"]])
    assert m.calls == 1 and res["answer_status"] == "no_evidence"

def test_p10_vietnamese_prompt_and_disclosure(tmp_path):
    m = Seq([G("[[NO_EVIDENCE]]"), G("Nằm ở đây [2].")])
    root_res = None
    chunks = None
    res, _ = run(tmp_path, m)
    print("Q2:", m.prompts[1][0][:400])

def test_p11_second_generation_short_budget_504(tmp_path):
    class M:
        calls = 0
        def generate_with_timeout(self, *, question, context, timeout_seconds):
            self.calls += 1
            if self.calls == 1:
                time.sleep(0.7); return G("[[NO_EVIDENCE]]")
            if timeout_seconds < 0.5:
                raise TimeoutError("provider read timeout")
            return G("Found [2].")
    with pytest.raises(TimeoutError):
        run(tmp_path, M(), timeout=1.0)
