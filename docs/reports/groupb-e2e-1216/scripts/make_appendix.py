"""Sinh phụ lục chi tiết (mỗi lượt hỏi: câu hỏi, repo, chế độ, chunk + score + giữ/loại, Focus/fallback, citation, kết quả) từ samples/."""
import json, pathlib, sys
root = pathlib.Path(sys.argv[1])
REPO = {"A": "d40-orders-api", "B": "d40-orders-client", "OTHER": "Smart-Journaling-System"}
runs = [("rerank_off", "D40, rerank OFF"), ("rerank_on", "D40, rerank ON"), ("sjs_rerank_off", "SJS, rerank OFF"),
        ("sjs_rerank_on", "SJS, rerank ON"), ("sjs_rerank_on_retry", "SJS, rerank ON, chạy lại"),
        ("e09_on_timeout", "E09, rerank ON, timeout lượt sinh fallback"), ("e09_on_llm_error", "E09, rerank ON, lỗi LLM lượt sinh fallback"),
        ("e09_off_timeout", "E09, rerank OFF, timeout lượt sinh fallback"), ("e09_off_llm_error", "E09, rerank OFF, lỗi LLM lượt sinh fallback")]
out = ["# Phụ lục: chi tiết từng lượt hỏi (PR #32, 16/12/2026)", "",
       "Sinh tự động từ `samples/` bằng `scripts/make_appendix.py`. Mỗi chunk ghi `dòng: score (+ giữ / − loại)`. "
       "Score là `relevance_score` (rerank OFF: điểm relevance legacy; rerank ON: `relevance_score` của OpenRouter, trùng `rerank_score`). "
       "`chunk_id` đầy đủ nằm trong file JSON của từng lượt. Câu trả lời đầy đủ cũng ở đó.", ""]
for lab, title in runs:
    d = root / lab
    if not d.is_dir():
        continue
    out += [f"## {title} (`{lab}`)", ""]
    for f in sorted(d.glob("*.json")):
        if f.name == "results.json":
            continue
        r = json.loads(f.read_text())
        focus = ",".join(REPO.get(x, x) for x in (r.get("focus") or [])) or "không"
        out.append(f"### {r['case']} / {r['lang']} — {r['verdict']}")
        out.append("")
        out.append(f"- Câu hỏi: {r['question']}")
        out.append(f"- Focus: {focus}. HTTP {r['http']}, executionStatus `{r['executionStatus']}`, answerStatus `{r['answerStatus']}`, "
                   f"fallback `{r['fallbackTriggered']}` / `{r['fallbackReason']}`, latency RAG {r['latencyMs']} ms")
        for s, v in (r.get("sources") or {}).items():
            out.append(f"- Nguồn {s}: focused={v['focused']}, fallback={v['fallback']}, outcome `{v['outcome']}`, evidence {v['evidence']}")
        for rr in r.get("retrieval") or []:
            cs = ", ".join(f"{c['path']}:{c['lines']} {(c['relevance'] if c['relevance'] is not None else (c['rerank'] or 0)):.3f} ({'+' if c['kept'] else '−'})" for c in rr["chunks"])
            out.append(f"- Truy xuất {REPO.get(rr['repo'], rr['repo'])} (rerank={rr['rerank']}, provider={rr['chunks'][0]['provider'] if rr['chunks'] else None}, {rr['ms']} ms): {cs}")
        out.append(f"- Citation: {', '.join(r['citations']) or 'không'}; Code Viewer mở đúng: {r['viewer_ok']}")
        gens = r.get("generations") or []
        if gens:
            out.append("- Lượt sinh: " + "; ".join(f"{'fallback' if g['fallback_prompt'] else 'lượt 1'} {g['ms']} ms lỗi={g['error']}" for g in gens))
        out.append(f"- Đánh giá: {r['note']}")
        out.append("")
(root.parent / "phu-luc-chi-tiet.md").write_text("\n".join(out) + "\n")
print(len(out))
