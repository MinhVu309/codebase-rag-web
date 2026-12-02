#!/usr/bin/env python3
"""LLM giả tương thích OpenAI chat-completions, chỉ dùng khi OpenRouter hết hạn mức ngày.

Nó đọc phần "Repository excerpts" RAG gửi sang, lấy mọi marker [n] ở đầu dòng và trả lời bằng đúng các marker đó.
Vì vậy: truy xuất, ngưỡng relevance, fallback, outcome là của RAG thật; còn nội dung câu trả lời và việc "chọn citation"
là giả (mọi đoạn đưa vào ngữ cảnh đều được cite). Không dùng kết quả này để đánh giá chất lượng câu trả lời.
Chạy: python3 stub_llm.py [cổng, mặc định 4011]
"""
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        text = "".join(m.get("content", "") for m in body.get("messages", []) if m.get("role") == "user")
        ctx = text.split("Question:")[0]
        refs = sorted({int(n) for n in re.findall(r"^\[(\d+)\]", ctx, re.M)})
        answer = "Câu trả lời mô phỏng (stub LLM), dựa trên các đoạn: " + " ".join(f"[{n}]" for n in refs) if refs else "stub"
        out = {"model": "stub-llm", "choices": [{"message": {"content": answer}}],
               "usage": {"prompt_tokens": len(text) // 4, "completion_tokens": 20}}
        raw = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 4011), H).serve_forever()
