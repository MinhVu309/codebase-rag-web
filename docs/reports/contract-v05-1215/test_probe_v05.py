"""Ca thử contract 0.5.0 (fallback Focus -> Scope khi LLM trả NO_EVIDENCE).

Chạy trong repo RAG ở commit 14d43d3:  PYTHONPATH=. pytest -q -rA <file>
Dùng lại helper của tests/test_multi_query.py. Mỗi ca ứng với một dòng trong ma trận kiểm thử.
"""
import time
from pathlib import Path

import yaml

from rag.generation.base import LLMError
from rag.generation.multi_query import run_multi_query
from rag.retrieval.dense import RetrievedChunk
from tests.test_multi_query import make_chunk, make_result, setup


def G(text, i=3, o=2):
    return type("G", (), {"text": text, "input_tokens": i, "output_tokens": o})()


class Seq:
    def __init__(self, steps):
        self.steps = list(steps)
        self.calls = 0
        self.prompts = []

    def generate(self, *, question, context):
        self.calls += 1
        self.prompts.append((question, context))
        s = self.steps.pop(0)
        return s() if callable(s) else s


SCOPE = [
    {"repository_id": "repo-focus", "index_id": "idx_focus", "display_name": "Focused Repo"},
    {"repository_id": "repo-scope", "index_id": "idx_scope", "display_name": "Scope Repo"},
]
ROWS = {
    "idx_focus": {"status": "ready", "commit_sha": "a" * 40},
    "idx_scope": {"status": "ready", "commit_sha": "b" * 40},
    "idx_outside": {"status": "ready", "commit_sha": "c" * 40},
}


def run(tmp_path, model, chunks=None, timeout=60.0, question="Where is the requested behavior implemented?"):
    chunks = chunks or {
        "idx_focus": [make_result(make_chunk("focus1", "focus chunk"), score=0.91)],
        "idx_scope": [make_result(make_chunk("scope1", "scope chunk"), score=0.93)],
        "idx_outside": [make_result(make_chunk("out1", "outside chunk"), score=0.99)],
    }
    root, service, _m, registry = setup(tmp_path, chunks, ROWS)
    seen = []
    orig = service.retriever.retrieve

    def spy(index_id, q, top_k=10):
        seen.append(index_id)
        return orig(index_id, q, top_k)

    service.retriever.retrieve = spy
    service.language_model = model
    res = run_multi_query(
        question=question, scope=SCOPE, focus_repository_ids=["repo-focus"], top_k=8,
        mode="dense", rerank=False, query_service=service, registry=registry,
        index_storage_path=root, timeout_seconds=timeout,
    )
    return res, seen


def outcomes(res):
    return [(o["repository_id"], o["outcome"], o["reason"]) for o in res["repository_outcomes"]]


def schema_props(name):
    spec = yaml.safe_load(Path("contracts/openapi.yaml").read_text(encoding="utf-8"))
    return spec, spec["components"]["schemas"][name]


# F05: Focus trả NO_EVIDENCE -> tìm Scope đúng một lần, không đụng repo ngoài Scope
def test_v01_f05_fallback_once_scope_only(tmp_path):
    m = Seq([G("NO_EVIDENCE", 100, 50), G("Found it [2].", 7, 5)])
    res, seen = run(tmp_path, m)
    print("V01", seen, res["focus"], res["answer_status"], res["execution_status"], outcomes(res))
    print("V01 answer:", res["answer"][:240])
    print("V01 citations:", [(c["repository_id"], c["index_id"], c["commit_sha"][:7]) for c in res["citations"]])
    assert seen.count("idx_scope") == 1 and "idx_outside" not in seen
    assert m.calls == 2
    assert res["focus"]["fallback_triggered"] is True
    assert res["focus"]["fallback_reason"] == "focused_generation_no_evidence"
    assert res["focus"]["fallback_repository_ids"] == ["repo-scope"]
    assert res["answer_status"] == "answered" and res["execution_status"] == "completed"
    # citation trỏ repo thật sự cung cấp bằng chứng
    assert {c["repository_id"] for c in res["citations"]} == {"repo-scope"}
    assert all(c["commit_sha"] == "b" * 40 for c in res["citations"])
    # câu trả lời báo đã dùng nguồn fallback
    assert "Scope Repo" in res["answer"]
    # hai lượt thành công -> usage cộng dồn
    assert res["usage"] == {"input_tokens": 107, "output_tokens": 55}


# F05b: lượt LLM fallback lỗi -> 200 no_evidence, partial, giữ usage lượt 1
def test_v02_f05b_fallback_llm_error(tmp_path):
    def boom():
        raise LLMError("provider down")

    res, seen = run(tmp_path, Seq([G("NO_EVIDENCE", 100, 50), boom]))
    print("V02", res["answer_status"], res["execution_status"], res["usage"], res["focus"], outcomes(res))
    print("V02 answer:", res["answer"][:240])
    assert res["answer_status"] == "no_evidence" and res["execution_status"] == "partial"
    assert res["citations"] == []
    assert res["usage"] == {"input_tokens": 100, "output_tokens": 50}
    assert res["focus"]["fallback_triggered"] is True


def test_v03_f05b_fallback_llm_timeout(tmp_path):
    class M:
        calls = 0

        def generate_with_timeout(self, *, question, context, timeout_seconds):
            self.calls += 1
            if self.calls == 1:
                return G("[[NO_EVIDENCE]]", 100, 50)
            raise TimeoutError("provider read timeout")

    res, _ = run(tmp_path, M())
    print("V03", res["answer_status"], res["execution_status"], res["usage"], outcomes(res))
    assert res["answer_status"] == "no_evidence" and res["execution_status"] == "partial"
    assert res["usage"] == {"input_tokens": 100, "output_tokens": 50}


def test_v04_f05b_unexpected_exception(tmp_path):
    def boom():
        raise ValueError("bad payload")

    res, _ = run(tmp_path, Seq([G("NO_EVIDENCE"), boom]))
    print("V04", res["answer_status"], res["execution_status"])
    assert res["answer_status"] == "no_evidence" and res["execution_status"] == "partial"


def test_v05_short_budget_second_call(tmp_path):
    class M:
        calls = 0
        budgets = []

        def generate_with_timeout(self, *, question, context, timeout_seconds):
            self.calls += 1
            self.budgets.append(round(timeout_seconds, 2))
            if self.calls == 1:
                time.sleep(0.7)
                return G("[[NO_EVIDENCE]]")
            if timeout_seconds < 0.5:
                raise TimeoutError("provider read timeout")
            return G("Found [2].")

    m = M()
    res, _ = run(tmp_path, m, timeout=1.0)
    print("V05 budgets", m.budgets, res["answer_status"], res["execution_status"], outcomes(res))
    assert res["answer_status"] == "no_evidence" and res["execution_status"] == "partial"


# Focus trả lời được -> không fallback
def test_v06_focus_answered_no_fallback(tmp_path):
    m = Seq([G("Focus answer [1].")])
    res, seen = run(tmp_path, m)
    print("V06", seen, res["focus"], outcomes(res))
    assert m.calls == 1 and seen == ["idx_focus"]
    assert res["focus"]["fallback_triggered"] is False and res["focus"]["fallback_reason"] is None
    assert ("repo-scope", "not_searched", "focus_evidence_sufficient") in outcomes(res)


# Scope chỉ có đoạn dưới cổng -> không gọi LLM lần 2
def test_v07_fallback_scope_weak(tmp_path):
    m = Seq([G("NO_EVIDENCE")])
    res, seen = run(tmp_path, m, chunks={
        "idx_focus": [make_result(make_chunk("f", "focus"), score=0.9)],
        "idx_scope": [make_result(make_chunk("s", "weak"), score=0.1)],
    })
    print("V07", m.calls, res["focus"], res["answer_status"], res["execution_status"], outcomes(res))
    assert m.calls == 1 and res["answer_status"] == "no_evidence"


# Đường rerank: điểm relevance_score None -> Focus sai vẫn được coi là đủ (việc riêng của RAG, chỉ ghi nhận)
def test_v08_rerank_focus_wrong_answer_baseline(tmp_path):
    m = Seq([G("Wrong but cited [1].")])
    res, seen = run(tmp_path, m, chunks={
        "idx_focus": [RetrievedChunk(make_chunk("f", "unrelated"), score=0.05, rank=1, rerank_score=0.05)],
        "idx_scope": [RetrievedChunk(make_chunk("s", "right"), score=0.9, rank=1, rerank_score=0.9)],
    })
    print("V08 (baseline, chưa sửa)", res["focus"], res["answer_status"], outcomes(res))
    assert res["focus"]["fallback_triggered"] is False  # ghi nhận hành vi hiện tại


def test_v09_rerank_focus_noevidence_falls_back(tmp_path):
    m = Seq([G("[[NO_EVIDENCE]]"), G("Found [2].")])
    res, _ = run(tmp_path, m, chunks={
        "idx_focus": [RetrievedChunk(make_chunk("f", "unrelated"), score=0.05, rank=1, rerank_score=0.05)],
        "idx_scope": [RetrievedChunk(make_chunk("s", "right"), score=0.9, rank=1, rerank_score=0.9)],
    })
    assert res["focus"]["fallback_triggered"] and res["answer_status"] == "answered"


def test_v10_vietnamese_prompt_and_disclosure(tmp_path):
    m = Seq([G("[[NO_EVIDENCE]]"), G("Nằm ở đây [2].")])
    res, _ = run(tmp_path, m, question="Hành vi này được cài đặt ở đâu?")
    print("V10 Q2:", m.prompts[1][0][:300])
    print("V10 answer:", res["answer"][:240])
    assert "Repository được chọn làm Focus" in m.prompts[1][0]


# Một lượt có token None -> usage trả None cho trường đó
def test_v11_usage_partial_none(tmp_path):
    res, _ = run(tmp_path, Seq([G("NO_EVIDENCE", None, 50), G("Found [2].", 7, 5)]))
    print("V11 usage", res["usage"])
    assert res["usage"] == {"input_tokens": None, "output_tokens": 55}


# Không đổi field response ngoài contract
def test_v12_response_fields_match_contract(tmp_path):
    res, _ = run(tmp_path, Seq([G("NO_EVIDENCE"), G("Found [2].")]))
    spec, schema = schema_props("MultiQueryResponse")
    allowed = set(schema["properties"])
    print("V12 keys", sorted(res), "allowed", sorted(allowed))
    assert set(res) <= allowed
    focus_allowed = set(spec["components"]["schemas"]["MultiQueryFocus"]["properties"])
    assert set(res["focus"]) <= focus_allowed
    assert res["focus"]["fallback_reason"] in spec["components"]["schemas"]["MultiQueryFocus"]["properties"]["fallback_reason"]["enum"]
    assert spec["info"]["version"] == "0.5.0"
