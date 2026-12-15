# Review bản sửa fallback Focus → Scope khi LLM trả NO_EVIDENCE (RAG PR #31)

Ngày: 15/12/2026. Người review: Web Backend.
PR: https://github.com/CALLMEKANEKI/codebase-rag-service/pull/31 (`fix/f05-focus-generation-fallback`).
Base `main` `7533b89` (contract 0.4.0). Head lúc review: `04f7f12` (sau `d9f4cc9` có thêm 6 commit format và sửa xuống dòng trong prompt).
Thay đổi: `rag/generation/multi_query.py` (+72), `tests/test_multi_query.py` (+75).

## Kết luận ngắn

Bản sửa giải quyết đúng ca F05 dạng "Focus có đoạn qua cổng nhưng LLM từ chối": giờ RAG tìm thêm một lần trong các repository còn lại của Scope và hỏi LLM lại. Giới hạn Scope giữ đúng. Request/response không đổi hình dạng.

Cần sửa trước khi merge: giá trị `fallback_reason` mới không có trong contract 0.4.0, và lỗi ở lượt LLM thứ hai làm hỏng cả lượt hỏi (502/504) trong khi trước đây trả 200 `no_evidence`. Lỗi `relevance_score = None` khi rerank OpenRouter thành công vẫn còn nguyên: PR không đụng tới, nên các ca Focus có đoạn sai mà LLM vẫn trả lời (R03/VAT) vẫn sai.

## Trạng thái CI

Lúc 18:40 (giờ VN) ngày 15/12: PR đã chuyển khỏi Draft, mergeable `clean`. 8/8 check trên `04f7f12` thành công: `ci-matrix` ubuntu và windows (validate OpenAPI, ruff check, ruff format, pytest), `dataset-validation`.
Chạy lại ở máy review (Python 3.13): `ruff check` sạch, `ruff format --check` sạch, `pytest -q` 334 pass, 4 skip.

## Cách kiểm

Ngoài test của PR, viết thêm 11 ca thử (file `samples-f05-1215/test_probe_f05.py`, dùng lại helper của `tests/test_multi_query.py`, chạy bằng `PYTHONPATH=. pytest <file>` trong repo RAG). Chạy trên head PR và trên `main` để so.

Kết quả trên head PR, 11/11 khớp kỳ vọng:
- Focus có đoạn, LLM trả `NO_EVIDENCE`, Scope có đoạn đúng: gọi LLM 2 lần, `fallback_triggered = true`, `answer_status = answered`, citation trỏ repository Scope, câu trả lời mở đầu bằng câu báo dùng nguồn fallback.
- Giới hạn Scope: có một index ngoài Scope sẵn sàng trong registry, retriever chỉ được gọi cho `idx_focus` và `idx_scope`, repository Scope chỉ bị tìm một lần.
- Focus trả lời được: chỉ 1 lần gọi LLM, không tìm Scope, `fallback_triggered = false`.
- Mô phỏng rerank OpenRouter (có `rerank_score`, `relevance_score = None`), Focus là đoạn không liên quan, LLM trả `[[NO_EVIDENCE]]`: giờ fallback và trả lời từ Scope. Trên `main` ca này trả `no_evidence`.
- Fallback mà Scope chỉ có đoạn dưới cổng: không gọi LLM lần 2, `answer_status = no_evidence`, `fallback_triggered = true`.
- Lượt LLM đầu chậm làm hết hạn 60 s trước khi tìm Scope: repository Scope ghi `failed/timeout`, `execution_status = partial`, vẫn trả 200 `no_evidence`. Ổn.

Trên `main`, 7/11 ca cho kết quả khác (đúng như mong đợi vì chưa có fallback mới).

## Đã ổn

- Fallback chỉ chạy một lần, chỉ khi Focus không ra citation hợp lệ và còn repository `not_searched` trong Scope.
- Không truy vấn repository ngoài Scope (kiểm bằng ca thử ở trên).
- Không fallback khi Focus đã trả lời được.
- Prompt lượt hai dùng xuống dòng thật (commit `4bf9181`), không lặp lỗi chuỗi `"\\n"` cũ.
- Citation sau fallback vẫn mang `repository_id`, `index_id`, `commit_sha` của repository Scope; `fallback_repository_ids` đúng.
- Không đổi request, không thêm/bớt field response.

## Còn lỗi

1. **`fallback_reason` mới nằm ngoài contract.** Code trả `focused_generation_no_evidence`, còn `contracts/openapi.yaml` 0.4.0 (dòng 1072) chỉ cho `focused_evidence_insufficient`, `focused_sources_unavailable`, `null`. CI không bắt vì chỉ validate file yaml chứ không validate response. Web không vỡ (giá trị lạ được giữ nguyên và ghi cảnh báo), nhưng lệch với contract vừa chốt.

2. **Lỗi ở lượt LLM thứ hai làm hỏng cả lượt hỏi.** Lượt hai gọi model ngoài mọi `try`: `LLMError` thành 502 `LLM_ERROR`, hết thời gian thành 504 `TIMEOUT`. Cùng tình huống trên `main` trả 200 `no_evidence`. Lượt hai chỉ có phần thời gian còn lại của 60 s sau embed, rerank, LLM lượt một và tìm Scope; DeepSeek từng mất hơn 20 s một lượt và từng có 502 ngày 08/12, nên đây là rủi ro thật. Ca thử P1 (LLM lỗi lượt hai) và P11 (lượt hai còn ít thời gian) đều xác nhận.

3. **Lỗi `relevance_score = None` khi rerank vẫn còn.** `_relevant_results` trên `main` cố ý cho qua mọi đoạn có `rerank_score` (có test riêng `test_openrouter_rerank_does_not_use_the_legacy_hybrid_relevance_gate`). Khi bật rerank: Focus luôn được coi là đủ, `evidence_count` luôn bằng số đoạn lấy về. PR này chỉ cứu trường hợp LLM từ chối. Nếu LLM trả lời bằng đoạn sai trong Focus (R03/VAT hôm 08/12), vẫn không fallback và vẫn báo có bằng chứng. Ca thử P7 xác nhận.

4. **`usage` chỉ tính lượt hai.** Ca thử: lượt một 100/50 token, lượt hai 7/5, response báo 7/5.

## Đề xuất

- Thêm `focused_generation_no_evidence` vào enum `MultiQueryFocus.fallback_reason` trong yaml, ghi một dòng ý nghĩa, rồi báo sha mới để Web pin lại. Hoặc dùng lại `focused_evidence_insufficient` nếu không muốn đổi contract.
- Bọc lượt LLM thứ hai: nếu lỗi hoặc hết giờ thì giữ kết quả `no_evidence` của lượt một (có thể `execution_status = partial`), không trả 502/504. Chỉ chạy lượt hai khi còn đủ thời gian (ví dụ còn ít nhất 10–15 s).
- Cộng dồn `usage` của hai lượt.
- Cho điểm rerank một ngưỡng riêng (dữ liệu 08/12: đoạn đúng thấp nhất 0.46, đoạn ngoài phạm vi cao nhất 0.43) để Focus chỉ "đủ" khi có đoạn qua ngưỡng, và `evidence_count` có nghĩa.
- Thêm test cho: lượt hai lỗi, đường rerank, Scope chỉ có đoạn dưới cổng, câu hỏi tiếng Việt.
- Tách phần dựng guidance và gọi model thành một hàm dùng chung cho hai lượt (hiện chép lặp khoảng 40 dòng).

## Phía Web cần làm

- Nếu RAG thêm giá trị vào yaml: pin lại yaml và sha, thêm hằng `focused_generation_no_evidence` vào `RagMultiValues.FallbackReasons` (test `The_Known_Value_Lists_Match_The_Yaml_Enums` sẽ đòi), thêm ca vào `FakeRagClient` và test parse.
- Nếu RAG không đổi yaml: Web vẫn chạy, nhưng mỗi lượt fallback kiểu này sẽ ghi một cảnh báo "unrecognised fallback_reason".
- Frontend chưa hiển thị `fallbackReason`, nên không ảnh hưởng UI. Khi làm badge fallback, cần câu hiển thị cho lý do mới.
- Thời gian trả lời có thể gấp đôi khi fallback; Web timeout 65 s vẫn lớn hơn 60 s của RAG.

## Kế hoạch test lại F05 và D40 sau khi merge

Môi trường: RAG ở commit merge (embedding Qwen3), Web `RAG_QUERY_API=multi`, fixture `d40-orders-api` + `d40-orders-client`, repo thật Smart-Journaling-System. Chạy hai lượt: `RAG_QUERY_RERANK=false` và `true`.

- F05, F05b: Focus đặt sai repository, kỳ vọng fallback, `fallbackReason` mới, câu trả lời có dòng báo nguồn Scope, citation mở đúng file.
- R03/VAT: câu hỏi ngoài phạm vi, kỳ vọng `no_evidence`. Với rerank bật, dự đoán vẫn sai cho tới khi có ngưỡng rerank.
- Câu cần bằng chứng từ hai repository (API + client): citation có cả hai repository.
- Giới hạn Scope: index thêm repository thứ ba nhưng không đưa vào Scope, kỳ vọng không có citation hay outcome nào của nó.
- Focus trả lời được: kỳ vọng không fallback, repository còn lại `not_searched`.
- Các ca lỗi giữ nguyên kết quả cũ: FOCUS_NOT_IN_SCOPE, ALL_SOURCES_UNAVAILABLE (503), SCOPE_LIMIT_REACHED.
- 12 câu SJS mỗi ngôn ngữ, so với 08–09/12; ghi trung vị thời gian và số lượt 502/504.
