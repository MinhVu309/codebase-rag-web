#!/usr/bin/env python3
"""RAG xử lý thế nào khi repo có file không phải Python hoặc file .py không đọc được. Không sửa repo RAG.

Chỉ thay MỘT bước: rag.indexing_pipeline.clone_repository được monkeypatch để copy một thư mục dựng sẵn thay vì clone
GitHub. Mỗi ca chạy hai lần:
  1. gọi thẳng run_indexing, để thấy exception thật;
  2. qua API trong cùng tiến trình (TestClient, POST /v1/indexes rồi GET), để thấy đúng thứ service trả và log.
Embedder, Qdrant, cache, registry là loại service dùng (theo .env của RAG), đặt trong thư mục tạm mới. RAG_API_KEY
được ghi đè bằng giá trị giả cho tiến trình này. Index id trong file kết quả được thay bằng idx_REDACTED.

    RAG_DIR=... <RAG_DIR>/.venv/bin/python nonpy_probe.py --out probe_results.json [--work DIR] [--fixtures DIR]
"""
import argparse
import io
import json
import logging
import os
import re
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

OK = b"def add(a, b):\n    \"\"\"Add two numbers.\"\"\"\n    return a + b\n"
BIG = b"def big():\n    return 1\n" + b"# padding padding padding padding padding\n" * 7000  # > 256 KB
NOTEBOOK = json.dumps({"cells": [{"cell_type": "code", "source": ["print(1)"], "metadata": {}, "outputs": [],
                                  "execution_count": None}], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}).encode()

# mã ca -> (mô tả, {đường dẫn: nội dung})
CASES = {
    "N1": ("chỉ có .js, .ts, package.json", {"index.js": b"module.exports = 1\n", "src/app.ts": b"export const a = 1\n",
                                            "package.json": b"{\"name\": \"x\"}\n"}),
    "N2": ("chỉ có .md, .yaml, Dockerfile, .sql", {"README.md": b"# Demo\n", "config.yaml": b"a: 1\n",
                                                   "Dockerfile": b"FROM alpine\n", "schema.sql": b"CREATE TABLE t(a int);\n"}),
    "N3": ("chỉ có .ipynb và .pyi", {"analysis.ipynb": NOTEBOOK, "types.pyi": b"def f(a: int) -> int: ...\n"}),
    "N4": ("có .py nhưng mọi file > 256 KB", {"big_one.py": BIG, "pkg/big_two.py": BIG, "README.md": b"# Big\n"}),
    "N5a": ("chỉ có .py rỗng", {"__init__.py": b"", "pkg/__init__.py": b""}),
    "N5b": ("chỉ có .py gồm comment hoặc docstring", {"comment.py": b"# only a comment\n", "doc.py": b"\"\"\"Only a docstring.\"\"\"\n"}),
    "N6": ("1 .py hợp lệ + 1 .py cú pháp Python 2", {"ok.py": OK, "legacy.py": b"print \"x\"\n"}),
    "N7": ("1 .py hợp lệ + 1 .py latin-1 không khai báo coding", {"ok.py": OK, "latin.py": "name = 'café'\n".encode("latin-1")}),
    "N8": ("1 .py hợp lệ + 1 .py có byte null", {"ok.py": OK, "nul.py": b"x = 1\x00\ny = 2\n"}),
    "N9": ("hỗn hợp hợp lệ, có file nhạy cảm", {
        "app/main.py": OK, "app/service.py": b"class Service:\n    def run(self):\n        return 1\n",
        "app/config.py": b"DEBUG = False\n",
        "tests/test_main.py": OK, "docs/conf.py": b"project = 'x'\n", "examples/demo.py": OK,
        "README.md": b"# Demo\n", "config.yaml": b"a: 1\n", "Dockerfile": b"FROM alpine\n",
        "web/app.js": b"console.log(1)\n", "db/schema.sql": b"CREATE TABLE t(a int);\n",
        ".env.example": b"TOKEN=PROBE_CANARY_ENVEXAMPLE\n", ".env": b"TOKEN=PROBE_CANARY_DOTENV\n",
        "secrets.yaml": b"token: PROBE_CANARY_SECRETS\n", "id_rsa": b"PROBE_CANARY_IDRSA\n"}),
    "N10": (".py có BOM UTF-8 và .py dùng CRLF", {"bom.py": b"\xef\xbb\xbf" + OK, "crlf.py": OK.replace(b"\n", b"\r\n")}),
    # Ca bổ sung, gợi ra từ việc đọc code
    "X1": ("bổ sung: mọi .py nằm trong tests/, docs/, examples/", {"tests/test_a.py": OK, "docs/conf.py": OK, "examples/demo.py": OK}),
    "X2": ("bổ sung: 1 .py hợp lệ + 1 .py latin-1 CÓ khai báo coding",
           {"ok.py": OK, "latin_declared.py": "# -*- coding: latin-1 -*-\nname = 'café'\n".encode("latin-1")}),
}


def redact(text, work):
    text = text.replace(str(work), "<WORK>")
    text = re.sub(r"/(private/)?(var/folders|tmp)/[^\s'\":]*?rag-index-[^/\s'\":]+", "<CLONE_TMP>", text)
    return re.sub(r"idx_(?!probe|REDACTED)[0-9a-f]{6,}", "idx_REDACTED", text)


class Capture(logging.Handler):
    def __init__(self):
        super().__init__(logging.INFO)
        self.lines = []
        self.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))

    def emit(self, record):
        line = self.format(record)
        if "http://testserver" not in line:  # dòng của chính TestClient, không phải của service
            self.lines.append(line)

    def take(self):
        lines, self.lines = self.lines, []
        return lines


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def index_facts(index_root):
    manifest = read_json(index_root / "manifest.json")
    chunks_path = index_root / "chunks.jsonl"
    chunks = [json.loads(x) for x in chunks_path.read_text(encoding="utf-8").splitlines()] if chunks_path.exists() else []
    stored = ""
    if index_root.exists():
        stored = "".join(p.read_bytes().decode("utf-8", "replace") for p in index_root.rglob("*")
                         if p.is_file() and p.suffix != ".sqlite3")
    return {
        "manifest_skipped": manifest["stats"]["skipped"] if manifest else None,
        "manifest_files": [f["path"] for f in manifest["files"]] if manifest else None,
        "chunk_files": sorted({c["file_path"] for c in chunks}),
        "chunk_count_on_disk": len(chunks),
        "chunk_first_chars": {c["file_path"]: repr(c["text"][:12]) for c in chunks},
        "canaries_in_index_dir": sorted(set(re.findall(r"PROBE_CANARY_[A-Z]+", stored))),
    }


def classify(files):
    """Lý do từng file bị bỏ, dùng đúng hàm và hằng số của rag/ingestion/filters.py."""
    from rag.ingestion import filters
    out = {}
    for path, data in files.items():
        parts = Path(path).parts
        if any(p in filters.EXCLUDED_DIRS for p in parts[:-1]):
            out[path] = "excluded_dir (không được đếm trong skipped)"
        elif filters.is_sensitive_name(parts[-1]):
            out[path] = "sensitive_name"
        elif Path(path).suffix.lower() != ".py":
            out[path] = "extension"
        elif len(data) > 256 * 1024:
            out[path] = "file_too_large"
        else:
            out[path] = "vào index"
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="probe_results.json")
    ap.add_argument("--work", help="thư mục làm việc (mặc định: thư mục tạm mới)")
    ap.add_argument("--fixtures", help="ghi các repo dựng sẵn vào đây thay vì trong thư mục làm việc")
    args = ap.parse_args()
    out_path = Path(args.out).resolve()
    work = Path(args.work or tempfile.mkdtemp(prefix="nonpy-probe-")).resolve()
    work.mkdir(parents=True, exist_ok=True)
    fixtures = Path(args.fixtures).resolve() if args.fixtures else work / "fixtures"
    for case, (_, files) in CASES.items():
        for relative, data in files.items():
            target = fixtures / case / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)

    service = work / "service"
    os.environ.update(
        QDRANT_PATH=str(service / "qdrant"), EMBEDDING_CACHE_PATH=str(service / "embedding_cache.sqlite"),
        INDEX_STORAGE_PATH=str(service / "indexes"), INDEX_REGISTRY_PATH=str(service / "index_registry.sqlite"),
        RAG_API_KEY="probe-local-key")
    rag_dir = os.environ["RAG_DIR"]
    os.chdir(rag_dir)
    sys.path.insert(0, rag_dir)

    capture = Capture()
    logging.getLogger().addHandler(capture)
    logging.getLogger().setLevel(logging.INFO)
    logging.getLogger("rag").setLevel(logging.INFO)

    from fastapi.testclient import TestClient

    from api.main import create_app
    from rag import indexing_pipeline
    from rag.config import get_settings
    from rag.embeddings.cache import CachedEmbedder, SQLiteEmbeddingCache
    from rag.embeddings.factory import build_embedder
    from rag.parsing.chunking import CHUNKER_VERSION
    from rag.vectorstore.qdrant_store import QdrantVectorStore

    def fake_clone(repo_url, destination, timeout=120, ref=None):
        case = repo_url.rsplit("/", 1)[-1]
        shutil.copytree(fixtures / case, destination)
        return "0" * 40

    indexing_pipeline.clone_repository = fake_clone
    settings = get_settings()
    direct = work / "direct"
    direct.mkdir(parents=True, exist_ok=True)
    cache = SQLiteEmbeddingCache(direct / "embedding_cache.sqlite", chunker_version=CHUNKER_VERSION, header_enabled=False)
    embedder = CachedEmbedder(build_embedder(settings), cache)
    store = QdrantVectorStore(path=direct / "qdrant")

    results = {}
    for case, (title, files) in CASES.items():
        state, history = {}, []

        def update_status(**values):
            state.update(values)
            if "status" in values:
                history.append(values["status"])

        index_root = direct / "indexes" / f"idx_probe_{case}"
        capture.take()
        raised = None
        try:
            indexing_pipeline.run_indexing(
                index_id=f"idx_probe_{case}", repo_url=f"https://github.com/probe/{case}", ref=None,
                index_root=index_root, embedder=embedder, store=store, update_status=update_status,
                cancelled=threading.Event())
        except Exception as exc:  # noqa: BLE001
            cause = exc.__cause__
            raised = {"class": type(exc).__name__, "message": redact(str(exc), work)[:300],
                      "cause": f"{type(cause).__name__}: {redact(str(cause), work)[:200]}" if cause else None}
        results[case] = {
            "title": title, "files": classify(files),
            "direct": {**{k: state.get(k) for k in ("status", "stage", "error_code", "error_message", "files", "chunks")},
                       "status_history": history, "exception": raised, "log": [redact(x, work) for x in capture.take()],
                       **index_facts(index_root)},
        }
    store.close()
    cache.close()

    headers = {"X-API-Key": "probe-local-key"}
    app = create_app(settings=settings)
    with TestClient(app) as client:
        for case, (_, files) in CASES.items():
            capture.take()
            created = client.post("/v1/indexes", headers=headers, json={"repo_url": f"https://github.com/probe/{case}"})
            index_id = created.json()["index_id"]
            body = {}
            for _ in range(240):
                body = client.get(f"/v1/indexes/{index_id}", headers=headers).json()
                if body["status"] in ("ready", "failed"):
                    break
                time.sleep(0.25)
            app.state.futures[index_id].result(timeout=60)
            log = [redact(x, work) for x in capture.take()]
            viewer = {}
            for relative in files:
                response = client.get(f"/v1/indexes/{index_id}/files", headers=headers, params={"path": relative})
                data = response.json()
                viewer[relative] = ({"http": 200, "first_chars": repr(data["content"][:12]), "language": data["language"]}
                                    if response.status_code == 200 else
                                    {"http": response.status_code, "code": (data.get("error") or data).get("code")})
            results[case]["service"] = {"create_http": created.status_code,
                                        "index": json.loads(redact(json.dumps(body, ensure_ascii=False), work)),
                                        "log_during_indexing": log, "file_viewer": viewer}

    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for case, r in results.items():
        d, s = r["direct"], r["service"]
        exc = d["exception"]
        print(f"{case:4} {d['status']:6} stage={d['stage']} code={d['error_code']} files={d['files']} chunks={d['chunks']} "
              f"skipped={d['manifest_skipped']} exc={exc['class'] + ': ' + exc['message'][:90] if exc else None} | "
              f"service={s['index']['status']} log_lines={len(s['log_during_indexing'])}")
    print("work dir:", work)


if __name__ == "__main__":
    main()
