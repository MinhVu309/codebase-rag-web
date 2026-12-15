#!/usr/bin/env python3
"""Kiểm thử hai fixture đa ngôn ngữ qua Web (RAG_QUERY_API=multi), RAG thật ở 14d43d3. Chỉ thư viện chuẩn.

Dùng (cùng điều kiện với run_contract_v05.py, dùng lại user trong state.local.json):
    python3 run_multilang.py setup --out samples/multilang --fixtures <thư mục chứa repos/ và multilang-fixtures/>
    python3 run_multilang.py ask --label rerank_off --out samples/multilang --fixtures ...
Đáp án đọc từ ANSWER_KEY.json nằm NGOÀI hai repo được index.
"""
import argparse
import json
import pathlib
import subprocess
import sys
import time
import urllib.parse

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import run_contract_v05 as base  # noqa: E402

REPOS = {
    "js-ts": ("https://github.com/MinhVu309/rag-fixture-multilang-js-ts", "js-ts-only", "js_ts_only"),
    "mixed": ("https://github.com/MinhVu309/rag-fixture-multilang-mixed", "mixed-language", "mixed_language"),
}
EXT_LANG = {".ts": "typescript", ".tsx": "tsx", ".js": "javascript", ".py": "python", ".java": "java", ".cs": "c_sharp"}
EXPECTED_LANGS = {"js-ts": {"javascript", "typescript", "tsx"}, "mixed": {"python", "javascript", "typescript", "java", "c_sharp"}}
KEY_TERMS = {
    "JS-01": ["subtotal", "discount"], "JS-02": ["10", "5"], "JS-03": ["getOrderTotalRoute", "200"],
    "JS-04": ["125", "12.5", "112.5"], "MIX-01": ["calculate_total_after_discount"], "MIX-02": ["/total", "total_after_discount"],
    "MIX-03": ["OrderTotalResponse"], "MIX-04": ["IllegalStateException"], "MIX-05": ["2.5", "8"],
    "MIX-06": ["total_after_discount"],
}


def git_sha(path):
    return subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def cmd_setup(fx):
    st = base.load_state()
    base.login(st)
    _, p, _ = base.web("POST", "/api/projects", {"name": "e2e-multilang-fixtures"})
    ml = {"project": p["id"], "repos": {}}
    for key, (url, local, _) in REPOS.items():
        sha = git_sha(fx / "repos" / local)
        s, js, _ = base.web("POST", f"/api/projects/{p['id']}/repositories", {"repoUrl": url, "ref": sha})
        assert s == 202, f"import {key}: {s} {js}"
        final, secs = base.wait_ready(js["id"])
        ml["repos"][key] = {"id": js["id"], "sha": sha}
        langs = {x["language"]: x for x in (final or {}).get("languages") or []}
        base.save(f"setup/import_{key}.json", {"request": {"repoUrl": url, "ref": sha}, "seconds": secs, "repository": final})
        print(key, (final or {}).get("status"), "pushed", sha, "indexed", (final or {}).get("commitSha"), secs, "s", sorted(langs))
        _, c, _ = base.web("POST", f"/api/projects/{p['id']}/conversations", {"initialRepositoryId": js["id"]})
        ml["repos"][key]["conv"] = c["id"]
    (base.OUT / "state.local.json").write_text(json.dumps(ml, indent=2))


def check_files(fx, ml):
    rows = []
    for key, (_, local, _) in REPOS.items():
        root = fx / "repos" / local
        rid = ml["repos"][key]["id"]
        _, repo, _ = base.web("GET", f"/api/repositories/{rid}")
        stats = {x["language"]: x for x in repo.get("languages") or []}
        files = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True).stdout.split()
        for f in files:
            text = (root / f).read_text()
            n = len(text.splitlines())
            s, js, _ = base.web("GET", f"/api/repositories/{rid}/files?path={urllib.parse.quote(f)}&start=1&end={n}")
            js = js or {}
            got = js.get("content") or ""
            exp_lang = EXT_LANG.get(pathlib.Path(f).suffix)
            row = {"repo": key, "file": f, "lines": n, "http": s, "language": js.get("language"), "expected_language": exp_lang,
                   "content_equal": got.splitlines() == text.splitlines(), "start": js.get("start"), "end": js.get("end"),
                   "commitSha": js.get("commitSha")}
            row["ok"] = (s == 200 and row["content_equal"] and row["language"] == exp_lang) if exp_lang else None
            rows.append(row)
            print(row)
        exp = EXPECTED_LANGS[key]
        rows.append({"repo": key, "file": "<stats>", "languages": stats, "ok": set(stats) == exp,
                     "expected_language": sorted(exp)})
        print(key, "stats", stats)
    base.save("files_check.json", rows)
    return rows


def overlap(c, e):
    return c["file"] == e["file"] and c["start"] <= e["lines"][1] and c["end"] >= e["lines"][0]


def cmd_ask(fx, label):
    st = base.load_state()
    base.login(st)
    ml = json.loads((base.OUT / "state.local.json").read_text())
    if label == "rerank_off":
        check_files(fx, ml)
    key_file = json.loads((fx / "multilang-fixtures" / "ANSWER_KEY.json").read_text())
    results = []
    for key, (_, _, ak) in REPOS.items():
        conv = ml["repos"][key]["conv"]
        for item in key_file[ak]:
            off = base.log_offset()
            s, js, ms = base.web("POST", f"/api/conversations/{conv}/messages", {"question": item["question"]})
            time.sleep(0.3)
            recs, _ = base.retrieval_lines_from(off)
            retr = [{"chunks": r["chunks"], "rerank": r["rerank"], "ms": r["ms"]} for r in recs if "event" not in r]
            gens = [{k: r[k] for k in ("error", "ms", "input_tokens", "output_tokens")} for r in recs if r.get("event") == "generation"]
            d = base.digest(js)
            cites = d["citations"]
            hit = [e for e in item["expected_citations"] if any(overlap(c, e) for c in cites)]
            wrong_path = [c for c in cites if c["file"] not in {e["file"] for e in item["expected_citations"]}]
            terms = [t for t in KEY_TERMS[item["id"]] if t.lower() not in d["answer"].lower()]
            viewer = base.open_citations(d) if s in (200, 201) else []
            full = s in (200, 201) and d["answerStatus"] == "answered" and len(hit) == len(item["expected_citations"]) and not terms
            verdict = "PASS" if full else ("PARTIAL" if hit else "FAIL")
            row = {"config": label, "repo": key, "id": item["id"], "http": s, "verdict": verdict, "answerStatus": d["answerStatus"],
                   "expected": [f"{e['file']}:{e['lines'][0]}-{e['lines'][1]}" for e in item["expected_citations"]],
                   "cited": [f"{c['file']}:{c['start']}-{c['end']}" for c in cites], "expected_hit": len(hit),
                   "other_paths": [f"{c['file']}:{c['start']}-{c['end']}" for c in wrong_path], "missing_terms": terms,
                   "viewer_ok": all(v["ok"] for v in viewer) if viewer else None, "latencyMs": d["latencyMs"], "elapsedMs": ms,
                   "usage": gens}
            results.append(row)
            base.save(f"{label}/{item['id']}.json", {"request": {"question": item["question"], "scope": [f"<{key}>"]}, "status": s,
                                                       "digest": d, "expected_answer": item["answer"], "retrieval_log": retr,
                                                       "generations": gens, "code_viewer": viewer, "check": row})
            print(f"[{verdict:7}] {label} {item['id']} ans={d['answerStatus']} cited={row['cited']} missing={terms}")
    base.save(f"{label}/results.json", results)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["setup", "ask"])
    ap.add_argument("--label", default="rerank_off")
    ap.add_argument("--out", default="samples/multilang")
    ap.add_argument("--state", default="samples/state.local.json")
    ap.add_argument("--fixtures", required=True)
    a = ap.parse_args()
    base.OUT = pathlib.Path(a.out)
    base.state_path = lambda: pathlib.Path(a.state)
    fx = pathlib.Path(a.fixtures)
    {"setup": lambda: cmd_setup(fx), "ask": lambda: cmd_ask(fx, a.label)}[a.cmd]()
