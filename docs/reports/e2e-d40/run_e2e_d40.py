#!/usr/bin/env python3
"""E2E D40 giữa Web (RAG_QUERY_API=multi) và RAG thật. Chỉ dùng thư viện chuẩn của Python 3.

Chạy lại:
    RAG_DIR=/duong/dan/codebase-rag-service RAG_LOG=/tmp/uvicorn.log python3 run_e2e_d40.py --out samples

Điều kiện: RAG đang chạy ở 127.0.0.1:8000 (một tiến trình uvicorn), Web chạy bằng docker compose ở localhost:8080 với
RAG_MODE=http, RAG_QUERY_API=multi, CONVERSATION_SCOPE_MAX=5 (docker-compose.yml chưa chuyển hai biến này vào container,
cần docker-compose.override.yml cục bộ). Hai repo fixture là công khai trên GitHub (xem FIXTURE_API, FIXTURE_CLIENT).

Script tự dừng/bật RAG (pkill + khởi động lại), đổi RAG_QUERY_TIMEOUT_SECONDS / RAG_QUERY_API trong .env của Web rồi
`docker compose up -d api`, và cuối cùng trả .env về giá trị ban đầu. Khoá RAG đọc từ biến môi trường RAG_API_KEY hoặc .env
của Web. Mật khẩu là chuỗi ngẫu nhiên mỗi lần chạy. Khoá, mật khẩu, cookie, body của register/login không bao giờ được ghi
ra file. Mỗi bước Web ghi một file JSON trong <out>/web/, request/response trực tiếp tới RAG trong <out>/rag_direct/.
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
import urllib.parse
import urllib.request

from sjs_new_questions import SJS_NEW_QUESTIONS

WEB = os.environ.get("WEB_URL", "http://localhost:8080")
RAG = os.environ.get("RAG_URL", "http://127.0.0.1:8000")
RAG_PORT = str(urllib.parse.urlsplit(RAG).port or 8000)
WEB_ROOT = pathlib.Path(__file__).resolve().parents[3]
RAG_DIR = pathlib.Path(os.environ.get("RAG_DIR", WEB_ROOT.parent / "codebase-rag-service"))
RAG_LOG = os.environ.get("RAG_LOG", "/tmp/e2e-d40-uvicorn.log")
FIXTURE_API = "https://github.com/MinhVu309/d40-orders-api"
FIXTURE_CLIENT = "https://github.com/MinhVu309/d40-orders-client"
SJS_URL = "https://github.com/MinhVu309/Smart-Journaling-System"
SJS_NAME = "MinhVu309/Smart-Journaling-System"
API_NAME, CLIENT_NAME = "MinhVu309/d40-orders-api", "MinhVu309/d40-orders-client"
FILE_REPO = {"api/main.py": API_NAME, "client/orders.py": CLIENT_NAME}

Q_NO_FOCUS = "Endpoint /api/orders/{order_id} trả về những trường nào?"
Q_ONLY_B = "Client Python lấy total_after_discount từ API như thế nào?"
Q_BOTH = "Trường total_after_discount đi từ API tới client như thế nào? Hàm get_order ở mỗi repo làm gì?"
Q_ONLY_A = "Model OrderResponse trong API định nghĩa những field nào và hàm load_order làm gì?"
Q_NONE = "Hàm tính thuế VAT nằm ở đâu?"

OUT = pathlib.Path("samples")
results = []
seq = 0
jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
state = {}


def env_file():
    return WEB_ROOT / ".env"


def env_get(key):
    for line in env_file().read_text().splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1]
    return None


def env_set(key, value):
    lines = env_file().read_text().splitlines()
    hit = False
    for i, line in enumerate(lines):
        if line.startswith(key + "="):
            lines[i] = f"{key}={value}"
            hit = True
    if not hit:
        lines.append(f"{key}={value}")
    env_file().write_text("\n".join(lines) + "\n")


def sh(cmd, **kw):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=kw.pop("cwd", WEB_ROOT), **kw)


def web_restart():
    sh("docker compose up -d api")
    for _ in range(60):
        try:
            with urllib.request.urlopen(WEB + "/health", timeout=3):
                return
        except Exception:
            time.sleep(2)
    raise RuntimeError("Web không lên lại sau khi restart")


def psql(sql):
    user = env_get("POSTGRES_USER") or "app"
    db = env_get("POSTGRES_DB") or "codebase_rag"
    r = sh(f'docker compose exec -T postgres psql -U {user} -d {db} -Atc "{sql}"')
    return [row.split("|") for row in r.stdout.strip().splitlines() if row]


def rag_key():
    return os.environ.get("RAG_API_KEY") or env_get("RAG_API_KEY")


def rag_up():
    try:
        with urllib.request.urlopen(RAG + "/v1/health", timeout=3):
            return True
    except Exception:
        return False


def rag_stop():
    sh(f"lsof -ti tcp:{RAG_PORT} -sTCP:LISTEN | xargs kill")
    for _ in range(20):
        if not rag_up():
            return
        time.sleep(1)


def rag_start():
    py = RAG_DIR / ".venv" / "bin" / "python"
    launcher = os.environ.get("RAG_LAUNCHER")  # ví dụ run_rag_with_stub_llm.py khi OpenRouter hết hạn mức ngày
    cmd = [str(py), launcher] if launcher else [str(py), "-m", "uvicorn", "api.main:app", "--host", "127.0.0.1", "--port", RAG_PORT]
    subprocess.Popen(cmd, cwd=RAG_DIR, env=dict(os.environ, RAG_DIR=str(RAG_DIR), RAG_PORT=RAG_PORT), stdout=open(RAG_LOG, "a"), stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(60):
        if rag_up():
            return
        time.sleep(1)
    raise RuntimeError("RAG không lên lại")


def rag_post_count():
    try:
        return open(RAG_LOG).read().count("POST /v1/query/multi")
    except FileNotFoundError:
        return -1


def save(sub, name, payload):
    global seq
    seq += 1
    d = OUT / sub
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{seq:03d}_{name}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def web(name, method, path, body=None, record=True):
    """Gọi API Web, trả (status, json, ms). Ghi file trừ khi record=False (auth)."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(WEB + path, data=data, method=method, headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with opener.open(req, timeout=120) as r:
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
    if record:
        save("web", name, {"step": name, "request": {"method": method, "path": path, "body": body},
                           "status": status, "elapsedMs": ms, "response": js})
    return status, js, ms


def rag_direct(name, path, body, method="POST"):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(RAG + path, data=data, method=method,
                                 headers={"Content-Type": "application/json", "X-API-Key": rag_key()})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            status, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        status, raw = e.code, e.read()
    ms = int((time.time() - t0) * 1000)
    try:
        js = json.loads(raw) if raw else None
    except ValueError:
        js = {"raw": raw.decode(errors="replace")[:500]}
    # X-API-Key không bao giờ được ghi.
    save("rag_direct", name, {"step": name, "request": {"method": method, "path": path, "body": body},
                              "status": status, "elapsedMs": ms, "response": js})
    return status, js, ms


def case(cid, step, expected, ok, actual):
    verdict = "Pass" if ok is True else ("Fail" if ok is False else str(ok))
    results.append({"case": cid, "step": step, "expected": expected, "actual": actual, "verdict": verdict})
    print(f"[{verdict:5}] {cid:8} {step}: {actual}")


def lst(x, *keys):
    if isinstance(x, list):
        return x
    for k in keys:
        if isinstance(x, dict) and isinstance(x.get(k), list):
            return x[k]
    return []


def ask(name, conv, question, focus=None, top_k=None):
    body = {"question": question}
    if focus is not None:
        body["focusRepositoryIds"] = focus
    if top_k:
        body["topK"] = top_k
    return web(name, "POST", f"/api/conversations/{conv}/messages", body)


def digest(res):
    """Rút gọn một AskResultDto để ghi vào bảng kết quả."""
    a = (res or {}).get("assistantMessage") or {}
    return {
        "executionStatus": a.get("executionStatus"), "answerStatus": a.get("answerStatus"),
        "fallbackTriggered": a.get("fallbackTriggered"), "fallbackReason": a.get("fallbackReason"),
        "latencyMs": a.get("latencyMs"), "errorCode": a.get("errorCode"),
        "sources": [{"repo": s.get("displayName"), "focused": s.get("focused"), "fallback": s.get("usedAsFallback"),
                     "outcome": s.get("outcome"), "reason": s.get("reason"), "evidence": s.get("evidenceCount"),
                     "ms": s.get("latencyMs")} for s in a.get("sources") or []],
        "citations": [{"repo": c.get("displayName"), "file": c.get("filePath"), "start": c.get("startLine"),
                       "end": c.get("endLine")} for c in a.get("citations") or []],
        "answer": (a.get("content") or "")[:1500],
    }


def repo_names(res):
    return {c.get("displayName") for c in ((res or {}).get("assistantMessage") or {}).get("citations") or []}


def wait_ready(repo_id, label, timeout=420):
    t0 = time.time()
    last = None
    while time.time() - t0 < timeout:
        s, js, _ = web(f"poll_{label}", "GET", f"/api/repositories/{repo_id}", record=False)
        last = (js or {}).get("status")
        if last in ("ready", "failed"):
            return last, int(time.time() - t0), js
        time.sleep(2)
    return last or "timeout", int(time.time() - t0), None


def import_repo(project, url, label):
    s, js, _ = web(f"import_{label}", "POST", f"/api/projects/{project}/repositories", {"repoUrl": url})
    if s != 202:
        return None, f"HTTP {s} {(js or {}).get('code')}", 0
    status, secs, final = wait_ready(js["id"], label)
    save("web", f"import_{label}_final", {"status": status, "seconds": secs, "repository": final})
    return js["id"], status, secs


# ----------------------------------------------------------------------------------------------------------------

def stage0_setup():
    email = f"e2e-{secrets.token_hex(4)}@example.test"
    pw = secrets.token_urlsafe(16)
    s, _, _ = web("register", "POST", "/api/auth/register", {"email": email, "password": pw}, record=False)
    if s not in (200, 201):
        s, _, _ = web("login", "POST", "/api/auth/login", {"email": email, "password": pw}, record=False)
    assert s in (200, 201), f"đăng ký/đăng nhập thất bại: {s}"
    state["email_hash"] = secrets.token_hex(2)  # chỉ để nhận diện lần chạy, không ghi email

    s, p1, _ = web("project1_create", "POST", "/api/projects", {"name": "e2e-d40-main"})
    s, p2, _ = web("project2_create", "POST", "/api/projects", {"name": "e2e-d40-second"})
    state["p1"], state["p2"] = p1["id"], p2["id"]
    imp = {}
    for label, proj, url in (("A", state["p1"], FIXTURE_API), ("B", state["p1"], FIXTURE_CLIENT),
                             ("A2", state["p2"], FIXTURE_API), ("B2", state["p2"], FIXTURE_CLIENT)):
        rid, status, secs = import_repo(proj, url, label)
        state[label] = rid
        imp[label] = {"status": status, "seconds": secs}
    state["import"] = imp
    save("web", "import_times", imp)
    ok = all(v["status"] == "ready" for v in imp.values())
    case("S-setup", "1a import A, B (project 1) và A2, B2 (project 2) tới ready", "cả bốn ready", ok,
         ", ".join(f"{k}={v['status']}/{v['seconds']}s" for k, v in imp.items()))
    return ok


def stage1_cross():
    a, b, p1 = state["A"], state["B"], state["p1"]
    s, c, _ = web("conv1_create", "POST", f"/api/projects/{p1}/conversations", {"initialRepositoryId": a})
    state["conv1"] = conv = c["id"]
    case("S01", "1b tạo hội thoại với initialRepositoryId=A", "201, Scope = A", s in (200, 201), f"HTTP {s}")
    s, sc, _ = web("conv1_add_B", "POST", f"/api/conversations/{conv}/repositories", {"repositoryId": b})
    s2, sc2, _ = web("conv1_scope", "GET", f"/api/conversations/{conv}/repositories")
    members = lst(sc2, "repositories", "items")
    case("S02", "1b thêm B vào Scope, GET Scope", "2 repository (A, B)", s in (200, 201) and len(members) == 2,
         f"POST {s}, GET {s2}, {len(members)} repo")

    # 1c: không Focus
    s, r, ms = ask("ask_1c_no_focus", conv, Q_NO_FOCUS)
    state["r1c"] = r
    d = digest(r)
    both = {x["repo"] for x in d["sources"]} == {API_NAME, CLIENT_NAME} and all(
        x["outcome"] in ("searched_with_evidence", "searched_no_evidence") for x in d["sources"])
    case("F01", "1c không Focus: cả A và B được tìm", "sources có A và B đều đã tìm", s in (200, 201) and both,
         json.dumps({"http": s, "ms": ms, **{k: d[k] for k in ("executionStatus", "answerStatus", "sources")}}, ensure_ascii=False))
    ans = d["answer"]
    case("F01-nd", "1c nội dung nhắc order_id và total_after_discount", "đúng trường của OrderResponse",
         "total_after_discount" in ans and "order_id" in ans, ans[:300].replace("\n", " "))

    # 1d: Focus A, chỉ B trả lời được
    s, r, ms = ask("ask_1d_focus_A_only_B", conv, Q_ONLY_B, focus=[a])
    state["r1d"] = r
    d = digest(r)
    b_fb = any(x["repo"] == CLIENT_NAME and x["fallback"] for x in d["sources"])
    case("F05", "1d Focus=A, chỉ B có câu trả lời", "fallbackTriggered=true, B dùng fallback, citation từ B",
         s in (200, 201) and d["fallbackTriggered"] is True and b_fb and CLIENT_NAME in repo_names(r),
         json.dumps({"http": s, "ms": ms, **{k: d[k] for k in ("fallbackTriggered", "fallbackReason", "sources", "citations")}}, ensure_ascii=False))

    # chẩn đoán: topK=1 làm Focus chỉ còn 1 chunk (< 2) nên heuristic của RAG phải cho fallback
    s, r, ms = ask("ask_1d_diag_topk1", conv, Q_ONLY_B, focus=[a], top_k=1)
    d = digest(r)
    case("F05-topK1", "1d (chẩn đoán) Focus=A, topK=1, chỉ B có câu trả lời", "fallbackTriggered=true, citation từ B (nhánh fallback thật)",
         s in (200, 201) and d["fallbackTriggered"] is True and CLIENT_NAME in repo_names(r),
         json.dumps({"http": s, "ms": ms, **{k: d[k] for k in ("fallbackTriggered", "fallbackReason", "sources", "citations")}}, ensure_ascii=False))

    # 1e: cần cả hai
    s, r, ms = ask("ask_1e_both", conv, Q_BOTH)
    state["r1e"] = r
    d = digest(r)
    case("R11", "1e câu hỏi cần cả hai repo", "một câu trả lời, citation từ cả A và B",
         s in (200, 201) and {API_NAME, CLIENT_NAME} <= repo_names(r),
         json.dumps({"http": s, "ms": ms, **{k: d[k] for k in ("executionStatus", "answerStatus", "citations")}}, ensure_ascii=False))
    ans = d["answer"]
    case("R02-nd", "1e câu trả lời phân biệt hai get_order", "nêu được get_order của API và của client",
         ("get_order" in ans) and (("client" in ans.lower()) and ("api" in ans.lower())), ans[:400].replace("\n", " "))

    # extra: F02, F03, F04
    s, r, ms = ask("ask_F02_focus_A_evidence_in_A", conv, Q_ONLY_A, focus=[a])
    d = digest(r)
    case("F02", "Focus=A, bằng chứng chỉ ở A", "A được ưu tiên, trích dẫn từ A; B có thể không cần tìm",
         s in (200, 201) and API_NAME in repo_names(r),
         json.dumps({"http": s, "ms": ms, **{k: d[k] for k in ("fallbackTriggered", "sources", "citations")}}, ensure_ascii=False))
    s, r, ms = ask("ask_F03_focus_B", conv, Q_ONLY_B, focus=[b])
    d = digest(r)
    case("F03", "Focus=B, bằng chứng chỉ ở B", "B được ưu tiên, trích dẫn từ B",
         s in (200, 201) and CLIENT_NAME in repo_names(r),
         json.dumps({"http": s, "ms": ms, **{k: d[k] for k in ("fallbackTriggered", "sources", "citations")}}, ensure_ascii=False))
    s, r, ms = ask("ask_F04_focus_A_B", conv, Q_BOTH, focus=[a, b])
    d = digest(r)
    case("F04", "Focus=A+B, câu hỏi xuyên repo", "cả hai được tìm, trích dẫn từ cả hai",
         s in (200, 201) and {API_NAME, CLIENT_NAME} <= repo_names(r),
         json.dumps({"http": s, "ms": ms, **{k: d[k] for k in ("fallbackTriggered", "sources", "citations")}}, ensure_ascii=False))

    # 1f: mở từng citation
    checked = bad = 0
    detail = []
    for key in ("r1c", "r1d", "r1e"):
        for ct in ((state[key] or {}).get("assistantMessage") or {}).get("citations") or []:
            rid, fp = ct["repositoryId"], ct["filePath"]
            s, f, _ = web(f"citation_{key}_{ct['refId']}", "GET",
                          f"/api/repositories/{rid}/files?path={fp}&start={ct['startLine']}&end={ct['endLine']}")
            checked += 1
            right_repo = rid in (a, b) and ct.get("displayName") == FILE_REPO.get(fp, ct.get("displayName"))
            same = s in (200, 201) and f and f.get("path") == fp and f.get("start") == ct["startLine"] and (f.get("content") or "").strip() != ""
            snippet_ok = same and (ct.get("snippet") or "").strip()[:60] in (f.get("content") or "")
            if not (right_repo and same):
                bad += 1
            detail.append(f"{key}#{ct['refId']} {ct.get('displayName')}:{fp}:{ct['startLine']}-{ct['endLine']} http={s} snippet_khớp={bool(snippet_ok)}")
    case("R02", "1f mở GET files cho mọi citation", "đúng repo, file, dòng; displayName đúng", checked > 0 and bad == 0,
         f"{checked} citation, {bad} sai; " + "; ".join(detail))

    # 1g: latency
    rows = []
    for key in ("r1c", "r1d", "r1e"):
        a_msg = (state[key] or {}).get("assistantMessage") or {}
        rows.append({"turn": key, "webLatencyMs": a_msg.get("latencyMs"),
                     "sources": [(x.get("displayName"), x.get("latencyMs")) for x in a_msg.get("sources") or []]})
    save("web", "latency_summary", rows)


def stage_samples():
    """Mục 5: cặp request/response thành công của POST /v1/query/multi (cùng scope + focus như 1d)."""
    a, b = state["A"], state["B"]
    rows = psql(f"select id, index_id, repo_url from repositories where id in ('{a}','{b}')")
    idx = {r[0]: r[1] for r in rows}
    state["idx_all"] = [r[0] for r in psql("select index_id from repositories where index_id is not null")]
    body = {"question": Q_ONLY_B,
            "scope": [{"repository_id": a, "index_id": idx[a], "display_name": API_NAME},
                      {"repository_id": b, "index_id": idx[b], "display_name": CLIENT_NAME}],
            "focus_repository_ids": [a], "top_k": 8, "options": {"mode": "hybrid", "rerank": False}, "debug": False}
    s, js, ms = rag_direct("direct_success_focus_A", "/v1/query/multi", body)
    body2 = dict(body, question=Q_BOTH)
    body2.pop("focus_repository_ids")
    rag_direct("direct_success_both_no_focus", "/v1/query/multi", body2)
    case("S5-ok", "mục 5 gọi thẳng RAG /v1/query/multi (Focus=A)", "200", s in (200, 201), f"HTTP {s}, {ms} ms")
    state["rag_direct_latency_ms"] = (js or {}).get("latency_ms")


def stage2_errors():
    conv, a, b = state["conv1"], state["A"], state["B"]
    # 2a
    n0 = rag_post_count()
    s, js, _ = ask("err_2a_focus_outside_scope", conv, Q_NO_FOCUS, focus=[state["A2"]])
    s2, js2, _ = ask("err_2a_focus_unknown_guid", conv, Q_NO_FOCUS, focus=["00000000-0000-4000-8000-0000000000aa"])
    time.sleep(1)
    n1 = rag_post_count()
    same = s == s2 == 400 and (js or {}).get("code") == (js2 or {}).get("code") == "FOCUS_NOT_IN_SCOPE" \
        and (js or {}).get("detail") == (js2 or {}).get("detail")
    case("F11", "2a Focus ngoài Scope (repo khác project) và Guid không tồn tại", "400 FOCUS_NOT_IN_SCOPE giống nhau, RAG không nhận request",
         same and n0 == n1, f"HTTP {s}/{s2}, code {(js or {}).get('code')}, POST /v1/query/multi trước={n0} sau={n1}")

    # 2b
    s, r, ms = ask("err_2b_only_A_no_focus", conv, Q_ONLY_A)
    d = digest(r)
    b_src = [x for x in d["sources"] if x["repo"] == CLIENT_NAME]
    case("R03", "2b câu chỉ liên quan A, không Focus", "B = searched_no_evidence (ghi đúng thực tế)",
         (s in (200, 201) and b_src and b_src[0]["outcome"] == "searched_no_evidence"),
         json.dumps({"http": s, "ms": ms, "sources": d["sources"], "citations": d["citations"]}, ensure_ascii=False))

    # 2c
    s, r, ms = ask("err_2c_out_of_scope_question", conv, Q_NONE)
    d = digest(r)
    case("R10/F07", "2c câu ngoài phạm vi (VAT)", "answerStatus no_evidence",
         s in (200, 201) and d["answerStatus"] == "no_evidence",
         json.dumps({"http": s, "ms": ms, "answerStatus": d["answerStatus"], "sources": d["sources"], "citations": d["citations"], "answer": d["answer"][:400]}, ensure_ascii=False))

    # 2d timeout 1s
    env_set("RAG_QUERY_TIMEOUT_SECONDS", "1")
    web_restart()
    s, js, ms = ask("err_2d_timeout", conv, Q_NO_FOCUS)
    time.sleep(1)
    _, hist, _ = web("err_2d_history", "GET", f"/api/conversations/{conv}/messages")
    last = lst(hist, "messages", "items")[-1] if lst(hist, "messages", "items") else {}
    srcs = last.get("sources") or []
    ok = s == 504 and (js or {}).get("code") == "TIMEOUT" and last.get("errorCode") == "TIMEOUT" and srcs and all(
        x.get("outcome") == "unknown" and x.get("reason") == "request_failed" for x in srcs)
    case("Q04-timeout", "2d RAG_QUERY_TIMEOUT_SECONDS=1", "504 TIMEOUT, lượt lỗi trong lịch sử, sources unknown/request_failed", ok,
         f"HTTP {s} sau {ms} ms, code {(js or {}).get('code')}, errorCode lưu {last.get('errorCode')}, sources {[(x.get('outcome'), x.get('reason')) for x in srcs]}")
    env_set("RAG_QUERY_TIMEOUT_SECONDS", "65")
    web_restart()
    time.sleep(8)  # để RAG xong lượt bị Web bỏ

    # 2e RAG tắt
    rag_stop()
    s, js, ms = ask("err_2e_rag_down", conv, Q_NO_FOCUS)
    _, hist, _ = web("err_2e_history", "GET", f"/api/conversations/{conv}/messages")
    msgs = lst(hist, "messages", "items")
    last = msgs[-1] if msgs else {}
    srcs = last.get("sources") or []
    ok = s == 502 and (js or {}).get("code") == "RAG_UNAVAILABLE" and last.get("errorCode") == "RAG_UNAVAILABLE" and srcs and all(
        x.get("outcome") == "unknown" and x.get("reason") == "request_failed" for x in srcs)
    case("Q06-down", "2e RAG tắt", "502 RAG_UNAVAILABLE, lượt lỗi unknown/request_failed", ok,
         f"HTTP {s} sau {ms} ms, code {(js or {}).get('code')}, errorCode lưu {last.get('errorCode')}, sources {[(x.get('outcome'), x.get('reason')) for x in srcs]}")
    rag_start()
    s, js, ms = ask("err_2e_after_restart", conv, Q_NONE)
    case("Q06-up", "2e RAG bật lại, hỏi lại", "200 (index READY vẫn dùng được sau restart)", s in (200, 201),
         f"HTTP {s}, {ms} ms, answerStatus {(((js or {}).get('assistantMessage') or {}).get('answerStatus'))}")

    # 2f 503 thật
    p2, a2, b2 = state["p2"], state["A2"], state["B2"]
    s, c2, _ = web("conv2_create", "POST", f"/api/projects/{p2}/conversations", {"initialRepositoryId": a2})
    state["conv2"] = conv2 = c2["id"]
    web("conv2_add_B2", "POST", f"/api/conversations/{conv2}/repositories", {"repositoryId": b2})
    rows = psql(f"select id, index_id from repositories where id in ('{a2}','{b2}')")
    idx = {r[0]: r[1] for r in rows}
    state["idx_all"] += list(idx.values())
    # RAG trực tiếp: scope + câu hỏi giống nhau, trước và sau khi xoá index
    body = {"question": Q_NO_FOCUS,
            "scope": [{"repository_id": a2, "index_id": idx[a2], "display_name": API_NAME},
                      {"repository_id": b2, "index_id": idx[b2], "display_name": CLIENT_NAME}],
            "top_k": 8, "options": {"mode": "hybrid", "rerank": False}, "debug": False}
    for rid in (a2, b2):
        st, _, _ = rag_direct(f"direct_delete_index_{'A2' if rid == a2 else 'B2'}", f"/v1/indexes/{idx[rid]}", None, method="DELETE")
        state.setdefault("delete_status", []).append(st)
    s_d, js_d, _ = rag_direct("direct_503_all_indexes_unavailable", "/v1/query/multi", body)
    keys = sorted((js_d or {}).keys())
    detail = (js_d or {}).get("detail") if isinstance((js_d or {}).get("detail"), dict) else js_d
    state["rag503"] = {"status": s_d, "top_keys": keys}
    s, js, ms = ask("err_2f_503", conv2, Q_NO_FOCUS)
    _, hist, _ = web("err_2f_history", "GET", f"/api/conversations/{conv2}/messages")
    msgs = lst(hist, "messages", "items")
    last = msgs[-1] if msgs else {}
    srcs = last.get("sources") or []
    _, r_a, _ = web("err_2f_repo_A2", "GET", f"/api/repositories/{a2}")
    _, r_b, _ = web("err_2f_repo_B2", "GET", f"/api/repositories/{b2}")
    marked = (r_a or {}).get("status") == "failed" and (r_b or {}).get("status") == "failed"
    ok = s == 503 and (js or {}).get("code") == "ALL_SOURCES_UNAVAILABLE" and srcs and all(
        x.get("outcome") == "unavailable" and x.get("reason") == "index_not_found" for x in srcs) and marked
    case("R09", "2f xoá index của A2, B2 trực tiếp ở RAG rồi hỏi", "503 ALL_SOURCES_UNAVAILABLE, sources unavailable/index_not_found, repo failed", ok,
         f"RAG trực tiếp HTTP {s_d} (các khoá: {keys}); Web HTTP {s}, code {(js or {}).get('code')}, sources {[(x.get('outcome'), x.get('reason')) for x in srcs]}, repo A2={(r_a or {}).get('status')}/{(r_a or {}).get('errorCode')}, B2={(r_b or {}).get('status')}/{(r_b or {}).get('errorCode')}")

    # 2g
    s, js, _ = ask("err_2g_not_ready", conv2, Q_NO_FOCUS)
    _, hist, _ = web("err_2g_history", "GET", f"/api/conversations/{conv2}/messages")
    msgs = lst(hist, "messages", "items")
    last = msgs[-1] if msgs else {}
    srcs = last.get("sources") or []
    ok = s == 409 and (js or {}).get("code") == "NO_REPOSITORY_IN_SCOPE" and srcs and all(
        x.get("outcome") == "unavailable" and x.get("reason") == "repository_not_ready" for x in srcs)
    case("S07/R04", "2g hỏi lại khi cả hai repo đã failed", "409 NO_REPOSITORY_IN_SCOPE, lịch sử unavailable/repository_not_ready", ok,
         f"HTTP {s}, code {(js or {}).get('code')}, sources {[(x.get('outcome'), x.get('reason')) for x in srcs]}, số tin nhắn {len(msgs)}")

    case("outcome_missing", "2h RAG thật luôn trả đủ outcome", "kiểm bằng test tự động", "Không chạy được",
         "Kiểm bằng test tự động MultiQueryTests.An_Outcome_That_Rag_Does_Not_Report_Is_Recorded_As_Unknown")


def stage3_history():
    conv, a, b = state["conv1"], state["A"], state["B"]
    _, m0, _ = web("hist_before", "GET", f"/api/conversations/{conv}/messages?limit=500")
    msgs = lst(m0, "messages", "items")
    asst = [m for m in msgs if m.get("role") == "assistant"]
    users = [m for m in msgs if m.get("role") == "user"]
    ok_asst = all(m.get("scopeSnapshot") is not None and m.get("sources") is not None and m.get("focusRepositoryIds") is not None for m in asst)
    ok_user = all(m.get("focusRepositoryIds") is not None for m in users)
    errs = [m for m in asst if m.get("errorCode")]
    case("F13", "3 lịch sử hội thoại bước 1", "mỗi tin nhắn có scopeSnapshot, focusRepositoryIds, sources; lượt lỗi vẫn có",
         ok_asst and ok_user and len(errs) >= 2,
         f"{len(users)} user, {len(asst)} assistant, {len(errs)} lượt lỗi ({[m.get('errorCode') for m in errs]}); focus các lượt: {[m.get('focusRepositoryIds') for m in users]}")

    web("hist_remove_B_from_scope", "DELETE", f"/api/conversations/{conv}/repositories/{b}")
    s, _, _ = web("hist_delete_B_repository", "DELETE", f"/api/repositories/{b}")
    _, m1, _ = web("hist_after", "GET", f"/api/conversations/{conv}/messages?limit=500")
    same = json.dumps(m0, sort_keys=True) == json.dumps(m1, sort_keys=True)
    case("R06/R07/H2", "3 bỏ B khỏi Scope rồi xoá repository B, so JSON lịch sử", "JSON trước và sau giống hệt", same,
         f"DELETE repository HTTP {s}; JSON giống nhau = {same}")
    cited_b = [c for m in asst for c in (m.get("citations") or []) if c.get("repositoryId") == b]
    if cited_b:
        c = cited_b[0]
        s, js, _ = web("hist_open_deleted_B_citation", "GET",
                       f"/api/repositories/{b}/files?path={c['filePath']}&start={c['startLine']}&end={c['endLine']}")
        case("R07", "3 mở file của citation thuộc B đã xoá", "404, snippet đã lưu vẫn có", s == 404 and bool(c.get("snippet")),
             f"HTTP {s}, code {(js or {}).get('code')}, snippet đã lưu {len(c.get('snippet') or '')} ký tự")

    # S03: B đã ra khỏi Scope, hỏi câu chỉ B trả lời được
    s, r, ms = ask("hist_S03_after_removal", conv, Q_ONLY_B)
    d = digest(r)
    case("S03", "3 hỏi câu chỉ B trả lời được sau khi B bị bỏ", "B không được tìm (sources chỉ có A)",
         s in (200, 201) and [x["repo"] for x in d["sources"]] == [API_NAME],
         json.dumps({"http": s, "ms": ms, "sources": d["sources"], "answerStatus": d["answerStatus"]}, ensure_ascii=False))

    # 2i: bỏ repo cuối
    s, js, _ = web("scope_remove_last", "DELETE", f"/api/conversations/{conv}/repositories/{a}")
    case("2i-empty", "2i bỏ repository cuối của Scope", "409 SCOPE_CANNOT_BE_EMPTY",
         s == 409 and (js or {}).get("code") == "SCOPE_CANNOT_BE_EMPTY", f"HTTP {s}, code {(js or {}).get('code')}")
    case("2i-cap", "2i thêm repo thứ 6 vào Scope (cap 5)", "409 SCOPE_LIMIT_REACHED", "Không chạy được",
         "Cần 6 repository ready; giới hạn import 5 lần/10 phút/người không cho đủ. Đã có test tự động ConversationScopeTests.The_Cap_Is_Enforced_And_Leaves_The_Scope_Untouched")


def stage4_single():
    env_set("RAG_QUERY_API", "single")
    web_restart()
    p1, a = state["p1"], state["A"]
    s, c, _ = web("single_conv_create", "POST", f"/api/projects/{p1}/conversations", {})
    if s not in (200, 201):
        case("compat", "4 tạo hội thoại không initialRepositoryId (single)", "201", False, f"HTTP {s} {(c or {}).get('code')}")
    else:
        s, r, ms = ask("single_ask", c["id"], Q_NO_FOCUS)
        am = (r or {}).get("assistantMessage") or {}
        d40 = ("executionStatus", "answerStatus", "fallbackTriggered", "fallbackReason", "scopeSnapshot", "focusRepositoryIds", "sources")
        nulls = all(am.get(k) is None for k in d40)
        case("compat", "4 RAG_QUERY_API=single: hỏi như cũ", "200, mọi trường D40 là null, citations không có displayName",
             s in (200, 201) and nulls and bool(am.get("content")) and all(ct.get("displayName") is None for ct in am.get("citations") or []),
             f"HTTP {s}, {ms} ms, trường D40 đều null={nulls}, citations={len(am.get('citations') or [])}")
    env_set("RAG_QUERY_API", "multi")
    web_restart()


def stage_leak_scan():
    """Mục 3: không có indexId / index_id / giá trị index id thật trong mọi response của Web đã lưu."""
    idx = set(state.get("idx_all", []))
    hits = []
    n = 0
    for f in sorted((OUT / "web").glob("*.json")):
        txt = f.read_text()
        n += 1
        if re.search(r"indexid|index_id", txt, re.I) or any(i and i in txt for i in idx):
            hits.append(f.name)
    case("D10/D11", "3 grep toàn bộ file response Web đã lưu", "không có indexId, index_id hay index id thật", not hits,
         f"{n} file, {len(idx)} index id thật được tìm; vi phạm: {hits or 'không'}")


# ---------------------------------------------------------------------------------------------------------------
# Chạy lại sau PR #11 của RAG (relevance gate 0.45, fallback theo độ liên quan). Dùng: --mode pr11
# ---------------------------------------------------------------------------------------------------------------
Q_ONLY_B_EN = "How does the Python client get total_after_discount from the API?"
Q_ONLY_A_EN = "Which fields does the OrderResponse model in the API define and what does load_order do?"
Q_NONE_EN = "Where is the VAT calculation function?"
Q_B5_VI = "Client Python dùng thư viện HTTP nào và xử lý lỗi HTTP ra sao?"
Q_B5_EN = "Which HTTP library does the Python client use and how does it handle HTTP errors?"
Q_BOTH_EN = "How does total_after_discount travel from the API to the client? What does get_order do in each repo?"

# Đáp án đúng của Smart-Journaling-System (commit fda682b), ghi trước khi hỏi: (đường dẫn hoặc tiền tố thư mục, dòng đầu, dòng cuối)
SJS_QUESTIONS = [
    ("J1 routers", "Backend có những router nào và mỗi router phụ trách việc gì?",
     "Which routers does the backend have and what is each router responsible for?",
     [("backend/app/main.py", 33, 38), ("backend/app/routers/", 1, 9999)]),
    ("J2 create_access_token", "Hàm create_access_token tạo token như thế nào?",
     "How does the create_access_token function create a token?",
     [("backend/app/services/auth_service.py", 21, 26)]),
    ("J3 analyze flow", "Khi gọi POST /api/entries/{id}/analyze thì backend xử lý những bước nào?",
     "What steps does the backend take when POST /api/entries/{id}/analyze is called?",
     [("backend/app/routers/entries.py", 87, 96), ("backend/app/services/ai_service.py", 30, 114)]),
    ("J4 confirmed", "Khi nào một tình trạng sức khỏe tâm thần của người dùng được đánh dấu confirmed?",
     "When is a user's mental health condition marked as confirmed?",
     [("backend/app/services/condition_service.py", 54, 460)]),
    ("J5 triggered_emotions", "Danh sách triggered_emotions được tính như thế nào và những nhãn cảm xúc nào bị loại?",
     "How is the triggered_emotions list computed and which emotion labels are excluded?",
     [("Module/api/services/module1.py", 21, 55)]),
    ("J6 admin toggle", "Admin vô hiệu hóa một người dùng như thế nào, có chặn tự vô hiệu hóa chính mình không?",
     "How does an admin deactivate a user, and is self-deactivation prevented?",
     [("backend/app/services/admin_service.py", 93, 115), ("backend/app/routers/admin.py", 41, 47)]),
]
pr11_rows = []


def src_map(d):
    return {x["repo"]: x for x in d["sources"]}


def pr11_row(cid, lang, status, d, ok, note):
    src = src_map(d)
    pr11_rows.append({
        "case": cid, "lang": lang, "http": status, "verdict": "Pass" if ok else "Fail", "note": note,
        "answerStatus": d["answerStatus"], "fallbackTriggered": d["fallbackTriggered"], "fallbackReason": d["fallbackReason"],
        "sources": {k.split("/")[-1]: [v["outcome"], v["reason"], v["evidence"]] for k, v in src.items()},
        "cited": [f'{c["repo"].split("/")[-1]}:{c["file"]}:{c["start"]}-{c["end"]}' for c in d["citations"]],
        "latencyMs": d["latencyMs"]})
    case(f"{cid}/{lang}", f"{cid} ({lang})", note, ok,
         f"fallback={d['fallbackTriggered']} answer={d['answerStatus']} " +
         " ".join(f"{k.split('/')[-1]}={v['outcome']}({v['evidence']})" for k, v in src.items()) +
         f" cited={sorted({c['repo'].split('/')[-1] for c in d['citations']})}")


def run_fixture_case(conv, cid, question_vi, question_en, focus, expect, note, top_k=None):
    for lang, q in (("vi", question_vi), ("en", question_en)):
        s, r, ms = ask(f"pr11_{cid}_{lang}", conv, q, focus=focus, top_k=top_k)
        d = digest(r)
        if s not in (200, 201):
            d = digest(None)
            pr11_row(cid, lang, s, d, False, f"{note}; HTTP {s} {(r or {}).get('code')}")
            continue
        src, cited = src_map(d), {c["repo"] for c in d["citations"]}
        pr11_row(cid, lang, s, d, bool(expect(d, src, cited)), note)


def stage_pr11_fixture():
    conv, a, b = state["conv1"], state["A"], state["B"]
    A, B = API_NAME, CLIENT_NAME
    run_fixture_case(conv, "F05", Q_ONLY_B, Q_ONLY_B_EN, [a],
                     lambda d, s, c: d["fallbackTriggered"] is True and s[B]["outcome"] == "searched_with_evidence" and B in c,
                     "Focus=A, chỉ B trả lời được: fallback sang B, B có bằng chứng, citation từ B")
    run_fixture_case(conv, "F05b", Q_B5_VI, Q_B5_EN, [a],
                     lambda d, s, c: d["fallbackTriggered"] is True and s[B]["outcome"] == "searched_with_evidence" and B in c,
                     "Focus=A, câu chỉ B trả lời được và KHÔNG chứa token trùng với A (total_after_discount): fallback sang B")
    run_fixture_case(conv, "F05-topK1", Q_ONLY_B, Q_ONLY_B_EN, [a],
                     lambda d, s, c: d["fallbackTriggered"] is True and s[B]["outcome"] == "searched_with_evidence" and B in c,
                     "như F05 với topK=1", top_k=1)
    run_fixture_case(conv, "R03", Q_ONLY_A, Q_ONLY_A_EN, None,
                     lambda d, s, c: s[A]["outcome"] == "searched_with_evidence" and s[B]["outcome"] == "searched_no_evidence" and B not in c,
                     "câu chỉ liên quan A, không Focus: B searched_no_evidence")
    run_fixture_case(conv, "F02", Q_ONLY_A, Q_ONLY_A_EN, [a],
                     lambda d, s, c: d["fallbackTriggered"] is False and s[A]["outcome"] == "searched_with_evidence" and A in c,
                     "Focus=A, A trả lời được: không fallback")
    run_fixture_case(conv, "VAT", Q_NONE, Q_NONE_EN, None,
                     lambda d, s, c: all(x["outcome"] == "searched_no_evidence" for x in s.values()) and d["answerStatus"] == "no_evidence",
                     "ngoài phạm vi: cả hai searched_no_evidence, no_evidence")
    run_fixture_case(conv, "BOTH", Q_BOTH, Q_BOTH_EN, None,
                     lambda d, s, c: {A, B} <= c, "cần cả hai repo: citation từ A và B")


def overlaps(cite, expected):
    for path, lo, hi in expected:
        same = cite["file"].startswith(path) if path.endswith("/") else cite["file"] == path
        if same and cite["start"] <= hi and cite["end"] >= lo:
            return True
    return False


def stage_pr11_sjs():
    p3, sjs = state["p3"], state["SJS"]
    s, c, _ = web("pr11_sjs_conv_create", "POST", f"/api/projects/{p3}/conversations", {"initialRepositoryId": sjs})
    state["conv_sjs"] = conv = c["id"]
    for cid, vi, en, expected in SJS_QUESTIONS + [q[:4] for q in SJS_NEW_QUESTIONS]:
        for lang, q in (("vi", vi), ("en", en)):
            s, r, ms = ask(f"pr11_{cid.split()[0]}_{lang}", conv, q)
            d = digest(r) if s in (200, 201) else digest(None)
            good = [c for c in d["citations"] if overlaps(c, expected)]
            if expected:
                ok = s in (200, 201) and d["answerStatus"] == "answered" and bool(good)
                note = f"{cid}: " + ("citation đúng" if good else ("không có citation đúng" if s in (200, 201) else f"HTTP {s}"))
            else:  # câu ngoài phạm vi
                ok = s in (200, 201) and d["answerStatus"] == "no_evidence" and not d["citations"]
                note = f"{cid}: mong đợi no_evidence"
            pr11_row(cid.split()[0], lang, s, d, ok, note)


def stage_pr11_single():
    env_set("RAG_QUERY_API", "single")
    web_restart()
    s, c, _ = web("pr11_single_conv_create", "POST", f"/api/projects/{state['p3']}/conversations", {})
    if s not in (200, 201):
        case("single", "RAG_QUERY_API=single tạo hội thoại", "201", False, f"HTTP {s} {(c or {}).get('code')}")
    else:
        for i, q in enumerate(("Backend có những router nào và mỗi router phụ trách việc gì?",
                               "Đăng ký và đăng nhập hoạt động thế nào, JWT được tạo và kiểm tra ở đâu?"), 1):
            s, r, ms = ask(f"pr11_single_ask{i}", c["id"], q)
            am = (r or {}).get("assistantMessage") or {}
            d40 = ("executionStatus", "answerStatus", "fallbackTriggered", "fallbackReason", "scopeSnapshot", "focusRepositoryIds", "sources")
            case(f"single-{i}", "RAG_QUERY_API=single, câu tiếng Việt cũ", "200, trường D40 đều null",
                 s in (200, 201) and all(am.get(k) is None for k in d40),
                 f"HTTP {s}, {ms} ms, citations={len(am.get('citations') or [])}, D40 null={all(am.get(k) is None for k in d40)}")
    # truy xuất của /v1/query (đường đơn) không đổi: ghi top chunk để so với lần thủ công trước PR
    idx = psql(f"select index_id from repositories where id = '{state['SJS']}'")[0][0]
    st, js, _ = rag_direct("direct_single_query_debug", "/v1/query",
                           {"index_id": idx, "question": "Backend có những router nào và mỗi router phụ trách việc gì?", "top_k": 8,
                            "options": {"mode": "hybrid", "rerank": False}, "debug": True})
    top = [c["file_path"] for c in ((js or {}).get("debug") or {}).get("retrieved", [])][:5]
    case("single-retrieval", "/v1/query debug, câu tiếng Việt router", "top chunk như trước PR (Module/api/main.py, backend/app/seed.py, backend/app/main.py...)",
         "Ghi nhận", f"top5={top}")
    env_set("RAG_QUERY_API", "multi")
    web_restart()


def main_pr11(args):
    global OUT
    OUT = pathlib.Path(args.out)
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    orig = env_file().read_text()
    t0 = time.time()
    try:
        email = f"e2e-{secrets.token_hex(4)}@example.test"
        pw = secrets.token_urlsafe(16)
        s, _, _ = web("register", "POST", "/api/auth/register", {"email": email, "password": pw}, record=False)
        assert s in (200, 201), f"đăng ký thất bại: {s}"
        s, p1, _ = web("project1_create", "POST", "/api/projects", {"name": "e2e-pr11-fixture"})
        s, p3, _ = web("project3_create", "POST", "/api/projects", {"name": "e2e-pr11-sjs"})
        state["p1"], state["p3"] = p1["id"], p3["id"]
        imp = {}
        for label, proj, url in (("A", state["p1"], FIXTURE_API), ("B", state["p1"], FIXTURE_CLIENT), ("SJS", state["p3"], SJS_URL)):
            rid, status, secs = import_repo(proj, url, label)
            state[label] = rid
            imp[label] = {"status": status, "seconds": secs}
        case("S-setup", "import A, B, Smart-Journaling-System", "cả ba ready", all(v["status"] == "ready" for v in imp.values()),
             ", ".join(f"{k}={v['status']}/{v['seconds']}s" for k, v in imp.items()))
        if all(v["status"] == "ready" for v in imp.values()):
            s, c, _ = web("pr11_conv_fixture", "POST", f"/api/projects/{state['p1']}/conversations", {"initialRepositoryId": state["A"]})
            state["conv1"] = c["id"]
            web("pr11_conv_fixture_add_B", "POST", f"/api/conversations/{c['id']}/repositories", {"repositoryId": state["B"]})
            for fn in (stage_pr11_fixture, stage_pr11_sjs, stage_pr11_single):
                try:
                    fn()
                except Exception as e:  # noqa: BLE001
                    case("ERROR", fn.__name__, "chạy hết", False, f"{type(e).__name__}: {e}")
            idx = [r[0] for r in psql("select index_id from repositories where index_id is not null")]
            state["idx_all"] = idx
            stage_leak_scan()
    finally:
        env_file().write_text(orig)
        (OUT / "pr11_rows.json").write_text(json.dumps(pr11_rows, ensure_ascii=False, indent=2) + "\n")
        (OUT / "results.json").write_text(json.dumps({"results": results, "seconds": int(time.time() - t0)}, ensure_ascii=False, indent=2) + "\n")
    p = sum(1 for r in results if r["verdict"] == "Pass")
    f = sum(1 for r in results if r["verdict"] == "Fail")
    print(f"\nPass {p}, Fail {f}, khác {len(results) - p - f}; {int(time.time() - t0)} s")


def main():
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="samples")
    ap.add_argument("--mode", default="full", choices=["full", "pr11"])
    args = ap.parse_args()
    if args.mode == "pr11":
        return main_pr11(args)
    OUT = pathlib.Path(args.out)
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    orig = env_file().read_text()
    t0 = time.time()
    try:
        if not stage0_setup():
            print("Import không xong, dừng.")
        else:
            for fn in (stage1_cross, stage_samples, stage2_errors, stage3_history, stage4_single):
                try:
                    fn()
                except Exception as e:  # noqa: BLE001
                    case("ERROR", fn.__name__, "chạy hết", False, f"{type(e).__name__}: {e}")
            stage_leak_scan()
    finally:
        env_file().write_text(orig)  # trả .env như lúc bắt đầu (RAG_QUERY_API/timeout đã được trả trong từng bước)
        if not rag_up():
            rag_start()
        (OUT / "results.json").write_text(json.dumps({"results": results, "import": state.get("import"),
                                                      "rag503": state.get("rag503"),
                                                      "rag_direct_latency_ms": state.get("rag_direct_latency_ms"),
                                                      "seconds": int(time.time() - t0)}, ensure_ascii=False, indent=2) + "\n")
    p = sum(1 for r in results if r["verdict"] == "Pass")
    f = sum(1 for r in results if r["verdict"] == "Fail")
    print(f"\nPass {p}, Fail {f}, khác {len(results) - p - f}; {int(time.time() - t0)} s")
    sys.exit(1 if f else 0)


if __name__ == "__main__":
    main()
