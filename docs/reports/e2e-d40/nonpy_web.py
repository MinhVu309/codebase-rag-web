#!/usr/bin/env python3
"""Import qua Web một repo không có .py và một repo hỗn hợp, hỏi về file không phải .py, ghi log RAG và Web theo từng đoạn.

Dùng lại web(), rag_direct(), psql() của run_e2e_d40.py. Cần: Web ở localhost:8080 (RAG_QUERY_API=multi) trỏ tới RAG ở
RAG_URL; RAG_LOG là file stdout/stderr của RAG. Đáp án trong QUESTIONS được ghi từ mã nguồn Smart-Journaling-System
(commit fda682b) TRƯỚC khi hỏi. --out phải là thư mục chưa tồn tại. Mật khẩu của tài khoản test ghi vào --creds.

    RAG_URL=http://127.0.0.1:8002 RAG_LOG=... python3 nonpy_web.py --out DIR --creds FILE
"""
import argparse
import datetime
import json
import os
import pathlib
import secrets
import time
import urllib.parse

import run_e2e_d40 as e

JS_URL = "https://github.com/sindresorhus/is-plain-obj"
SJS_URL = "https://github.com/MinhVu309/Smart-Journaling-System"

# (mã, câu hỏi, các đoạn đúng (file, dòng đầu, dòng cuối), ý chính phải có)
QUESTIONS = [
    ("q1-requirements", "Backend chạy cần cài những thư viện nào và phiên bản nào?",
     [("backend/requirements.txt", 1, 16)],
     "fastapi>=0.115.0, uvicorn[standard]>=0.30.6, sqlalchemy>=2.0.35, alembic>=1.13.3, python-dotenv>=1.0.1, "
     "psycopg2-binary>=2.9.9, pydantic[email]>=2.10.0, pydantic-settings>=2.6.0, python-jose[cryptography]==3.3.0, "
     "bcrypt>=4.2.0, python-multipart==0.0.12, httpx>=0.27.0"),
    ("q2-readme-run", "Hướng dẫn cài đặt và chạy dự án trong README gồm những bước nào?",
     [("README.md", 106, 177)],
     "1) docker-compose up -d cho PostgreSQL; 2) backend: venv, pip install, tạo backend/.env, alembic upgrade head, "
     "uvicorn app.main:app; 3) Module AI: venv, pip install, uvicorn api.main:app --port 8001; 4) client: npm install, npm start"),
    ("q3-compose", "Trong docker-compose, PostgreSQL dùng image nào, tên database là gì và mở cổng nào?",
     [("docker-compose.yml", 1, 16)], "postgres:16-alpine, database nhatki, cổng 5432:5432, container nhatki_db"),
    ("q4-frontend-401", "Frontend dùng thư viện gì để gọi API, token đăng nhập lưu ở đâu và xử lý thế nào khi gặp lỗi 401?",
     [("client/src/api/client.js", 1, 24), ("client/src/context/AuthContext.jsx", 8, 35), ("README.md", 63, 67)],
     "axios; localStorage khoá nhatki_token; gặp 401 và không ở /login thì xoá token và chuyển về /login"),
    ("q5-env-example", "File .env.example của backend khai báo những biến môi trường nào, DATABASE_URL mẫu là gì?",
     [("backend/.env.example", 1, 8)],
     "DATABASE_URL=sqlite:///./nhatki.db (có chú thích dạng PostgreSQL), SECRET_KEY, ALGORITHM=HS256, ACCESS_TOKEN_EXPIRE_MINUTES=1440"),
    ("q6-model-files", "Trước khi chạy Module AI cần đặt những file model nào vào Module/Model và mỗi file nặng khoảng bao nhiêu?",
     [("README.md", 93, 102)],
     "best_multitask_model.pth (~517MB), best_mental_health_multilabel.pth (~516MB), label_names.pkl, emotion_thresholds.json"),
]
VIEWER_FILES = ["README.md", "backend/requirements.txt", "docker-compose.yml", "client/src/api/client.js",
                "backend/.env.example", "backend/app/config.py"]


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def logs_since(label, offset, since):
    time.sleep(2)
    text = pathlib.Path(os.environ["RAG_LOG"]).read_text(errors="replace")[offset:]
    (e.OUT / f"rag_{label}.log").write_text(text)
    web = e.sh(f"docker compose logs api --no-color -t --since {since} --until {now()}").stdout
    (e.OUT / f"web_{label}.log").write_text(web)


def mark():
    return len(pathlib.Path(os.environ["RAG_LOG"]).read_text(errors="replace")), now()


def import_and_watch(project, url, label):
    s, js, _ = e.web(f"{label}_import", "POST", f"/api/projects/{project}/repositories", {"repoUrl": url})
    if s != 202:
        return None
    repo, timeline, last, started = js["id"], [], None, time.time()
    while time.time() - started < 420:
        _, r, _ = e.web("poll", "GET", f"/api/repositories/{repo}", record=False)
        key = tuple((r or {}).get(k) for k in ("status", "stage", "errorCode", "filesDone", "totalFiles"))
        if key != last:
            timeline.append({"t": round(time.time() - started, 1), "status": key[0], "stage": key[1], "errorCode": key[2],
                             "filesDone": key[3], "totalFiles": key[4]})
            last = key
        if key[0] in ("ready", "failed"):
            break
        time.sleep(0.5)
    e.save("web", f"{label}_timeline", timeline)
    e.web(f"{label}_repository_final", "GET", f"/api/repositories/{repo}")
    e.web(f"{label}_project", "GET", f"/api/projects/{project}")
    index_id = e.psql(f"select index_id from repositories where id = '{repo}'")[0][0]
    e.rag_direct(f"{label}_rag_index", f"/v1/indexes/{index_id}", None, method="GET")
    return repo


def view(label, repo, path):
    query = urllib.parse.urlencode({"path": path, "start": 1, "end": 5})
    e.web(f"{label}_view_{path.replace('/', '_')}", "GET", f"/api/repositories/{repo}/files?{query}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--creds", required=True)
    args = ap.parse_args()
    e.OUT = pathlib.Path(args.out).resolve()
    e.OUT.mkdir(parents=True, exist_ok=False)

    email, password = f"nonpy-{secrets.token_hex(4)}@example.test", secrets.token_urlsafe(16)
    s, _, _ = e.web("register", "POST", "/api/auth/register", {"email": email, "password": password}, record=False)
    assert s in (200, 201), f"đăng ký thất bại: {s}"
    with open(os.open(args.creds, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.write(f"{email}\n{password}\n")

    # 1. Repo không có .py
    _, project, _ = e.web("js_project", "POST", "/api/projects", {"name": "nonpy-js"})
    offset, since = mark()
    repo = import_and_watch(project["id"], JS_URL, "js")
    if repo:
        view("js", repo, "index.js")
        e.web("js_create_conversation", "POST", f"/api/projects/{project['id']}/conversations", {"initialRepositoryId": repo})
    logs_since("js", offset, since)

    # 2. Repo hỗn hợp
    _, project, _ = e.web("sjs_project", "POST", "/api/projects", {"name": "nonpy-sjs"})
    offset, since = mark()
    repo = import_and_watch(project["id"], SJS_URL, "sjs")
    logs_since("sjs_import", offset, since)
    offset, since = mark()
    rows = []
    for qid, question, expected, points in QUESTIONS:
        # mỗi câu một hội thoại để lịch sử không ảnh hưởng câu sau
        _, conv, _ = e.web(f"sjs_{qid}_conversation", "POST", f"/api/projects/{project['id']}/conversations",
                           {"initialRepositoryId": repo})
        s, res, ms = e.ask(f"sjs_{qid}", conv["id"], question)
        d = e.digest(res if s in (200, 201) else None)
        cited = [f"{c['file']}:{c['start']}-{c['end']}" for c in d["citations"]]
        rows.append({"id": qid, "question": question, "expected": expected, "points": points, "http": s, "ms": ms,
                     "answerStatus": d["answerStatus"], "errorCode": d["errorCode"], "cited": cited,
                     "cited_expected_file": any(e.overlaps(c, expected) for c in d["citations"])})
        print(qid, s, d["answerStatus"], cited)
    logs_since("sjs_questions", offset, since)
    offset, since = mark()
    for path in VIEWER_FILES:
        view("sjs", repo, path)
    logs_since("sjs_viewer", offset, since)
    (e.OUT / "questions.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
