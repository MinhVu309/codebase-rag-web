"""Chạy lại sau PR #11 với LLM thật: (1) import repo không có .py, (2) cold start RAG.
Dùng: RAG_LOG=/tmp/uvicorn.log RAG_DIR=/duong/dan/codebase-rag-service python3 run_invalid_repo_coldstart.py --out samples-real-extra
Dùng lại hàm trong run_e2e_d40.py; không ghi email, mật khẩu hay cookie."""
import argparse, json, pathlib, secrets, shutil, time
import run_e2e_d40 as e

JS_REPO = "https://github.com/sindresorhus/is-plain-obj"  # JS/TS thuần, không có file .py
Q = e.Q_ONLY_A  # câu F02: A trả lời được


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="samples-real-extra")
    a = ap.parse_args()
    e.OUT = pathlib.Path(a.out)
    if e.OUT.exists():
        shutil.rmtree(e.OUT)
    e.OUT.mkdir(parents=True)
    out = {}
    s, _, _ = e.web("register", "POST", "/api/auth/register",
                    {"email": f"e2e-{secrets.token_hex(4)}@example.test", "password": secrets.token_urlsafe(16)}, record=False)
    assert s in (200, 201), s
    s, p, _ = e.web("project_create", "POST", "/api/projects", {"name": "e2e-real-extra"})
    proj = p["id"]
    # 1. INVALID_REPO
    s, js, _ = e.web("import_js", "POST", f"/api/projects/{proj}/repositories", {"repoUrl": JS_REPO})
    status, secs, final = e.wait_ready(js["id"], "js")
    e.save("web", "import_js_final", {"status": status, "seconds": secs, "repository": final})
    out["invalid_repo"] = {"http": s, "status": status, "seconds": secs,
                           "errorCode": (final or {}).get("errorCode"), "errorMessage": (final or {}).get("errorMessage")}
    # 2. cold start: import A, tắt RAG, bật lại, hỏi hai lượt liên tiếp
    rid, st, secs = e.import_repo(proj, e.FIXTURE_API, "A")
    s, c, _ = e.web("conv_create", "POST", f"/api/projects/{proj}/conversations", {"initialRepositoryId": rid})
    conv = c["id"]
    e.rag_stop()
    t0 = time.time()
    e.rag_start()
    up_s = round(time.time() - t0, 1)
    turns = []
    for i in (1, 2):
        s, r, ms = e.ask(f"cold_turn{i}", conv, Q)
        d = e.digest(r) if s in (200, 201) else {}
        turns.append({"turn": i, "http": s, "webMs": ms, "ragLatencyMs": d.get("latencyMs"), "answerStatus": d.get("answerStatus")})
    out["cold_start"] = {"ragStartSeconds": up_s, "turns": turns}
    (e.OUT / "extra_results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
