#!/usr/bin/env python3
"""E2E kiểm thử contract 0.5.0 (Focus -> Scope fallback) qua Web, RAG thật ở commit 14d43d3.

Chỉ dùng thư viện chuẩn. Không ghi khoá, mật khẩu, cookie; index_id thật được che trong mọi file đã lưu.

Điều kiện (xem báo cáo, mục "Cách chạy"):
- RAG chạy bằng rag_probe_launcher.py ở RAG_URL (mặc định 127.0.0.1:8001), ghi log truy xuất JSONL ở RETRIEVAL_LOG.
- Web chạy docker compose ở WEB_URL (mặc định localhost:8080) với RAG_QUERY_API=multi, CONVERSATION_SCOPE_MAX=2.

Dùng:
    python3 run_contract_v05.py setup --out samples          # tạo user/project/import, lưu state.json
    python3 run_contract_v05.py run --label rerank_off --out samples
    python3 run_contract_v05.py run --label rerank_on --out samples   # sau khi khởi động lại Web với RAG_QUERY_RERANK=true
    python3 run_contract_v05.py errors --out samples          # FOCUS_NOT_IN_SCOPE, SCOPE_LIMIT_REACHED, 503
"""
import argparse
import http.cookiejar
import json
import os
import pathlib
import re
import secrets
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

WEB = os.environ.get("WEB_URL", "http://localhost:8080")
RAG = os.environ.get("RAG_URL", "http://127.0.0.1:8001")
WEB_ROOT = pathlib.Path(os.environ.get("WEB_ROOT", pathlib.Path.cwd()))
RETRIEVAL_LOG = pathlib.Path(os.environ.get("RETRIEVAL_LOG", "/tmp/rag_retrieval.jsonl"))
RAG_STORAGE = pathlib.Path(os.environ.get("RAG_STORAGE", ""))

FIXTURE_API = "https://github.com/MinhVu309/d40-orders-api"
FIXTURE_CLIENT = "https://github.com/MinhVu309/d40-orders-client"
SJS_URL = "https://github.com/MinhVu309/Smart-Journaling-System"
A_NAME, B_NAME, SJS_NAME = "MinhVu309/d40-orders-api", "MinhVu309/d40-orders-client", "MinhVu309/Smart-Journaling-System"

Q = {
    "F05": ("Client Python lấy total_after_discount từ API như thế nào?",
            "How does the Python client get total_after_discount from the API?"),
    "F05b": ("Client Python dùng thư viện HTTP nào và xử lý lỗi HTTP ra sao?",
             "Which HTTP library does the Python client use and how does it handle HTTP errors?"),
    "A_ONLY": ("Model OrderResponse trong API định nghĩa những field nào và hàm load_order làm gì?",
               "Which fields does the OrderResponse model in the API define and what does load_order do?"),
    "VAT": ("Hàm tính thuế VAT nằm ở đâu?", "Where is the VAT calculation function?"),
    "BOTH": ("Trường total_after_discount đi từ API tới client như thế nào? Hàm get_order ở mỗi repo làm gì?",
             "How does total_after_discount travel from the API to the client? What does get_order do in each repo?"),
}
DISCLOSURE = ("câu trả lời này có sử dụng thêm nguồn trong Scope", "this answer also uses in-Scope fallback source")

OUT = pathlib.Path("samples")
jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
IDX_RE = re.compile(r"idx_[0-9a-f]{6,}")


def mask(obj):
    return json.loads(IDX_RE.sub("idx_<masked>", json.dumps(obj, ensure_ascii=False)))


def save(rel, payload):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(mask(payload), ensure_ascii=False, indent=2) + "\n")


def env_get(key):
    for line in (WEB_ROOT / ".env").read_text().splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1]
    return None


def psql(sql):
    user = env_get("POSTGRES_USER") or "app"
    db = env_get("POSTGRES_DB") or "codebase_rag"
    r = subprocess.run(["docker", "compose", "exec", "-T", "postgres", "psql", "-U", user, "-d", db, "-Atc", sql],
                       capture_output=True, text=True, cwd=WEB_ROOT)
    return [row.split("|") for row in r.stdout.strip().splitlines() if row]


def http_call(base, method, path, body=None, headers=None, use_jar=True, timeout=150):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method,
                                 headers={"Content-Type": "application/json", **(headers or {})})
    t0 = time.time()
    try:
        with (opener.open(req, timeout=timeout) if use_jar else urllib.request.urlopen(req, timeout=timeout)) as r:
            status, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        status, raw = e.code, e.read()
    except Exception as e:  # noqa: BLE001
        status, raw = 0, str(e).encode()
    ms = int((time.time() - t0) * 1000)
    try:
        js = json.loads(raw) if raw else None
    except ValueError:
        js = {"raw": raw.decode(errors="replace")[:500]}
    return status, js, ms


def web(method, path, body=None):
    return http_call(WEB, method, path, body)


def rag(method, path, body=None):
    key = os.environ.get("RAG_API_KEY") or env_get("RAG_API_KEY")
    return http_call(RAG, method, path, body, headers={"X-API-Key": key}, use_jar=False)


def state_path():
    return OUT / "state.local.json"   # chứa id thật: KHÔNG commit (đã có trong .gitignore của thư mục mẫu)


def load_state():
    return json.loads(state_path().read_text())


def login(st):
    s, _, _ = web("POST", "/api/auth/login", {"email": st["email"], "password": st["password"]})
    assert s in (200, 201), f"login {s}"


def wait_ready(repo_id, timeout=900):
    t0 = time.time()
    while time.time() - t0 < timeout:
        s, js, _ = web("GET", f"/api/repositories/{repo_id}")
        if (js or {}).get("status") in ("ready", "failed"):
            return js, int(time.time() - t0)
        time.sleep(3)
    return None, int(time.time() - t0)


def cmd_setup():
    email = f"e2e-v05-{secrets.token_hex(4)}@example.test"
    pw = secrets.token_urlsafe(16)
    s, _, _ = web("POST", "/api/auth/register", {"email": email, "password": pw})
    assert s in (200, 201), f"register {s}"
    login({"email": email, "password": pw})
    _, p, _ = web("POST", "/api/projects", {"name": "e2e-contract-v05"})
    st = {"email": email, "password": pw, "project": p["id"], "repos": {}}
    for label, url in (("A", FIXTURE_API), ("B", FIXTURE_CLIENT), ("SJS", SJS_URL)):
        s, js, _ = web("POST", f"/api/projects/{p['id']}/repositories", {"repoUrl": url})
        assert s == 202, f"import {label}: {s} {js}"
        final, secs = wait_ready(js["id"])
        st["repos"][label] = js["id"]
        save(f"setup/import_{label}.json", {"repoUrl": url, "seconds": secs, "repository": final})
        print(label, (final or {}).get("status"), (final or {}).get("commitSha"), secs, "s")
    rows = psql("select id, index_id from repositories where id in ('%s')" % "','".join(st["repos"].values()))
    st["index"] = {r[0]: r[1] for r in rows}
    _, c, _ = web("POST", f"/api/projects/{p['id']}/conversations", {"initialRepositoryId": st["repos"]["A"]})
    st["conv"] = c["id"]
    s, js, _ = web("POST", f"/api/conversations/{c['id']}/repositories", {"repositoryId": st["repos"]["B"]})
    assert s in (200, 201), f"add B {s} {js}"
    state_path().parent.mkdir(parents=True, exist_ok=True)
    state_path().write_text(json.dumps(st, indent=2))
    _, scope, _ = web("GET", f"/api/conversations/{c['id']}/repositories")
    save("setup/scope.json", scope)


def retrieval_lines_from(offset):
    if not RETRIEVAL_LOG.exists():
        return [], 0
    data = RETRIEVAL_LOG.read_bytes()
    return [json.loads(x) for x in data[offset:].decode().splitlines() if x.strip()], len(data)


def log_offset():
    return RETRIEVAL_LOG.stat().st_size if RETRIEVAL_LOG.exists() else 0


def label_of(st, index_id):
    for label, rid in st["repos"].items():
        if st["index"].get(rid) == index_id:
            return label
    return "OTHER"


def short(name):
    return (name or "").split("/")[-1]


def digest(res):
    a = (res or {}).get("assistantMessage") or {}
    return {
        "executionStatus": a.get("executionStatus"), "answerStatus": a.get("answerStatus"),
        "fallbackTriggered": a.get("fallbackTriggered"), "fallbackReason": a.get("fallbackReason"),
        "latencyMs": a.get("latencyMs"), "errorCode": a.get("errorCode"),
        "sources": {short(s.get("displayName")): {"focused": s.get("focused"), "fallback": s.get("usedAsFallback"),
                    "outcome": s.get("outcome"), "reason": s.get("reason"), "evidence": s.get("evidenceCount"),
                    "ms": s.get("latencyMs")} for s in a.get("sources") or []},
        "citations": [{"repo": short(c.get("displayName")), "repositoryId": c.get("repositoryId"), "file": c.get("filePath"),
                       "start": c.get("startLine"), "end": c.get("endLine"), "score": c.get("score")}
                      for c in a.get("citations") or []],
        "answer": a.get("content") or "",
    }


def open_citations(d):
    """Mở mọi citation qua Code Viewer API của Web; so số dòng trả về với khoảng citation."""
    out = []
    for c in d["citations"]:
        s, js, _ = web("GET", f"/api/repositories/{c['repositoryId']}/files?path={urllib.request.quote(c['file'])}"
                               f"&start={c['start']}&end={c['end']}")
        lines = (js or {}).get("lines") or (js or {}).get("content")
        n = len(lines) if isinstance(lines, list) else (len(lines.splitlines()) if isinstance(lines, str) else None)
        out.append({"repo": c["repo"], "file": c["file"], "range": f"{c['start']}-{c['end']}", "http": s,
                    "lines": n, "ok": s == 200 and n == c["end"] - c["start"] + 1})
    return out


def run_case(st, cfg, cid, lang, question, focus_labels, check, results, direct=False, top_k=None):
    body = {"question": question}
    if focus_labels is not None:
        body["focusRepositoryIds"] = [st["repos"][x] for x in focus_labels]
    if top_k:
        body["topK"] = top_k
    off = log_offset()
    s, js, ms = web("POST", f"/api/conversations/{st['conv']}/messages", body)
    time.sleep(0.3)
    allrec, _ = retrieval_lines_from(off)
    retr = [r for r in allrec if "event" not in r]
    gens = [{k: r[k] for k in ("fallback_prompt", "error", "ms", "input_tokens", "output_tokens")} for r in allrec if r.get("event") == "generation"]
    d = digest(js)
    retrieval = [{"repo": label_of(st, r["index_id"]), "rerank": r["rerank"], "ms": r["ms"], "error": r["error"],
                  "chunks": [{k: c[k] for k in ("path", "start", "end", "score", "relevance", "rerank")} for c in r["chunks"]]}
                 for r in retr]
    viewer = open_citations(d) if s in (200, 201) else []
    verdict, note = check(s, d, retrieval)
    disclosed = any(x in d["answer"] for x in DISCLOSURE)
    row = {"config": cfg, "case": cid, "lang": lang, "http": s, "elapsedMs": ms, "verdict": verdict, "note": note,
           "disclosure": disclosed, "searched": sorted({r["repo"] for r in retrieval}),
           **{k: d[k] for k in ("executionStatus", "answerStatus", "fallbackTriggered", "fallbackReason", "latencyMs", "errorCode")},
           "sources": d["sources"], "citations": [f"{c['repo']}:{c['file']}:{c['start']}-{c['end']}" for c in d["citations"]],
           "viewer_ok": all(v["ok"] for v in viewer) if viewer else None, "generations": gens}
    results.append(row)
    req = {**body, "focusRepositoryIds": [f"<{x}>" for x in (focus_labels or [])] if focus_labels is not None else None}
    save(f"{cfg}/{cid}_{lang}.json", {"request": {"method": "POST", "path": "/api/conversations/<conv>/messages", "body": req},
                                       "status": s, "elapsedMs": ms, "digest": d, "retrieval_log": retrieval,
                                       "generations": gens, "code_viewer": viewer, "verdict": verdict, "note": note})
    print(f"[{verdict:4}] {cfg} {cid}/{lang} http={s} fb={d['fallbackTriggered']}/{d['fallbackReason']} "
          f"ans={d['answerStatus']} exec={d['executionStatus']} searched={row['searched']} cited={row['citations']}")
    if direct:
        scope = [{"repository_id": st["repos"][x], "index_id": st["index"][st["repos"][x]], "display_name": n}
                 for x, n in (("A", A_NAME), ("B", B_NAME))]
        rbody = {"question": question, "scope": scope, "top_k": top_k or 8,
                 "focus_repository_ids": [st["repos"][x] for x in (focus_labels or [])],
                 "options": {"mode": "hybrid", "rerank": cfg == "rerank_on"}, "debug": True}
        off2 = log_offset()
        rs, rjs, rms = rag("POST", "/v1/query/multi", rbody)
        time.sleep(0.3)
        dgens = [{k: r[k] for k in ("fallback_prompt", "error", "input_tokens", "output_tokens")}
                 for r in retrieval_lines_from(off2)[0] if r.get("event") == "generation"]
        save(f"{cfg}/rag_direct_{cid}_{lang}.json", {"request": {"method": "POST", "path": "/v1/query/multi", "body": rbody},
                                                      "status": rs, "elapsedMs": rms, "response": rjs})
        rjs = rjs or {}
        row["direct"] = {"http": rs, "usage": rjs.get("usage"), "fallback_reason": (rjs.get("focus") or {}).get("fallback_reason"),
                         "answer_status": rjs.get("answer_status"), "execution_status": rjs.get("execution_status"),
                         "generations": dgens}
        print("        direct:", row["direct"])
    return row


def checks():
    def fallback(s, d, r):
        src, cited = d["sources"], {c["repo"] for c in d["citations"]}
        ok = (s in (200, 201) and d["fallbackTriggered"] is True
              and d["fallbackReason"] in ("focused_generation_no_evidence", "focused_evidence_insufficient")
              and short(B_NAME) in cited and src.get(short(B_NAME), {}).get("fallback") is True
              and any(x in d["answer"] for x in DISCLOSURE))
        return ("PASS" if ok else "FAIL"), "fallback 1 lần, lý do v0.4/v0.5, citation B, câu báo fallback"

    def focus_ok(s, d, r):
        src = d["sources"]
        ok = (s in (200, 201) and d["fallbackTriggered"] is False and d["answerStatus"] == "answered"
              and src.get(short(B_NAME), {}).get("outcome") == "not_searched"
              and {c["repo"] for c in d["citations"]} == {short(A_NAME)} and "B" not in {x["repo"] for x in r})
        return ("PASS" if ok else "FAIL"), "Focus=A trả lời được: không fallback, B not_searched, B không bị search"

    def r03(s, d, r):
        src = d["sources"]
        ok = s in (200, 201) and src.get(short(B_NAME), {}).get("outcome") == "searched_no_evidence" \
            and short(B_NAME) not in {c["repo"] for c in d["citations"]}
        return ("PASS" if ok else "FAIL"), "không Focus, câu chỉ của A: B searched_no_evidence, không cite B"

    def vat(s, d, r):
        ok = s in (200, 201) and d["answerStatus"] == "no_evidence" and not d["citations"]
        return ("PASS" if ok else "FAIL"), "ngoài phạm vi: no_evidence, không citation"

    def both(s, d, r):
        ok = s in (200, 201) and {short(A_NAME), short(B_NAME)} <= {c["repo"] for c in d["citations"]}
        return ("PASS" if ok else "FAIL"), "citation có cả A và B"

    return fallback, focus_ok, r03, vat, both


def cmd_run(label):
    st = load_state()
    login(st)
    fallback, focus_ok, r03, vat, both = checks()
    results = []
    for lang_i, lang in enumerate(("vi", "en")):
        run_case(st, label, "F05", lang, Q["F05"][lang_i], ["A"], fallback, results, direct=True)
        run_case(st, label, "F05b", lang, Q["F05b"][lang_i], ["A"], fallback, results, direct=True)
        run_case(st, label, "FOCUS_OK", lang, Q["A_ONLY"][lang_i], ["A"], focus_ok, results)
        run_case(st, label, "R03", lang, Q["A_ONLY"][lang_i], None, r03, results)
        run_case(st, label, "VAT", lang, Q["VAT"][lang_i], None, vat, results)
        run_case(st, label, "BOTH", lang, Q["BOTH"][lang_i], None, both, results)
    # Ranh giới Scope: index của SJS không bao giờ xuất hiện trong log truy xuất của lượt này.
    sjs_idx = st["index"][st["repos"]["SJS"]]
    hits = [x for x in RETRIEVAL_LOG.read_text().splitlines() if sjs_idx in x] if RETRIEVAL_LOG.exists() else []
    cited_sjs = [r for r in results if any(c.startswith(short(SJS_NAME)) for c in r["citations"]) or short(SJS_NAME) in r["sources"]]
    results.append({"config": label, "case": "SCOPE_BOUNDARY", "lang": "-", "verdict": "PASS" if not hits and not cited_sjs else "FAIL",
                    "note": f"SJS cùng project, ngoài Scope: {len(hits)} dòng log truy xuất, {len(cited_sjs)} lượt có SJS trong sources/citation"})
    print(results[-1])
    save(f"{label}/results.json", results)


def cmd_fault(label, tries):
    """F05b: lượt sinh fallback lỗi (tiêm lỗi ở launcher). Lặp tối đa `tries` lần mỗi ngôn ngữ tới khi fallback do generation xảy ra."""
    st = load_state()
    login(st)
    results = []

    def chk(s, d, r):
        if d["fallbackReason"] != "focused_generation_no_evidence":
            return "N/A", "lượt này LLM không trả NO_EVIDENCE ở lượt 1 nên không vào nhánh fallback do generation"
        ok = s in (200, 201) and d["executionStatus"] == "partial" and d["answerStatus"] == "no_evidence" and not d["citations"]
        return ("PASS" if ok else "FAIL"), "HTTP 201 (Web) / 200 (RAG), partial + no_evidence, không citation"
    for lang_i, lang in enumerate(("vi", "en")):
        for i in range(tries):
            row = run_case(st, label, f"F05b_fault_{i}", lang, Q["F05"][lang_i], ["A"], chk, results, direct=True)
            if row["verdict"] != "N/A":
                break
    save(f"{label}/results.json", results)


def cmd_errors():
    st = load_state()
    login(st)
    out = []
    conv, sjs = st["conv"], st["repos"]["SJS"]
    s, js, _ = web("POST", f"/api/conversations/{conv}/messages", {"question": "Hàm get_order làm gì?", "focusRepositoryIds": [sjs]})
    out.append({"case": "FOCUS_NOT_IN_SCOPE", "http": s, "code": (js or {}).get("code"),
                "verdict": "PASS" if s == 400 and (js or {}).get("code") == "FOCUS_NOT_IN_SCOPE" else "FAIL"})
    save("errors/focus_not_in_scope.json", {"request": {"focusRepositoryIds": ["<SJS>"]}, "status": s, "response": js})
    s, js, _ = web("POST", f"/api/conversations/{conv}/repositories", {"repositoryId": sjs})
    out.append({"case": "SCOPE_LIMIT_REACHED", "http": s, "code": (js or {}).get("code"),
                "verdict": "PASS" if s == 409 and (js or {}).get("code") == "SCOPE_LIMIT_REACHED" else "FAIL"})
    save("errors/scope_limit_reached.json", {"request": {"repositoryId": "<SJS>"}, "status": s, "response": js})
    # 503: hội thoại chỉ có SJS, tạm đổi tên thư mục index của SJS trong bản sao storage của RAG rồi trả lại ngay.
    if RAG_STORAGE and (RAG_STORAGE / st["index"][sjs]).is_dir():
        _, c2, _ = web("POST", f"/api/projects/{st['project']}/conversations", {"initialRepositoryId": sjs})
        src = RAG_STORAGE / st["index"][sjs]
        tmp = src.with_name(src.name + ".hidden")
        src.rename(tmp)
        try:
            s, js, _ = web("POST", f"/api/conversations/{c2['id']}/messages", {"question": "Backend có những router nào?"})
        finally:
            tmp.rename(src)
        out.append({"case": "ALL_SOURCES_UNAVAILABLE", "http": s, "code": (js or {}).get("code"),
                    "verdict": "PASS" if s == 503 and (js or {}).get("code") == "ALL_SOURCES_UNAVAILABLE" else "FAIL",
                    "index_id_leak": bool(IDX_RE.search(json.dumps(js or {})))})
        save("errors/all_sources_unavailable.json", {"status": s, "response": js})
    for o in out:
        print(o)
    save("errors/results.json", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["setup", "run", "errors", "fault"])
    ap.add_argument("--tries", type=int, default=3)
    ap.add_argument("--label", default="rerank_off")
    ap.add_argument("--out", default="samples")
    a = ap.parse_args()
    OUT = pathlib.Path(a.out)
    {"setup": cmd_setup, "run": lambda: cmd_run(a.label), "errors": cmd_errors, "fault": lambda: cmd_fault(a.label, a.tries)}[a.cmd]()
