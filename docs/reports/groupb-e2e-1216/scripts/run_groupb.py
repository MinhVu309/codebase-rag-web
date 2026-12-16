#!/usr/bin/env python3
"""E2E PR #32 (relevance gate Group B) qua Web, RAG thật ở 51c18b9 chạy bằng rag_probe_launcher.py (cổng 8001).

Dùng lại helper của run_contract_v05.py (base_v05.py). Chỉ thư viện chuẩn. index_id thật được che trong file lưu.
    python3 run_groupb.py matrix --label rerank_off --out samples     # E01–E08 + B01–B04, B08, B09
    python3 run_groupb.py sjs    --label rerank_off --out samples     # E10: 12 câu SJS vi/en, Scope chỉ có SJS
    python3 run_groupb.py fault  --label rerank_off_timeout --out samples   # E09, RAG chạy với FAIL_FALLBACK_GENERATION
"""
import argparse, json, pathlib, sys, time, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import base_v05 as b

DISCLOSURE = b.DISCLOSURE
SJS = [  # (id, vi, en, ranges); ranges rỗng = ngoài phạm vi, kỳ vọng no_evidence. Lấy nguyên từ run_e2e_d40.py + sjs_new_questions.py
    ("SJS-01", "Backend có những router nào và mỗi router phụ trách việc gì?", "Which routers does the backend have and what is each router responsible for?", [("backend/app/main.py", 33, 38), ("backend/app/routers/", 1, 9999)]),
    ("SJS-02", "Hàm create_access_token tạo token như thế nào?", "How does the create_access_token function create a token?", [("backend/app/services/auth_service.py", 21, 26)]),
    ("SJS-03", "Khi gọi POST /api/entries/{id}/analyze thì backend xử lý những bước nào?", "What steps does the backend take when POST /api/entries/{id}/analyze is called?", [("backend/app/routers/entries.py", 87, 96), ("backend/app/services/ai_service.py", 30, 114)]),
    ("SJS-04", "Khi nào một tình trạng sức khỏe tâm thần của người dùng được đánh dấu confirmed?", "When is a user's mental health condition marked as confirmed?", [("backend/app/services/condition_service.py", 54, 460)]),
    ("SJS-05", "Danh sách triggered_emotions được tính như thế nào và những nhãn cảm xúc nào bị loại?", "How is the triggered_emotions list computed and which emotion labels are excluded?", [("Module/api/services/module1.py", 21, 55)]),
    ("SJS-06", "Admin vô hiệu hóa một người dùng như thế nào, có chặn tự vô hiệu hóa chính mình không?", "How does an admin deactivate a user, and is self-deactivation prevented?", [("backend/app/services/admin_service.py", 93, 115), ("backend/app/routers/admin.py", 41, 47)]),
]


def load_new_sjs():
    q = json.load(open("/tmp/v32/sjs_questions.json"))
    rng = {"SJS-07": [("backend/app/routers/trends.py", 35, 92)],
           "SJS-08": [("backend/app/routers/auth.py", 22, 48), ("backend/app/services/auth_service.py", 29, 37)],
           "SJS-09": [("backend/app/config.py", 4, 13)],
           "SJS-10": [("backend/app/services/user_service.py", 37, 62), ("backend/app/config.py", 10, 11), ("backend/app/main.py", 29, 31)],
           "SJS-11": [("backend/app/services/trends_service.py", 49, 104)],
           "SJS-12": []}
    return [(x["id"], x["vi"], x["en"], rng[x["id"]]) for x in q if x["id"] in rng]


def seg(off):
    recs, _ = b.retrieval_lines_from(off)
    return recs


def gate_view(st, recs):
    """Ghép log truy xuất với log cổng: mỗi chunk có repo, chunk_id, score, kept."""
    kept = {}
    for r in recs:
        if r.get("event") == "gate":
            for c in r["chunks"]:
                kept[c["chunk_id"]] = c["kept"]
    out = []
    for r in recs:
        if "event" in r:
            continue
        out.append({"repo": b.label_of(st, r["index_id"]), "rerank": r["rerank"], "ms": r["ms"], "error": r["error"],
                    "chunks": [{"chunk_id": c.get("chunk_id"), "path": c["path"], "lines": f"{c['start']}-{c['end']}",
                                "relevance": c["relevance"], "rerank": c["rerank"], "hybrid": c.get("hybrid"),
                                "provider": c.get("provider"), "kept": kept.get(c.get("chunk_id"))} for c in r["chunks"]]})
    return out


def ask(st, conv, cfg, cid, lang, question, focus, check):
    body = {"question": question}
    if focus is not None:
        body["focusRepositoryIds"] = [st["repos"][x] for x in focus]
    off = b.log_offset()
    s, js, ms = b.web("POST", f"/api/conversations/{conv}/messages", body)
    time.sleep(0.4)
    recs = seg(off)
    d = b.digest(js)
    retrieval = gate_view(st, recs)
    gens = [{k: r.get(k) for k in ("fallback_prompt", "error", "ms", "input_tokens", "output_tokens")} for r in recs if r.get("event") == "generation"]
    viewer = b.open_citations(d) if s in (200, 201) else []
    verdict, note = check(s, d, retrieval)
    row = {"config": cfg, "case": cid, "lang": lang, "question": question, "focus": focus, "http": s, "elapsedMs": ms,
           "verdict": verdict, "note": note, "disclosure": any(x in d["answer"] for x in DISCLOSURE),
           "searched": sorted({r["repo"] for r in retrieval}),
           **{k: d[k] for k in ("executionStatus", "answerStatus", "fallbackTriggered", "fallbackReason", "latencyMs", "errorCode")},
           "sources": d["sources"], "citations": [f"{c['repo']}:{c['file']}:{c['start']}-{c['end']}" for c in d["citations"]],
           "viewer_ok": all(v["ok"] for v in viewer) if viewer else None, "retrieval": retrieval, "generations": gens,
           "answer": d["answer"]}
    b.save(f"{cfg}/{cid}_{lang}.json", {"request": {**body, "focusRepositoryIds": [f"<{x}>" for x in focus] if focus else None},
                                         **row, "code_viewer": viewer})
    gate = "; ".join(f"{r['repo']}[" + ",".join(f"{c['lines']}:{(c['relevance'] if c['relevance'] is not None else c['rerank']) or 0:.2f}{'+' if c['kept'] else '-'}" for c in r["chunks"]) + "]" for r in retrieval)
    print(f"[{verdict:4}] {cfg} {cid}/{lang} http={s} fb={d['fallbackTriggered']}/{d['fallbackReason']} ans={d['answerStatus']} "
          f"exec={d['executionStatus']} cited={row['citations']} gate={gate}", flush=True)
    return row


def srcs(d, repo):
    return d["sources"].get(b.short({"A": b.A_NAME, "B": b.B_NAME}[repo]), {})


def cited(d):
    return {"A" if c["repo"] == b.short(b.A_NAME) else "B" if c["repo"] == b.short(b.B_NAME) else c["repo"] for c in d["citations"]}


def checks():
    ok = lambda s: s in (200, 201)
    def fallback(s, d, r):
        good = (ok(s) and d["fallbackTriggered"] is True and d["answerStatus"] == "answered" and cited(d) == {"B"}
                and srcs(d, "B").get("fallback") is True and any(x in d["answer"] for x in DISCLOSURE))
        return ("PASS" if good else "FAIL"), "Focus A -> fallback Scope B, trả lời và chỉ cite B, có câu báo fallback"
    def focus_ok(s, d, r):
        good = (ok(s) and d["fallbackTriggered"] is False and d["answerStatus"] == "answered" and cited(d) == {"A"}
                and srcs(d, "B").get("outcome") == "not_searched" and "B" not in {x["repo"] for x in r})
        return ("PASS" if good else "FAIL"), "Focus A đủ bằng chứng: không fallback, B không bị search, chỉ cite A"
    def none_focus(s, d, r):
        good = ok(s) and d["answerStatus"] == "no_evidence" and not d["citations"] and d["fallbackTriggered"] is True \
            and srcs(d, "A").get("outcome") == "searched_no_evidence" and srcs(d, "B").get("outcome") == "searched_no_evidence"
        return ("PASS" if good else "FAIL"), "Focus A, câu ngoài phạm vi: fallback sang B, cả hai searched_no_evidence, no_evidence, không citation"
    def r03(s, d, r):
        good = ok(s) and d["answerStatus"] == "answered" and cited(d) == {"A"} and srcs(d, "B").get("outcome") == "searched_no_evidence"
        return ("PASS" if good else "FAIL"), "không Focus, câu chỉ của A: A có evidence, B searched_no_evidence, chỉ cite A"
    def vat(s, d, r):
        good = ok(s) and d["answerStatus"] == "no_evidence" and not d["citations"] \
            and srcs(d, "A").get("outcome") == "searched_no_evidence" and srcs(d, "B").get("outcome") == "searched_no_evidence"
        return ("PASS" if good else "FAIL"), "ngoài phạm vi: cả A và B searched_no_evidence (không chunk nào thành evidence), no_evidence, không citation"
    def both(s, d, r):
        good = ok(s) and d["answerStatus"] == "answered" and {"A", "B"} <= cited(d)
        return ("PASS" if good else "FAIL"), "cần cả hai repo: answered, citation có A và B"
    return fallback, focus_ok, none_focus, r03, vat, both


Q = dict(b.Q)


def cmd_matrix(label):
    st = b.load_state(); b.login(st)
    fallback, focus_ok, none_focus, r03, vat, both = checks()
    conv, res = st["conv"], []
    for i, lang in enumerate(("vi", "en")):
        res.append(ask(st, conv, label, "F05", lang, Q["F05"][i], ["A"], fallback))
        res.append(ask(st, conv, label, "F05b", lang, Q["F05b"][i], ["A"], fallback))
        res.append(ask(st, conv, label, "FOCUS_OK", lang, Q["A_ONLY"][i], ["A"], focus_ok))
        res.append(ask(st, conv, label, "VAT_FOCUS", lang, Q["VAT"][i], ["A"], none_focus))
        res.append(ask(st, conv, label, "R03", lang, Q["A_ONLY"][i], None, r03))
        res.append(ask(st, conv, label, "VAT", lang, Q["VAT"][i], None, vat))
        res.append(ask(st, conv, label, "BOTH", lang, Q["BOTH"][i], None, both))
    sjs_idx = st["index"][st["repos"]["SJS"]]
    text = b.RETRIEVAL_LOG.read_text() if b.RETRIEVAL_LOG.exists() else ""
    hits = text.count(sjs_idx)
    bad = [r["case"] + "/" + r["lang"] for r in res if any(c.startswith(b.short(b.SJS_NAME)) for c in r["citations"]) or b.short(b.SJS_NAME) in r["sources"]]
    res.append({"config": label, "case": "SCOPE_BOUNDARY", "lang": "-", "verdict": "PASS" if not hits and not bad else "FAIL",
                "note": f"SJS cùng project, ngoài Scope: {hits} lần xuất hiện trong log truy xuất, {len(bad)} lượt có SJS trong sources/citation"})
    print(res[-1])
    b.save(f"{label}/results.json", res)


def overlaps(c, rngs):
    for p, s0, e0 in rngs:
        same = c["file"].startswith(p) if p.endswith("/") else c["file"] == p
        if same and c["start"] <= e0 and c["end"] >= s0:
            return True
    return False


def cmd_sjs(label):
    st = b.load_state(); b.login(st)
    if "conv_sjs" not in st:
        _, c, _ = b.web("POST", f"/api/projects/{st['project']}/conversations", {"initialRepositoryId": st["repos"]["SJS"]})
        st["conv_sjs"] = c["id"]
        b.state_path().write_text(json.dumps(st, indent=2))
    res = []
    for cid, vi, en, rngs in SJS + load_new_sjs():
        for lang, q in (("vi", vi), ("en", en)):
            def chk(s, d, r, rngs=rngs):
                if not rngs:
                    good = s in (200, 201) and d["answerStatus"] == "no_evidence" and not d["citations"]
                    return ("PASS" if good else "FAIL"), "ngoài phạm vi: no_evidence, không citation"
                good = s in (200, 201) and d["answerStatus"] == "answered" and any(overlaps(c, rngs) for c in d["citations"])
                return ("PASS" if good else "FAIL"), "answered + ít nhất một citation trùng khoảng đáp án ghi trước"
            res.append(ask(st, st["conv_sjs"], label, cid, lang, q, None, chk))
    b.save(f"{label}/results.json", res)


def cmd_fault(label, tries):
    st = b.load_state(); b.login(st)
    res = []
    def chk(s, d, r):
        if d["fallbackReason"] != "focused_generation_no_evidence":
            return "N/A", "lượt 1 LLM không trả NO_EVIDENCE nên không vào nhánh sinh lại sau fallback"
        good = s in (200, 201) and d["executionStatus"] == "partial" and d["answerStatus"] == "no_evidence" and not d["citations"]
        return ("PASS" if good else "FAIL"), "lượt sinh fallback lỗi/timeout: HTTP 201 (Web, RAG 200), partial + no_evidence, không citation"
    for i, lang in enumerate(("vi", "en")):
        for t in range(tries):
            row = ask(st, st["conv"], label, f"E09_try{t}", lang, Q["F05"][i], ["A"], chk)
            res.append(row)
            if row["verdict"] != "N/A":
                break
    b.save(f"{label}/results.json", res)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["matrix", "sjs", "fault"])
    ap.add_argument("--label", required=True)
    ap.add_argument("--out", default="/tmp/v32/samples")
    ap.add_argument("--state", default="/tmp/v05/samples/state.local.json")
    ap.add_argument("--tries", type=int, default=3)
    a = ap.parse_args()
    b.OUT = pathlib.Path(a.out)
    import shutil
    sp = b.OUT / "state.local.json"
    if not sp.exists():
        sp.parent.mkdir(parents=True, exist_ok=True); shutil.copy(a.state, sp)
    {"matrix": lambda: cmd_matrix(a.label), "sjs": lambda: cmd_sjs(a.label), "fault": lambda: cmd_fault(a.label, a.tries)}[a.cmd]()
