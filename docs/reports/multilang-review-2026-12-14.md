# Review handoff "Multi-language Repository Indexing" (Web Team)

Ngày: 2026-12-14
Phạm vi: nhánh `docs/multilang-review-1214` (từ `main` `083c6ab`). Chỉ đọc code và đối chiếu contract, chưa sửa code Web, chưa chạy E2E đa ngôn ngữ.
Đối chiếu: Web `main` `083c6ab` · RAG `main` `7533b89` (PR #30, contract 0.4.0, yaml sha256 `10170608824042a51f8b82c1bea33f73c28baa39f7bd50659ee0f017c385f234`) · handoff Notion "Web Team Handoff — Multi-language Repository Indexing" (bản 14/12).

## Tóm tắt

- Web đã nhận handoff. Contract RAG giờ là **0.4.0**; Web vẫn pin **0.3.0** (`5f397fa8…`), đó là lý do bên Web còn ghi v0.3. Web sẽ pin lại 0.4.0 trong đợt này.
- So với bản Web đang pin, 0.4.0 chỉ **thêm** field tùy chọn (thống kê theo ngôn ngữ, `parse_failures`, `failure_samples`, mã `PARSER_ERROR`) và làm rõ luật Focus, citation, path. Status vẫn 6 giá trị cũ → Web hiện tại **không vỡ**, hỏi một repo và nhiều repo vẫn chạy.
- Thiếu ở Web: Backend chưa đọc thống kê mới nên index "thiếu một phần" (`ready` + `parse_failures > 0`) hiện như ready bình thường; Frontend chưa có UI đa ngôn ngữ và chưa có UI chat nhiều repo.
- Test case: D40 có 5 ca Pass (01, 03, 04, 06, 08), D40-02 Fail do RAG (không fallback khi LLM trả `[[NO_EVIDENCE]]`), D40-05 và D40-07 cần chạy bổ sung. Đa ngôn ngữ: 3 ca Covered (ML-01, ML-09, ML-10), 7 ca Needs update.
- Ước lượng: Backend khoảng 1–1,5 ngày, Frontend khoảng 37 giờ (Phi Anh xác nhận lại), E2E 1,5–2 ngày. Danh sách việc Frontend: `docs/reports/multilang-frontend-tasks-2026-12-14.md`.

## Contract 0.4.0 so với Web

Những gì 0.4.0 làm rõ so với bản trước trên RAG `main` (`fa59475`): Focus được coi là đủ khi có ít nhất 1 chunk qua ngưỡng relevance 0.45 (trước ghi "≥2 chunk"); khi reranker chỉ có `rerank_score` thì không so với 0.45; Citation và MultiCitation **không có** `language`, Web lấy từ `GET /v1/indexes/{id}/files`; `failure_samples[].path` là dữ liệu không tin cậy, Web phải làm sạch trước khi hiện; RAG chỉ echo `X-Request-ID`, không cam kết ghi log. README RAG ghi đa ngôn ngữ (Python, JavaScript, TypeScript/TSX, Java, C#) là "implemented/experimental".

RAG đã index được JS/TS/Java/C# và tách lỗi parse theo từng file. Contract chỉ **thêm** field tùy chọn nên Web không vỡ, nhưng hiện Web không thấy được index thiếu một phần. Bảng dưới đối chiếu nội dung contract RAG hiện tại với Web đang pin (`5f397fa8…`, 0.3.0). Bản 0.4.0 ở `7533b89` giữ nguyên các field này.

| Nhóm dữ liệu | RAG main | Web hiện tại | Cần đổi DTO/proxy? |
| --- | --- | --- | --- |
| Trạng thái index | Vẫn 6 giá trị cũ; không có `partial`/`warnings`. Index thiếu một phần = `ready` + `stats.parse_failures > 0` | Đọc đúng 6 giá trị | Không đổi enum. Cần đọc `parse_failures` để hiện cảnh báo |
| Thống kê | `stats` thêm `files_by_language`, `chunked_files_by_language`, `chunks_by_language`, `parse_failures`, `failed_by_language`, `failure_samples[{path, language, code}]` (tối đa 20) | Chỉ lưu `files`, `chunks`; field mới bị bỏ qua, không lỗi | Có: thêm vào `StatsDto`, cột Stats, `RepositoryDto` |
| Mã lỗi | Thêm `PARSER_ERROR` (mọi file parse lỗi). Không có file hỗ trợ → `INVALID_REPO` | Lưu mã thô; FE chưa có thông báo cho `PARSER_ERROR` | FE thêm thông báo; Backend thêm hằng số |
| `language` ở /files | Có: `python`, `javascript`, `typescript`, `tsx`, `java`, `c_sharp` | Đã truyền thẳng, nullable | Không |
| `language` ở chunk/citation | Không có ở cả `/v1/query` và `/v1/query/multi` | Không có | Chỉ đổi nếu RAG thêm |
| Citation snapshot | Multi trả `repository_id`, `commit_sha`; single không có `commit_sha` | Web tự gắn `commitSha` của repo | Không |
| Ví dụ 503 multi | Outcome có đủ `index_id`, `evidence_count`, `latency_ms` | Đã đọc được | Không |

## Tác động tới Web (WEB-ML-01..05)

Web Backend (Vũ):
- Pin `contracts/openapi.yaml` 0.4.0, cập nhật `contracts/README.md` và test contract.
- `StatsDto` + `RagIndexStatus` đọc thêm `files_by_language`, `chunked_files_by_language`, `chunks_by_language`, `parse_failures`, `failed_by_language`, `failure_samples`. Lưu vào cột `Stats` (jsonb, không cần migration).
- `RepositoryDto` thêm `languages[]`, `parseFailures`, `failureSamples[]` (path đã làm sạch: tương đối, bỏ `..`/ổ đĩa/ký tự điều khiển, tối đa 20 mẫu), `partial` (ready và `parseFailures > 0`). Field cũ giữ nguyên.
- Hằng `PARSER_ERROR`. Không đổi enum status, không đổi luồng polling.
- `GET /api/config` cho Frontend biết đang bật chế độ nhiều repo (`RAG_QUERY_API=multi`), số repo tối đa trong Scope, danh sách ngôn ngữ.
- Không cần đổi: `language` ở API đọc file (đã có, nullable), citation (contract không có `language`), DTO nhiều repo, không lộ `index_id`.

Frontend (Phi Anh), chi tiết ở file danh sách việc:
- Repository/Indexing UI: khối ngôn ngữ + số file, badge "Index một phần" kèm danh sách file lỗi, thông báo riêng cho `PARSER_ERROR` và `INVALID_REPO`.
- Code Viewer: tô màu theo `language` từ API đọc file (`c_sharp` → C#, null → plain text), không dùng `dangerouslySetInnerHTML`; ô Language hiện đang đoán theo đuôi file.
- Citation: nhãn "phiên bản cũ" khi file không đọc được; mở Explorer phải truyền đúng repository; Explorer gửi `start ≤ 0` khi dòng trích dẫn 2–10 (đọc code, chưa chạy thử).
- Chat nhiều repo: chưa có UI; tạo hội thoại không gửi `initialRepositoryId` nên ở chế độ multi Backend trả 400.

## Trạng thái test case

Các ca D40 đã chạy E2E thật nhiều lần (29/11, 07/12, 08/12, 09/12); phần Web đúng ở mọi ca, các ca Fail đều do RAG. RAG đã hỗ trợ đa ngôn ngữ; các ca ML phần lớn Needs update vì Web chưa đọc field mới và Frontend chưa có UI.

### Đa ngôn ngữ (ML-01..10)

| Case | Trạng thái | Bằng chứng / ghi chú |
| --- | --- | --- |
| ML-01 Python-only không regression | Covered | 769 test backend pass trên `083c6ab`; E2E SJS + fixture D40 tới 09/12. Cần chạy lại trên RAG `7533b89` (test folder nay cũng được index) |
| ML-02 JS/TS-only | Needs update | RAG main đã index JS/TS. Backend chạy được qua API (language từ /files). UI chưa có stats/highlight; thiếu fixture |
| ML-03 Mixed-language | Needs update | Backend chưa đọc `files_by_language`; UI badge/counts chưa có; thiếu fixture |
| ML-04 Partial parse failure | Needs update | RAG: `ready` + `parse_failures > 0`. Web hiện hiện ready bình thường, không cảnh báo. Có fixture file .py hỏng (sinh bằng `nonpy_probe.py`) |
| ML-05 Mọi file đều lỗi | Needs update | RAG trả `failed` + `PARSER_ERROR`; Web hiện failed nhưng FE chưa có thông báo cho mã này |
| ML-06 Không có file hỗ trợ | Needs update | RAG trả `INVALID_REPO`, phân biệt với `PARSER_ERROR`. FE gộp chung thông báo với INVALID_REQUEST |
| ML-07 language null/unknown | Needs update | Backend: Covered (nullable, có test). FE: ô Language lấy theo đuôi file thay vì API |
| ML-08 Citation navigation | Needs update | Python: 5/5 citation đúng (E2E 29/11). Chưa mở file theo commit của citation; thiếu nhãn phiên bản cũ; nút mở explorer từ citation không truyền repo |
| ML-09 Security | Covered | Không có `index_id` trong 53 response đã lưu; markdown qua `rehype-sanitize`; code render dạng text; `.env`/`secrets.yaml`/`id_rsa` không bị index (09/12). Kiểm lại khi thêm highlighter |
| ML-10 Backward compatibility | Covered | Field mới của RAG main đều tùy chọn, Web bỏ qua an toàn; enum status không đổi. Có test: status lạ → `InvalidResponse`, enum multi lạ giữ nguyên |

### D40 multi-index E2E (D40-01..08)

| Case | Trạng thái | Bằng chứng / ghi chú |
| --- | --- | --- |
| D40-01 Focus A tìm A trước | Covered — Pass | S01/S02, F02/F03 (29/11, 07–09/12) |
| D40-02 Focus A không có evidence → fallback sang B | Blocked (RAG) | F05 Fail mọi lần: RAG coi Focus đủ, không fallback khi LLM từ chối; F05b Fail. Chờ RAG fallback theo `[[NO_EVIDENCE]]` |
| D40-03 Câu cần A và B, provenance đúng | Covered — Pass | R11, F04, R02 (citation đúng repo/displayName) |
| D40-04 Repo C ngoài Scope không bị truy vấn | Covered — Pass | F11: Focus ngoài Scope trả 400, log RAG không có request mới; S03. Repo C hiện là repo của project khác, có thể tạo fixture C riêng nếu RAG muốn |
| D40-05 Một repo unavailable | Needs update | R09 (cả hai mất index → 503) và S07 Pass. Chưa chạy ca chỉ một trong hai repo unavailable trên RAG thật |
| D40-06 History/snapshot sau remove/delete | Covered — Pass | R06/R07/H2: JSON lịch sử giống từng byte; file của repo đã xoá 404, snippet còn |
| D40-07 Timeout RAG 60s → Web 65s → FE 75s | Needs update | Web 65s, FE chat 75s đã cấu hình; Q04 timeout 504 Pass (ép 1s). Chưa đo cả chuỗi thật; FE 75s chưa kiểm; RAG còn giới hạn 15s mỗi index |
| D40-08 Log redacted, không lộ secret/index\_id | Covered — Pass | Grep 53 response: 0 index\_id; mẫu log 07–09/12 đã che id, băm câu hỏi/câu trả lời |

## Môi trường, fixture, tài khoản test và bằng chứng

Môi trường local đã chạy E2E được ở mức API; chưa chạy được E2E trên browser cho D40 vì Frontend chưa có UI nhiều repository. Thiếu fixture JS/TS và mixed-language.

| Mục | Trạng thái | Chi tiết / còn thiếu |
| --- | --- | --- |
| Web Backend + Frontend | Sẵn sàng (local) | `main` `083c6ab`, Docker Compose trên máy Vũ: API cổng 8080, frontend chạy Vite. Không có staging. Chế độ nhiều repo bật bằng `RAG_QUERY_API=multi` |
| UI cho D40 | Thiếu | FE chưa có Scope manager, Focus selector, sources/badge trạng thái → D40 chỉ kiểm được qua API (script `docs/reports/e2e-d40/run_e2e_d40.py`) |
| RAG | Cần Giang chốt | Chạy local trên máy Vũ (cổng 8001). Cần Giang báo commit SHA sẽ pin. Secret chỉ ở `.env` hai bên; OpenRouter key từng lộ qua chat, nên đổi trước đợt E2E |
| Fixture D40 Repo A/B | Sẵn sàng | Hai repo GitHub độc lập: `MinhVu309/d40-orders-api` (`187686f`), `MinhVu309/d40-orders-client` (`8f4c812`). Repo thật: `MinhVu309/Smart-Journaling-System` (`fda682b`) |
| Fixture Repo C | Tùy chọn | Đang dùng repo thuộc project khác; tạo repo C riêng nếu RAG yêu cầu |
| Fixture lỗi parse / encoding | Có script | `nonpy_probe.py` (nhánh `docs/e2e-nonpy-1209`) tự sinh các ca: file .py hỏng, latin-1, repo không có file hỗ trợ. Có thể đưa thành repo GitHub riêng nếu cần SHA cố định |
| Fixture JS/TS-only, mixed | Thiếu | Cần tạo 2 repo mới có đáp án ghi trước (ai tạo: cần thống nhất với Giang) |
| Re-import / re-index | Có giới hạn | 5 lần import / 10 phút / người, 1 import song song; đổi embedding thì phải index lại toàn bộ |
| Tài khoản test | Có, chưa có quy trình reset | Tạo qua API đăng ký; DB local còn 1 tài khoản test và dữ liệu thử cũ. Reset hiện là xoá project hoặc volume Postgres; nên viết thành bước cố định |
| Correlation ID | Sẵn sàng | `X-Request-ID` được tạo/đọc ở Web, trả về browser, ghi vào log scope và gửi sang RAG |
| Searched indexes / outcomes | Sẵn sàng | Browser thấy `sources` theo `repositoryId` (không có index\_id); index thật xem ở log RAG phía server |
| Screenshot / browser trace | Thủ công | Không có Playwright/Cypress; chụp tay hoặc qua trình duyệt |
| Timeout | Đã cấu hình | RAG `LLM_TIMEOUT_MS=60000`, 15s mỗi index; Web `RAG_QUERY_TIMEOUT_SECONDS=65`, status 5s, request khác 10s; FE chat 75s, các call khác 60s |

## Blocker, owner, effort

### Blocker

| Blocker | Ảnh hưởng | Owner |
| --- | --- | --- |
| Contract đa ngôn ngữ chưa được duyệt: field stats mới chưa nâng version (vẫn ghi 0.3.0), chưa chốt đa ngôn ngữ là chính thức | Web chưa được sửa DTO/UI | Giang (+ Vũ duyệt phía Web) |
| Không fallback khi LLM từ chối trên Focus | D40-02 vẫn Fail | Giang |
| FE chưa có UI nhiều repository; tạo hội thoại ở chế độ multi bị 400 | D40 chỉ kiểm được qua API | Phi Anh |
| Chưa có fixture JS/TS-only, mixed và bộ câu hỏi có đáp án | Chặn ML-02, ML-03 | Cần thống nhất (đề xuất: Giang cung cấp nội dung, Vũ tạo repo) |
| RAG không log `X-Request-ID` | Khó ghép log Web↔RAG, chỉ ghép theo thời gian | Giang |

| Việc | Owner | Phụ thuộc | Effort |
| --- | --- | --- | --- |
| Pin 0.4.0, thống kê ngôn ngữ, index thiếu một phần, `PARSER_ERROR`, `GET /api/config`, test | Vũ | Không | 1–1,5 ngày |
| UI đa ngôn ngữ | Phi Anh | Field Backend mới (khai báo optional để làm trước) | khoảng 12 giờ |
| UI chat nhiều repo | Phi Anh | `GET /api/config` | khoảng 18,5 giờ |
| Lỗi Frontend nhỏ (citation, Explorer, polling, thông báo) | Phi Anh | Không | khoảng 7 giờ |
| Repo mẫu JS/TS-only và mixed kèm câu hỏi có đáp án | Giang (nội dung), Vũ (tạo repo) | Không | 0,5–1 ngày |
| Fallback khi LLM trả `[[NO_EVIDENCE]]` trên Focus | Giang | Không | Giang ước lượng |
| E2E đa ngôn ngữ + chạy lại D40 trên SHA mới, báo cáo | Vũ | Các việc trên | 1,5–2 ngày |

## Đề xuất cho RAG

- Fallback khi Focus có chunk qua ngưỡng nhưng LLM trả `[[NO_EVIDENCE]]` mà Scope còn repo `not_searched`. Chỉ cách này sửa được D40-02 (F05).
- `/v1/query/multi` coi câu trả lời bị cắt do hết token là no-evidence như `/v1/query` (hiện chỉ single có).
- Log `X-Request-ID` ở RAG để ghép log hai bên khi E2E.
- Xác nhận pin `7533b89` cho đợt E2E này.
