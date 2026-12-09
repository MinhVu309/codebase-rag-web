#!/usr/bin/env python3
"""Gọi OpenRouterLanguageModel của repo RAG với response giả (httpx.MockTransport) và ghi lại log nó phát ra.

Không gọi mạng, không đọc .env, không sửa repo RAG. Khoá, câu hỏi, đoạn code và câu trả lời đều là chuỗi giả có
đánh dấu (canary); script chỉ báo canary nào xuất hiện trong log (gồm cả traceback) và thay nó bằng nhãn trong file ra.
Request body mà mock nhận được không được ghi ra: chỉ đếm số "\\n" nguyên văn và số xuống dòng thật.

    RAG_DIR=... <RAG_DIR>/.venv/bin/python check_openrouter_error_logs.py --out mock_error_logs.txt
"""
import argparse
import io
import json
import logging
import os
import sys

import httpx

sys.path.insert(0, os.environ["RAG_DIR"])
from rag.generation import openrouter  # noqa: E402

CANARIES = {
    "KEY": "CANARY-KEY-7f3a",
    "QUESTION": "CANARY-QUESTION-91bc",
    "CODE": "CANARY-CODE-55de",
    "ANSWER": "CANARY-ANSWER-c204",
}
M1, M2 = "primary/model", "backup/model"
real_client = httpx.Client


class BrokenStream(httpx.SyncByteStream):
    """Header đã về (200), đọc body thì lỗi."""

    def __init__(self, exc):
        self.exc = exc

    def __iter__(self):
        yield b'{"id": "'
        raise self.exc


def ok(content="OK " + CANARIES["ANSWER"], model=M1, provider="prov-ok", **choice):
    return httpx.Response(200, json={
        "model": model, "provider": provider,
        "choices": [{"message": {"content": content}, "finish_reason": "stop", **choice}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 2},
    })


def empty(content, finish_reason):
    return httpx.Response(200, json={
        "model": M1, "provider": "prov-A",
        "choices": [{"message": {"content": content}, "finish_reason": finish_reason}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 1200},
    })


# (mã, mô tả, models, danh sách phản hồi theo thứ tự gọi; mỗi phần tử là hàm trả Response)
CASES = [
    ("1", "200, body có error, không có choices", [M1], [lambda: httpx.Response(200, json={
        "error": {"code": 502, "message": "Provider returned error", "metadata": {"provider_name": "prov-A"}}})]),
    ("2", "200, content rỗng", [M1], [lambda: empty("", "stop")]),
    ("3", "200, choices=[]", [M1], [lambda: httpx.Response(200, json={"model": M1, "provider": "prov-A", "choices": []})]),
    ("4a", "200, body không phải JSON: toàn khoảng trắng", [M1], [lambda: httpx.Response(200, content=b"\n\n   \n")]),
    ("4b", "200, body không phải JSON: trang HTML nhiều dòng", [M1],
     [lambda: httpx.Response(200, content=b"<html>\n<body>\nBad gateway\n</body>\n</html>\n")]),
    ("5", "đứt kết nối khi đọc body (ReadError)", [M1],
     [lambda: httpx.Response(200, stream=BrokenStream(httpx.ReadError("connection reset by peer")))]),
    ("6", "429 rồi 500 (hai model)", [M1, M2], [
        lambda: httpx.Response(429, json={"error": {"code": 429, "message": "Rate limit exceeded",
                                                    "metadata": {"provider_name": "prov-A"}}}),
        lambda: httpx.Response(500, json={"error": {"code": 500, "message": "Internal Server Error"}})]),
    ("7a", "timeout trước khi có header", [M1], [lambda: httpx.ReadTimeout("timed out")]),
    ("7b", "timeout khi đang đọc body", [M1],
     [lambda: httpx.Response(200, stream=BrokenStream(httpx.ReadTimeout("timed out")))]),
    ("8", "hai model: model 1 lỗi 503, model 2 thành công", [M1, M2], [
        lambda: httpx.Response(503, json={"error": {"code": 503, "message": "No instances available",
                                                    "metadata": {"provider_name": "prov-A"}}}),
        lambda: ok(model=M2, provider="prov-B")]),
    # Ca bổ sung, theo hình dạng trong tài liệu lỗi của OpenRouter hoặc nghi ngờ từ lượt 502 ngày 08/12
    ("X1", "bổ sung: content=null, finish_reason=length", [M1], [lambda: empty(None, "length")]),
    ("X2", "bổ sung: lỗi nằm trong choices[0].error, content rỗng", [M1], [lambda: httpx.Response(200, json={
        "model": M1, "provider": "prov-A", "choices": [{
            "message": {"content": ""}, "finish_reason": "error",
            "error": {"code": 502, "message": "Provider disconnected mid-stream"}}]})]),
    ("X3", "bổ sung: choices[0].error nhưng content có một phần", [M1], [
        lambda: ok(content="partial " + CANARIES["ANSWER"], finish_reason="error",
                   error={"code": 502, "message": "Provider disconnected mid-stream"})]),
    ("X4", "bổ sung: JSON bị cắt giữa câu trả lời", [M1], [lambda: httpx.Response(
        200, content=('{"id":"gen-1","choices":[{"message":{"content":"' + CANARIES["ANSWER"]).encode())]),
    ("X5", "bổ sung: 403 moderation, metadata.flagged_input lặp lại một đoạn đầu vào", [M1], [
        lambda: httpx.Response(403, json={"error": {
            "code": 403, "message": "Input was flagged",
            "metadata": {"provider_name": "prov-A", "reasons": ["x"], "flagged_input": CANARIES["QUESTION"]}}})]),
]


def run(case_id, title, models, replies):
    queue, bodies = list(replies), []

    def handler(request):
        bodies.append(json.loads(request.content))
        reply = queue.pop(0)()
        if isinstance(reply, Exception):
            raise reply
        return reply

    openrouter.httpx.Client = lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw)
    buffer = io.StringIO()
    stream = logging.StreamHandler(buffer)
    stream.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    records = []

    class Keep(logging.Handler):
        def emit(self, record):
            records.append(record)

    keep = Keep()
    for handler_ in (stream, keep):
        openrouter.logger.addHandler(handler_)
    llm = openrouter.OpenRouterLanguageModel(api_key=CANARIES["KEY"], models=models)
    try:
        llm.generate(question=CANARIES["QUESTION"], context=CANARIES["CODE"])
        outcome = "trả kết quả"
    except Exception as exc:  # noqa: BLE001
        outcome = f"ném {type(exc).__name__}"
    finally:
        llm.close()
        for handler_ in (stream, keep):
            openrouter.logger.removeHandler(handler_)
        openrouter.httpx.Client = real_client

    full = buffer.getvalue()  # gồm cả traceback do exc_info=True
    leaked = [name for name, value in CANARIES.items() if value in full]
    lines = []
    for record in records:
        message = f"{record.levelname} {record.name}: {record.getMessage()}"
        for name, value in CANARIES.items():
            message = message.replace(value, f"<{name}>")
        lines.append(message)
    traces = sum(1 for record in records if record.exc_info)
    return {"id": case_id, "title": title, "outcome": outcome, "calls": len(bodies), "lines": lines,
            "tracebacks": traces, "leaked": leaked, "bodies": bodies}


def prompt_report(body):
    content = next(m["content"] for m in body["messages"] if m["role"] == "user")
    # câu hỏi và đoạn code giả không chứa dấu xuống dòng, nên mọi thứ đếm được đều do code RAG nối vào
    return content.count("\\n"), content.count("\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="mock_error_logs.txt")
    args = ap.parse_args()
    logging.getLogger("rag").setLevel(logging.INFO)
    logging.getLogger("rag").propagate = False

    results = [run(*case) for case in CASES]
    literal, real = prompt_report(results[0]["bodies"][0])
    out = [f"Prompt trong request body mock nhận được: {literal} chuỗi \\n nguyên văn (hai ký tự), "
           f"{real} ký tự xuống dòng thật.", ""]
    for r in results:
        out.append(f"## Ca {r['id']}: {r['title']}")
        out.append(f"# kết cục: {r['outcome']}; số lần gọi: {r['calls']}; dòng log có traceback: {r['tracebacks']}; "
                   f"canary lọt vào log: {', '.join(r['leaked']) or 'không'}")
        out.extend(r["lines"] or ["(không có dòng log nào)"])
        out.append("")
    text = "\n".join(out)
    with open(args.out, "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
