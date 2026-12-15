# Kiểm thử contract 0.5.0 (Focus → Scope fallback) và fixture đa ngôn ngữ — 15/12/2026

Phạm vi: xác nhận Web tương thích contract 0.5.0 sau khi RAG PR #31 merge, chạy lại ma trận Group A, hồi quy multi-repository với rerank OFF/ON (baseline cho Group B, không sửa reranker), và kiểm thử hai fixture đa ngôn ngữ.

## Tóm tắt

- Web đã pin contract 0.5.0 trên nhánh `feature/rag-contract-v05` (`843919c`). Toàn bộ test backend xanh: **853 pass** (Application 218, Api 635).
- RAG ở `14d43d3`: `ruff` sạch, `pytest tests` **339 pass, 4 skip**. Bộ ca thử `test_probe_v05.py` **12/12 pass**.
- Ma trận Group A: **9/9 tiêu chí PASS** qua Web với RAG thật. F05b (lượt sinh fallback timeout/lỗi) chạy được end-to-end bằng cách tiêm lỗi ở launcher, không sửa code RAG.
- Hồi quy: R03 vẫn FAIL ở cả hai cấu hình (repository B có chunk vượt ngưỡng relevance). Khi bật rerank, VAT vẫn ra `no_evidence` nhờ LLM từ chối, nhưng outcome sai (`searched_with_evidence` với chunk không liên quan) vì cổng relevance bị bỏ qua khi có `rerank_score`. Đây là baseline cho Group B.
- Fixture đa ngôn ngữ: hai repo đã lên GitHub, index đúng commit SHA. Thống kê ngôn ngữ, metadata file, Code Viewer đều đúng. Kết quả **10/10 câu PASS** ở cả rerank OFF và ON.

## Phiên bản

| Thành phần | Giá trị |
|---|---|
| Contract | `0.5.0`, sha256 `931a180922dd10a27fa633f8c0a89c9cd2c1975af72dc7e131e22fa600a071ab` |
| RAG | `14d43d304e7bed9e649a5231015e5e94ff187c38` (merge PR #31) |
| Web backend | `feature/rag-contract-v05` @ `843919cf3f83c49b4f97afce6c54bb07be65b8f6` |
| Fixture D40 | `d40-orders-api` `187686f`, `d40-orders-client` `8f4c812`, Smart-Journaling-System `fda682b` |
| Fixture đa ngôn ngữ | js-ts `6e95a37b317187fc8cf5eecc796e6878bd4160f5`, mixed `24ed4d7880bdf0a86f3591dae9d09c6105caa07b` |

Model theo `.env` RAG hiện có: LLM qua OpenRouter (`deepseek/deepseek-v4.1-flash-1017`), embedding `qwen/qwen3-embedding-8b`, reranker OpenRouter. Commit của từng repository khi import qua Web khớp đúng SHA ở bảng trên.

`feature/rag-contract-v05` được tạo từ `feature/rag-contract-v04-multilang` (`a2154d2`, chưa merge vào `main`), nên khi merge cần theo thứ tự v0.4 rồi v0.5.

## Thay đổi trên Web (nhánh `feature/rag-contract-v05`)

- `contracts/openapi.yaml` chép nguyên từ RAG `14d43d3`, sha256 khớp. `contracts/README.md` và `PinnedSha256`/`PinnedCommit` trong `ContractExampleTests` đã cập nhật.
- `RagMultiValues.FallbackReasons` thêm `focused_generation_no_evidence`. Test so danh sách với enum trong yaml vẫn pass.
- `FakeRagClient` thêm kịch bản `fake:fallback_generation_failed`: Focus có bằng chứng, lượt sinh đầu không trích được, tìm thêm Scope một lần, lượt sinh thứ hai lỗi, trả `partial` + `no_evidence`.
- Test mới: parse lý do mới (InlineData trong `MultiQueryContractTests`), hai ca của `FakeRagClient`, một ca chuyển tiếp qua API Web (`executionStatus=partial`, `answerStatus=no_evidence`, `fallbackReason`, snapshot trong DB).
- README: thêm lý do mới và kịch bản fake.
- Diff yaml 0.4.0 → 0.5.0 chỉ gồm `info.version`/`summary`, thêm một giá trị enum `MultiQueryFocus.fallback_reason` và phần mô tả của enum này. Không đổi field request/response nào.

## Ma trận Group A (Web + RAG thật)

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| F05: Focus sinh NO_EVIDENCE thì tìm Scope còn lại đúng một lần | PASS | Ghi bên dưới |
| F05b: lượt sinh fallback timeout/lỗi → 200, `no_evidence`, `partial` | PASS | Tiêm lỗi, 4/4 lượt |
| Focus trả lời được thì không fallback | PASS | 4/4 lượt |
| Repository ngoài Scope không bị truy vấn | PASS | 0 dòng log truy xuất |
| Hai lượt sinh: usage cộng dồn | PASS | Khớp tổng từng lượt |
| Lượt fallback lỗi: giữ no-evidence và usage lượt 1 | PASS | Khớp lượt 1 |
| Citation trỏ đúng repository có bằng chứng | PASS | Mọi citation mở được |
| Câu trả lời báo đã fallback | PASS | 11/11 lượt có fallback |
| Không đổi field ngoài contract | PASS | Diff yaml, V12 |

**F05.** Ở 8 lượt F05 (2 cấu hình × vi/en × 2 câu), có 7 lượt fallback đúng một lần sang `d40-orders-client`. Citation chỉ trỏ `client/orders.py` (4-9, 1-3), Code Viewer mở đúng số dòng. Log truy xuất cho thấy mỗi repository bị search một lần trong mỗi lượt. Lý do fallback tuỳ đường đi:

- Rerank OFF, câu F05b (thư viện HTTP): các chunk của A có relevance 0,26–0,28, dưới ngưỡng 0,45, nên ra `focused_evidence_insufficient` (đường v0.4).
- Rerank OFF câu F05 (en), và mọi lượt rerank ON: A có chunk vượt cổng nhưng LLM trả NO_EVIDENCE, nên ra `focused_generation_no_evidence` (đường v0.5).
- Lượt không đạt: rerank OFF, F05 tiếng Việt ở lần chạy thứ hai. LLM tự suy luận từ `api/main.py` ("client đọc trường total_after_discount"), cite A và không fallback. Lần chạy đầu thì cùng câu này fallback đúng. Kết quả phụ thuộc LLM. Contract không sai, nhưng cần ghi nhận.

**F05b qua E2E.** `rag_probe_launcher.py` bọc `OpenRouterLanguageModel.generate_with_timeout`. Biến `FAIL_FALLBACK_GENERATION=timeout|llm_error` làm hàm ném `TimeoutError`/`LLMError` chỉ khi prompt là lượt sinh lại sau fallback, nhận ra bằng câu "The first generation from Focus returned no evidence" hoặc "Câu trả lời trước từ Focus chưa đủ bằng chứng". Code RAG không bị sửa.

| Lỗi tiêm | Ngôn ngữ | Web | RAG trực tiếp, usage |
|---|---|---|---|
| timeout | vi | 201, partial, no_evidence | 200, 473/83 = lượt 1 |
| timeout | en | 201, partial, no_evidence | 200, 484/147 = lượt 1 |
| llm_error | vi | 201, partial, no_evidence | 200, 473/1035 = lượt 1 |
| llm_error | en | 201, partial, no_evidence | 200, 484/143 = lượt 1 |

Cả bốn lượt có `fallbackReason=focused_generation_no_evidence` và không citation. Ở lần thử đầu tiên (timeout, vi), LLM trả lời luôn từ Focus nên không vào nhánh này; lượt đó được ghi là N/A và chạy lại. Ca thử đơn vị V02–V05 trong `test_probe_v05.py` cũng phủ ba kiểu lỗi và trường hợp thiếu thời gian cho lượt hai.

**Usage hai lượt** (gọi RAG trực tiếp cùng Scope/Focus, token từng lượt lấy từ log launcher):

- Rerank OFF, F05 en: 484+619 = 1103 input, 191+238 = 429 output. Response: `1103/429`.
- Rerank ON, F05 vi: 582+761 = 1343, 914+236 = 1150. Response: `1343/1150`.
- Rerank ON, F05b en: 549+720 = 1269, 33+197 = 230. Response: `1269/230`.

Web không đưa `usage` ra DTO nên phần này kiểm ở RAG. Hai lượt (Web và gọi trực tiếp) là hai lần gọi LLM riêng, có thể khác nhau.

**Ranh giới Scope.** Smart-Journaling-System được import vào cùng project và đã ready, nhưng không nằm trong Scope (Scope chỉ có A và B). Trong toàn bộ log truy xuất của mọi lượt hỏi, có 0 dòng chứa index của SJS, và không lượt nào có SJS trong `sources` hoặc citation. Log này do launcher ghi ở `_retrieve_for_index`, mỗi lần một index thực sự bị search. Gửi Focus là SJS trả 400 `FOCUS_NOT_IN_SCOPE`.

**Câu báo fallback.** Mọi lượt có fallback và có câu trả lời đều bắt đầu bằng "Repository trong Focus chưa cung cấp đủ bằng chứng; câu trả lời này có sử dụng thêm nguồn trong Scope: MinhVu309/d40-orders-client." (en: "The selected Focus did not provide enough evidence; this answer also uses in-Scope fallback source(s): …"). Lượt không fallback không có câu này.

## Hồi quy multi-repository, rerank OFF và ON

Web chạy `RAG_QUERY_API=multi`, khởi động lại giữa hai cấu hình. Mỗi ô ghi vi / en.

| Ca | Rerank OFF | Rerank ON |
|---|---|---|
| F05 (Focus A, chỉ B trả lời) | FAIL* / PASS | PASS / PASS |
| F05b (thư viện HTTP, Focus A) | PASS / PASS | PASS / PASS |
| Focus A trả lời được | PASS / PASS | PASS / PASS |
| R03 (không Focus, câu chỉ của A) | FAIL / FAIL | FAIL / FAIL |
| VAT (ngoài phạm vi) | PASS / PASS | PASS** / PASS** |
| Cần cả A và B | PASS / PASS*** | PASS / PASS |
| Ranh giới Scope (SJS) | PASS | PASS |

\* Lần chạy đầu PASS, lần thứ hai LLM trả lời từ A (xem F05).
\** Câu trả lời `no_evidence` đúng, nhưng outcome là A `searched_with_evidence` (4 chunk), B `searched_with_evidence` (2 chunk), rerank_score 0,25–0,29, relevance_score `None`. Câu trả lời đúng là nhờ LLM từ chối. Cổng relevance không chặn.
\*** Lần chạy đầu: B `failed/timeout` (15 s cho mỗi index), `executionStatus=partial`, chỉ cite A. Lần thứ hai PASS. Nhiều khả năng do embedding OpenRouter chậm nhất thời.

Thời gian (latencyMs của RAG qua Web): rerank OFF trung vị 1,8 s, tối đa 3,6 s. Rerank ON trung vị 3,0 s, tối đa 5,4 s. Không có 502/504.

### Điểm của các chunk (từ log truy xuất)

Fixture D40 có một file mã mỗi repo (A: `api/main.py`, 4 chunk; B: `client/orders.py`, 2 chunk). Định dạng: dòng → relevance (OFF) hoặc rerank_score (ON).

- R03 vi, OFF: A 13-20 → 0,68; 23-25 → 0,68; 5-7 → 0,65; 1-4 → 0,41. B 4-9 → **0,62**, 1-3 → 0,25. B vượt ngưỡng 0,45 nên `searched_with_evidence`. Đây là nguyên nhân R03 FAIL.
- R03 vi, ON: A 0,77 / 0,74 / 0,60 / 0,38; B 0,43 / 0,35. relevance `None`, mọi chunk qua cổng.
- VAT vi, OFF: A 0,16–0,19; B 0,19 / 0,19. Mọi chunk dưới ngưỡng nên `searched_no_evidence`, đúng.
- VAT vi, ON: A 0,25–0,29; B 0,25 / 0,29. Không có relevance_score nên không bị lọc.
- F05 en, OFF: A 0,38–0,76; B 4-9 → 0,79.
- F05b vi, OFF: A 0,26–0,28 (dưới ngưỡng); B 4-9 → 0,39, 1-3 → 0,48.
- Cần cả A và B, vi, ON: A 13-20 → 0,83; B 4-9 → 0,87.

`score` trong citation của Web là điểm fusion RRF (khoảng 0,016–0,033), không phải relevance. Người đọc dễ hiểu nhầm nếu UI hiển thị con số này.

### Ca lỗi

| Ca | Kết quả |
|---|---|
| Focus là repository ngoài Scope | 400 `FOCUS_NOT_IN_SCOPE`, PASS |
| Thêm repository thứ ba khi Scope đã đủ (cap 2) | 409 `SCOPE_LIMIT_REACHED`, PASS |
| Mọi nguồn không dùng được | 503 `ALL_SOURCES_UNAVAILABLE`, không lộ index_id, PASS |

Ca 503 được dựng bằng cách đổi tên thư mục index của SJS trong bản sao storage của RAG, hỏi trong hội thoại chỉ có SJS, rồi trả tên lại ngay.

## Fixture đa ngôn ngữ

Hai repository công khai, mỗi repo một commit `chore: multi-language fixture` trên `main`. Không có `ANSWER_KEY.json` hay `TEST_PLAN.md` trong repo. `git ls-remote` khớp SHA.

- https://github.com/MinhVu309/rag-fixture-multilang-js-ts → `6e95a37b317187fc8cf5eecc796e6878bd4160f5`
- https://github.com/MinhVu309/rag-fixture-multilang-mixed → `24ed4d7880bdf0a86f3591dae9d09c6105caa07b`

**Index đúng commit.** Import qua Web với `ref` là SHA đầy đủ (Web và contract đều nhận branch, tag hoặc commit). `commitSha` trả về khớp SHA đã push. Thời gian tới ready: js-ts 12 s, mixed 6 s.

**Thống kê ngôn ngữ** (file / chunk / lỗi parse):

- js-ts: typescript 5 / 24 / 0, javascript 1 / 2 / 0, tsx 1 / 5 / 0. Khớp kỳ vọng `javascript, typescript, tsx`.
- mixed: python 1 / 6 / 0, javascript 1 / 2 / 0, typescript 1 / 5 / 0, java 1 / 5 / 0, c_sharp 1 / 4 / 0. Khớp kỳ vọng.
- `README.md` của cả hai repo không được index: Code Viewer trả 404 và file này không có trong thống kê.

**Metadata và Code Viewer.** Với mọi file mã (7 file js-ts, 5 file mixed), `GET /api/repositories/{id}/files?path=…&start=1&end=N` trả 200. `language` đúng theo đuôi file (`.tsx` → `tsx`, `.cs` → `c_sharp`). Nội dung trùng từng dòng với file gốc, `commitSha` đúng SHA đã pin. Kết quả: 12/12.

**Hỏi đáp so với ANSWER_KEY.** Mỗi repo dùng một hội thoại có Scope chỉ chứa repo đó. PASS nghĩa là `answered`, mọi citation kỳ vọng đều có citation cùng path với khoảng dòng chồng lên nhau, và câu trả lời chứa các từ khoá của đáp án.

| Câu | OFF | ON | Ghi chú |
|---|---|---|---|
| JS-01 | PASS | PASS | Cite thêm `tests/orderService.test.ts:1-12` |
| JS-02 | PASS | PASS | `pricing.ts:5-9` khớp đúng khoảng |
| JS-03 | PASS | PASS | `orderRoutes.ts:3-6` (kỳ vọng 3-5) |
| JS-04 | PASS | PASS | Cite thêm `pricing.ts` để giải thích |
| MIX-01 | PASS | PASS | `order_api.py:9-12`, `13-15` |
| MIX-02 | PASS | PASS | Cite thêm một file của ngôn ngữ khác |
| MIX-03 | PASS | PASS | `order_response.ts:1-4` |
| MIX-04 | PASS | PASS | `InventoryService.java:3-6`, `7-10` |
| MIX-05 | PASS | PASS | `ShippingFeeCalculator.cs:3-7` |
| MIX-06 | PASS | PASS | Có đủ ba file Python/JS/TS |

Lệch dòng đáng chú ý: một số citation là chunk nguyên file hoặc nguyên lớp (`pricing.ts:1-12`, `orderService.test.ts:1-12`, `ShippingFeeCalculator.cs:1-8`) đi kèm chunk hẹp đúng khoảng. Path luôn đúng. Citation thừa nằm cùng repo và liên quan (file test, file hợp đồng). Mọi citation đều mở được qua Code Viewer, đúng số dòng.

Thời gian: rerank OFF 1,8–6,8 s, rerank ON 1,5–3,9 s mỗi câu. Đây là bộ smoke test nhỏ, không dùng làm benchmark retrieval.

## Ca thử cấp đơn vị (RAG `14d43d3`)

- `ruff check .`: All checks passed.
- `pytest -q tests`: 339 pass, 4 skip, chạy trong worktree sạch không có `.env`. Chạy trong thư mục làm việc có `.env` cục bộ thì 2 test kiểm giá trị mặc định (`test_embedding_provider_defaults_to_local`, `test_reranker_provider_defaults_to_local`) fail vì `.env` đặt provider là openrouter. Đây là do môi trường, không phải lỗi code. Ngoài ra `pytest -q` ở gốc repo lỗi khi thu thập test vì đi vào `storage/indexes/*/snapshot`, nên cần chạy `pytest tests`. `.venv` lúc đầu thiếu các gói tree-sitter trong `requirements.txt`; đã cài lại bằng `pip install -r requirements.txt`.
- `test_probe_v05.py`: 12/12 (V01 F05 fallback một lần; V02–V05 lượt hai lỗi LLM, timeout, lỗi bất ngờ, hết thời gian; V06 Focus trả lời được; V07–V09 rerank; V10 prompt tiếng Việt và câu báo fallback; V11 usage có `None`; V12 field response khớp contract). Output đầy đủ ở `contract-v05-1215/outputs/`.

## Lỗi còn lại, giới hạn, đề xuất

1. **R03 (RAG, Group B).** Khi không đặt Focus, repository không liên quan vẫn có chunk relevance khoảng 0,62 (vượt 0,45) nên ra `searched_with_evidence`. Câu trả lời vẫn đúng vì LLM chỉ cite A, nhưng outcome sai.
2. **Rerank ON bỏ qua cổng relevance (RAG, Group B).** Chunk có `rerank_score` luôn qua cổng (`relevance_score=None`). Hệ quả: với VAT, mọi repository là `searched_with_evidence`, và Focus gần như không bao giờ `searched_no_evidence`, nên fallback chỉ còn đường `focused_generation_no_evidence`. Đề xuất: ngưỡng riêng theo thang rerank. Với fixture này, chunk không liên quan có rerank 0,25–0,29, chunk liên quan từ 0,43 trở lên. Đây chỉ là số liệu baseline; trong đợt này không sửa reranker.
3. **Fallback phụ thuộc quyết định của LLM.** F05 tiếng Việt có lần LLM suy luận từ repository API thay vì trả NO_EVIDENCE. Khi đó không fallback và câu trả lời cite A cho một câu hỏi về client. Nên theo dõi tỉ lệ này khi đổi model.
4. **Timeout từng index 15 s.** Có một lượt B `failed/timeout` (partial). Thời gian embedding qua OpenRouter đôi khi tăng đột biến.
5. **Web.** `usage` không có trong DTO, nên kiểm usage hai lượt phải gọi RAG trực tiếp. `score` của citation là điểm RRF, không phải relevance. Có thể cân nhắc đưa relevance/rerank vào snapshot nếu cần hiển thị độ tin cậy.
6. **Môi trường chạy thử.** RAG chạy ở cổng 8001 trên bản sao `storage/` (tiến trình RAG cũ ở 8000 không bị đụng tới). Web chạy docker compose, các biến chỉ đặt cho phiên này (không sửa `.env`): `RAG_QUERY_API=multi`, `RAG_BASE_URL=http://host.docker.internal:8001`, `RAG_QUERY_RERANK=false|true`, `CONVERSATION_SCOPE_MAX=2` (để dựng `SCOPE_LIMIT_REACHED` mà vẫn giữ SJS ngoài Scope), `AUTH_COOKIE_SECURE=false`, nâng các giới hạn rate limit. Lệnh: `RAG_QUERY_API=multi … docker compose up -d api`.

## Mẫu request/response và script

Tất cả nằm trong `docs/reports/contract-v05-1215/`. Index_id đã được che (`idx_<masked>`), id repository/hội thoại thay bằng nhãn trong phần request, không có khoá hay mật khẩu.

- `samples/rerank_off/`, `samples/rerank_on/`: mỗi lượt có request, status, digest (status, focus, sources, citations, câu trả lời), log truy xuất (chunk, dòng, relevance/rerank), token từng lượt sinh, kết quả mở Code Viewer. `rag_direct_*` là request/response gọi thẳng `/v1/query/multi` có `debug` và `usage`.
- `samples/rerank_off_run1/`: lần chạy đầu của rerank OFF (trước khi thêm log token).
- `samples/f05b_fault_timeout/`, `samples/f05b_fault_llm_error/`: F05b với lỗi tiêm.
- `samples/errors/`: FOCUS_NOT_IN_SCOPE, SCOPE_LIMIT_REACHED, ALL_SOURCES_UNAVAILABLE.
- `samples/multilang/`: import theo SHA, `files_check.json`, từng câu JS/MIX của hai cấu hình.
- `scripts/run_contract_v05.py`, `scripts/run_multilang.py`: script E2E. `scripts/rag_probe_launcher.py`: chạy RAG kèm log truy xuất/token và tiêm lỗi lượt sinh fallback. `scripts/start_rag.sh`: khởi động lại RAG.
- `test_probe_v05.py` và `outputs/`: ca thử đơn vị và output.

Mẫu rút gọn, F05 tiếng Việt, rerank ON:

```json
{
  "request": {"question": "Client Python lấy total_after_discount từ API như thế nào?", "focusRepositoryIds": ["<A>"]},
  "status": 201,
  "executionStatus": "completed", "answerStatus": "answered",
  "fallbackTriggered": true, "fallbackReason": "focused_generation_no_evidence",
  "sources": {
    "d40-orders-api": {"focused": true, "fallback": false, "outcome": "searched_with_evidence", "evidence": 4},
    "d40-orders-client": {"focused": false, "fallback": true, "outcome": "searched_with_evidence", "evidence": 2}
  },
  "citations": ["d40-orders-client:client/orders.py:4-9", "d40-orders-client:client/orders.py:1-3"],
  "answer": "Repository trong Focus chưa cung cấp đủ bằng chứng; câu trả lời này có sử dụng thêm nguồn trong Scope: MinhVu309/d40-orders-client. …"
}
```
