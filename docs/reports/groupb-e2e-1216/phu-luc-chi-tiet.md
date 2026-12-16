# Phụ lục: chi tiết từng lượt hỏi (PR #32, 16/12/2026)

Sinh tự động từ `samples/` bằng `scripts/make_appendix.py`. Mỗi chunk ghi `dòng: score (+ giữ / − loại)`. Score là `relevance_score` (rerank OFF: điểm relevance legacy; rerank ON: `relevance_score` của OpenRouter, trùng `rerank_score`). `chunk_id` đầy đủ nằm trong file JSON của từng lượt. Câu trả lời đầy đủ cũng ở đó.

## D40, rerank OFF (`rerank_off`)

### BOTH / en — PASS

- Câu hỏi: How does total_after_discount travel from the API to the client? What does get_order do in each repo?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2014 ms
- Nguồn d40-orders-api: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 4
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=False, provider=None, 9 ms): api/main.py:13-20 0.754 (+), api/main.py:5-7 0.694 (+), api/main.py:23-25 0.512 (+), api/main.py:1-4 0.510 (+)
- Truy xuất d40-orders-client (rerank=False, provider=None, 8 ms): client/orders.py:4-9 0.739 (+), client/orders.py:1-3 0.360 (−)
- Citation: d40-orders-api:api/main.py:13-20, d40-orders-api:api/main.py:5-7, d40-orders-api:api/main.py:23-25, d40-orders-client:client/orders.py:4-9; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2001 ms lỗi=None
- Đánh giá: cần cả hai repo: answered, citation có A và B

### BOTH / vi — PASS

- Câu hỏi: Trường total_after_discount đi từ API tới client như thế nào? Hàm get_order ở mỗi repo làm gì?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2584 ms
- Nguồn d40-orders-api: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 3
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=False, provider=None, 9 ms): api/main.py:13-20 0.777 (+), api/main.py:5-7 0.722 (+), api/main.py:23-25 0.502 (+), api/main.py:1-4 0.323 (−)
- Truy xuất d40-orders-client (rerank=False, provider=None, 9 ms): client/orders.py:4-9 0.761 (+), client/orders.py:1-3 0.342 (−)
- Citation: d40-orders-api:api/main.py:5-7, d40-orders-api:api/main.py:13-20, d40-orders-client:client/orders.py:4-9, d40-orders-api:api/main.py:23-25; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2571 ms lỗi=None
- Đánh giá: cần cả hai repo: answered, citation có A và B

### F05 / en — PASS

- Câu hỏi: How does the Python client get total_after_discount from the API?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `True` / `focused_generation_no_evidence`, latency RAG 4534 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 3
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=False, provider=None, 6 ms): api/main.py:13-20 0.755 (+), api/main.py:5-7 0.727 (+), api/main.py:23-25 0.379 (−), api/main.py:1-4 0.524 (+)
- Truy xuất d40-orders-client (rerank=False, provider=None, 4 ms): client/orders.py:4-9 0.788 (+), client/orders.py:1-3 0.404 (−)
- Citation: d40-orders-client:client/orders.py:4-9; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1950 ms lỗi=None; fallback 2565 ms lỗi=None
- Đánh giá: Focus A -> fallback Scope B, trả lời và chỉ cite B, có câu báo fallback

### F05 / vi — FAIL

- Câu hỏi: Client Python lấy total_after_discount từ API như thế nào?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 4805 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 2
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `not_searched`, evidence 0
- Truy xuất d40-orders-api (rerank=False, provider=None, 2 ms): api/main.py:13-20 0.748 (+), api/main.py:5-7 0.709 (+), api/main.py:23-25 0.403 (−), api/main.py:1-4 0.410 (−)
- Citation: d40-orders-api:api/main.py:13-20, d40-orders-api:api/main.py:5-7; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 4800 ms lỗi=None
- Đánh giá: Focus A -> fallback Scope B, trả lời và chỉ cite B, có câu báo fallback

### F05b / en — PASS

- Câu hỏi: Which HTTP library does the Python client use and how does it handle HTTP errors?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `True` / `focused_evidence_insufficient`, latency RAG 1501 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_no_evidence`, evidence 0
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_with_evidence`, evidence 2
- Truy xuất d40-orders-api (rerank=False, provider=None, 5 ms): api/main.py:23-25 0.334 (−), api/main.py:13-20 0.331 (−), api/main.py:1-4 0.317 (−), api/main.py:5-7 0.302 (−)
- Truy xuất d40-orders-client (rerank=False, provider=None, 3 ms): client/orders.py:4-9 0.576 (+), client/orders.py:1-3 0.549 (+)
- Citation: d40-orders-client:client/orders.py:1-3, d40-orders-client:client/orders.py:4-9; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1489 ms lỗi=None
- Đánh giá: Focus A -> fallback Scope B, trả lời và chỉ cite B, có câu báo fallback

### F05b / vi — FAIL

- Câu hỏi: Client Python dùng thư viện HTTP nào và xử lý lỗi HTTP ra sao?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `True` / `focused_evidence_insufficient`, latency RAG 2562 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_no_evidence`, evidence 0
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=False, provider=None, 5 ms): api/main.py:13-20 0.284 (−), api/main.py:1-4 0.280 (−), api/main.py:23-25 0.268 (−), api/main.py:5-7 0.256 (−)
- Truy xuất d40-orders-client (rerank=False, provider=None, 4 ms): client/orders.py:4-9 0.391 (−), client/orders.py:1-3 0.477 (+)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 2549 ms lỗi=None
- Đánh giá: Focus A -> fallback Scope B, trả lời và chỉ cite B, có câu báo fallback

### FOCUS_OK / en — PASS

- Câu hỏi: Which fields does the OrderResponse model in the API define and what does load_order do?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 1683 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 3
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `not_searched`, evidence 0
- Truy xuất d40-orders-api (rerank=False, provider=None, 5 ms): api/main.py:13-20 0.716 (+), api/main.py:23-25 0.709 (+), api/main.py:5-7 0.702 (+), api/main.py:1-4 0.414 (−)
- Citation: d40-orders-api:api/main.py:5-7, d40-orders-api:api/main.py:23-25; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1674 ms lỗi=None
- Đánh giá: Focus A đủ bằng chứng: không fallback, B không bị search, chỉ cite A

### FOCUS_OK / vi — PASS

- Câu hỏi: Model OrderResponse trong API định nghĩa những field nào và hàm load_order làm gì?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2401 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 3
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `not_searched`, evidence 0
- Truy xuất d40-orders-api (rerank=False, provider=None, 5 ms): api/main.py:23-25 0.675 (+), api/main.py:13-20 0.680 (+), api/main.py:5-7 0.647 (+), api/main.py:1-4 0.407 (−)
- Citation: d40-orders-api:api/main.py:5-7, d40-orders-api:api/main.py:23-25; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2393 ms lỗi=None
- Đánh giá: Focus A đủ bằng chứng: không fallback, B không bị search, chỉ cite A

### R03 / en — FAIL

- Câu hỏi: Which fields does the OrderResponse model in the API define and what does load_order do?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 1539 ms
- Nguồn d40-orders-api: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 3
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=False, provider=None, 8 ms): api/main.py:13-20 0.716 (+), api/main.py:23-25 0.709 (+), api/main.py:5-7 0.702 (+), api/main.py:1-4 0.414 (−)
- Truy xuất d40-orders-client (rerank=False, provider=None, 4 ms): client/orders.py:4-9 0.687 (+), client/orders.py:1-3 0.273 (−)
- Citation: d40-orders-api:api/main.py:5-7, d40-orders-api:api/main.py:23-25; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1527 ms lỗi=None
- Đánh giá: không Focus, câu chỉ của A: A có evidence, B searched_no_evidence, chỉ cite A

### R03 / vi — FAIL

- Câu hỏi: Model OrderResponse trong API định nghĩa những field nào và hàm load_order làm gì?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 3787 ms
- Nguồn d40-orders-api: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 3
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=False, provider=None, 8 ms): api/main.py:23-25 0.675 (+), api/main.py:13-20 0.680 (+), api/main.py:5-7 0.647 (+), api/main.py:1-4 0.407 (−)
- Truy xuất d40-orders-client (rerank=False, provider=None, 4 ms): client/orders.py:4-9 0.624 (+), client/orders.py:1-3 0.253 (−)
- Citation: d40-orders-api:api/main.py:5-7, d40-orders-api:api/main.py:23-25; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 3773 ms lỗi=None
- Đánh giá: không Focus, câu chỉ của A: A có evidence, B searched_no_evidence, chỉ cite A

### VAT_FOCUS / en — FAIL

- Câu hỏi: Where is the VAT calculation function?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `True` / `focused_evidence_insufficient`, latency RAG 2099 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_no_evidence`, evidence 0
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=False, provider=None, 6 ms): api/main.py:23-25 0.402 (−), api/main.py:13-20 0.411 (−), api/main.py:5-7 0.320 (−), api/main.py:1-4 0.262 (−)
- Truy xuất d40-orders-client (rerank=False, provider=None, 2 ms): client/orders.py:4-9 0.488 (+), client/orders.py:1-3 0.256 (−)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 2087 ms lỗi=None
- Đánh giá: Focus A, câu ngoài phạm vi: fallback sang B, cả hai searched_no_evidence, no_evidence, không citation

### VAT_FOCUS / vi — PASS

- Câu hỏi: Hàm tính thuế VAT nằm ở đâu?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `True` / `focused_evidence_insufficient`, latency RAG 12 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_no_evidence`, evidence 0
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_no_evidence`, evidence 0
- Truy xuất d40-orders-api (rerank=False, provider=None, 6 ms): api/main.py:13-20 0.187 (−), api/main.py:5-7 0.179 (−), api/main.py:23-25 0.168 (−), api/main.py:1-4 0.160 (−)
- Truy xuất d40-orders-client (rerank=False, provider=None, 3 ms): client/orders.py:4-9 0.192 (−), client/orders.py:1-3 0.185 (−)
- Citation: không; Code Viewer mở đúng: None
- Đánh giá: Focus A, câu ngoài phạm vi: fallback sang B, cả hai searched_no_evidence, no_evidence, không citation

### VAT / en — FAIL

- Câu hỏi: Where is the VAT calculation function?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 1290 ms
- Nguồn d40-orders-api: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=False, provider=None, 8 ms): api/main.py:23-25 0.402 (−), api/main.py:13-20 0.411 (−), api/main.py:5-7 0.320 (−), api/main.py:1-4 0.262 (−)
- Truy xuất d40-orders-client (rerank=False, provider=None, 4 ms): client/orders.py:4-9 0.488 (+), client/orders.py:1-3 0.256 (−)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 1278 ms lỗi=None
- Đánh giá: ngoài phạm vi: cả A và B searched_no_evidence (không chunk nào thành evidence), no_evidence, không citation

### VAT / vi — PASS

- Câu hỏi: Hàm tính thuế VAT nằm ở đâu?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 14 ms
- Nguồn d40-orders-api: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Truy xuất d40-orders-client (rerank=False, provider=None, 5 ms): client/orders.py:4-9 0.192 (−), client/orders.py:1-3 0.185 (−)
- Truy xuất d40-orders-api (rerank=False, provider=None, 11 ms): api/main.py:13-20 0.187 (−), api/main.py:5-7 0.179 (−), api/main.py:23-25 0.168 (−), api/main.py:1-4 0.160 (−)
- Citation: không; Code Viewer mở đúng: None
- Đánh giá: ngoài phạm vi: cả A và B searched_no_evidence (không chunk nào thành evidence), no_evidence, không citation

## D40, rerank ON (`rerank_on`)

### BOTH / en — PASS

- Câu hỏi: How does total_after_discount travel from the API to the client? What does get_order do in each repo?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2315 ms
- Nguồn d40-orders-api: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 2
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 533 ms): client/orders.py:4-9 0.824 (+), client/orders.py:1-3 0.322 (−)
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 923 ms): api/main.py:13-20 0.806 (+), api/main.py:5-7 0.561 (+), api/main.py:23-25 0.316 (−), api/main.py:1-4 0.296 (−)
- Citation: d40-orders-api:api/main.py:5-7, d40-orders-api:api/main.py:13-20, d40-orders-client:client/orders.py:4-9; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1388 ms lỗi=None
- Đánh giá: cần cả hai repo: answered, citation có A và B

### BOTH / vi — PASS

- Câu hỏi: Trường total_after_discount đi từ API tới client như thế nào? Hàm get_order ở mỗi repo làm gì?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 4293 ms
- Nguồn d40-orders-api: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 2
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 512 ms): api/main.py:13-20 0.827 (+), api/main.py:5-7 0.568 (+), api/main.py:23-25 0.319 (−), api/main.py:1-4 0.288 (−)
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 1346 ms): client/orders.py:4-9 0.874 (+), client/orders.py:1-3 0.328 (−)
- Citation: d40-orders-api:api/main.py:5-7, d40-orders-api:api/main.py:13-20, d40-orders-client:client/orders.py:4-9; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2939 ms lỗi=None
- Đánh giá: cần cả hai repo: answered, citation có A và B

### F05 / en — FAIL

- Câu hỏi: How does the Python client get total_after_discount from the API?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `True` / `focused_generation_no_evidence`, latency RAG 3938 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 2
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 1103 ms): api/main.py:13-20 0.812 (+), api/main.py:5-7 0.714 (+), api/main.py:1-4 0.374 (−), api/main.py:23-25 0.331 (−)
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 928 ms): client/orders.py:4-9 0.888 (+), client/orders.py:1-3 0.387 (−)
- Citation: d40-orders-client:client/orders.py:4-9, d40-orders-api:api/main.py:5-7, d40-orders-api:api/main.py:13-20; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 880 ms lỗi=None; fallback 1020 ms lỗi=None
- Đánh giá: Focus A -> fallback Scope B, trả lời và chỉ cite B, có câu báo fallback

### F05 / vi — PASS

- Câu hỏi: Client Python lấy total_after_discount từ API như thế nào?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `True` / `focused_generation_no_evidence`, latency RAG 7098 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 2
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 2105 ms): api/main.py:13-20 0.820 (+), api/main.py:5-7 0.704 (+), api/main.py:1-4 0.378 (−), api/main.py:23-25 0.326 (−)
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 1090 ms): client/orders.py:4-9 0.897 (+), client/orders.py:1-3 0.394 (−)
- Citation: d40-orders-client:client/orders.py:4-9; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2808 ms lỗi=None; fallback 1084 ms lỗi=None
- Đánh giá: Focus A -> fallback Scope B, trả lời và chỉ cite B, có câu báo fallback

### F05b / en — PASS

- Câu hỏi: Which HTTP library does the Python client use and how does it handle HTTP errors?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `True` / `focused_generation_no_evidence`, latency RAG 3557 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 1
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_with_evidence`, evidence 2
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 585 ms): api/main.py:1-4 0.466 (+), api/main.py:13-20 0.387 (−), api/main.py:5-7 0.338 (−), api/main.py:23-25 0.325 (−)
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 1003 ms): client/orders.py:4-9 0.574 (+), client/orders.py:1-3 0.559 (+)
- Citation: d40-orders-client:client/orders.py:1-3, d40-orders-client:client/orders.py:4-9; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1089 ms lỗi=None; fallback 871 ms lỗi=None
- Đánh giá: Focus A -> fallback Scope B, trả lời và chỉ cite B, có câu báo fallback

### F05b / vi — PASS

- Câu hỏi: Client Python dùng thư viện HTTP nào và xử lý lỗi HTTP ra sao?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `True` / `focused_evidence_insufficient`, latency RAG 2873 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_no_evidence`, evidence 0
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_with_evidence`, evidence 2
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 528 ms): api/main.py:1-4 0.390 (−), api/main.py:13-20 0.339 (−), api/main.py:23-25 0.293 (−), api/main.py:5-7 0.285 (−)
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 978 ms): client/orders.py:4-9 0.486 (+), client/orders.py:1-3 0.468 (+)
- Citation: d40-orders-client:client/orders.py:1-3, d40-orders-client:client/orders.py:4-9; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1361 ms lỗi=None
- Đánh giá: Focus A -> fallback Scope B, trả lời và chỉ cite B, có câu báo fallback

### FOCUS_OK / en — PASS

- Câu hỏi: Which fields does the OrderResponse model in the API define and what does load_order do?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 1539 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 3
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `not_searched`, evidence 0
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 546 ms): api/main.py:13-20 0.764 (+), api/main.py:5-7 0.727 (+), api/main.py:23-25 0.574 (+), api/main.py:1-4 0.381 (−)
- Citation: d40-orders-api:api/main.py:5-7, d40-orders-api:api/main.py:23-25; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 989 ms lỗi=None
- Đánh giá: Focus A đủ bằng chứng: không fallback, B không bị search, chỉ cite A

### FOCUS_OK / vi — PASS

- Câu hỏi: Model OrderResponse trong API định nghĩa những field nào và hàm load_order làm gì?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 1676 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 3
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `not_searched`, evidence 0
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 591 ms): api/main.py:13-20 0.769 (+), api/main.py:5-7 0.736 (+), api/main.py:23-25 0.599 (+), api/main.py:1-4 0.384 (−)
- Citation: d40-orders-api:api/main.py:5-7, d40-orders-api:api/main.py:23-25; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1081 ms lỗi=None
- Đánh giá: Focus A đủ bằng chứng: không fallback, B không bị search, chỉ cite A

### R03 / en — PASS

- Câu hỏi: Which fields does the OrderResponse model in the API define and what does load_order do?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 1837 ms
- Nguồn d40-orders-api: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 3
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 957 ms): api/main.py:13-20 0.764 (+), api/main.py:5-7 0.727 (+), api/main.py:23-25 0.574 (+), api/main.py:1-4 0.381 (−)
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 1102 ms): client/orders.py:4-9 0.421 (−), client/orders.py:1-3 0.351 (−)
- Citation: d40-orders-api:api/main.py:5-7, d40-orders-api:api/main.py:23-25; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 725 ms lỗi=None
- Đánh giá: không Focus, câu chỉ của A: A có evidence, B searched_no_evidence, chỉ cite A

### R03 / vi — PASS

- Câu hỏi: Model OrderResponse trong API định nghĩa những field nào và hàm load_order làm gì?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 1652 ms
- Nguồn d40-orders-api: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 3
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 722 ms): client/orders.py:4-9 0.426 (−), client/orders.py:1-3 0.349 (−)
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 934 ms): api/main.py:13-20 0.769 (+), api/main.py:5-7 0.736 (+), api/main.py:23-25 0.599 (+), api/main.py:1-4 0.384 (−)
- Citation: d40-orders-api:api/main.py:5-7, d40-orders-api:api/main.py:23-25; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 713 ms lỗi=None
- Đánh giá: không Focus, câu chỉ của A: A có evidence, B searched_no_evidence, chỉ cite A

### VAT_FOCUS / en — PASS

- Câu hỏi: Where is the VAT calculation function?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `True` / `focused_evidence_insufficient`, latency RAG 1573 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_no_evidence`, evidence 0
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_no_evidence`, evidence 0
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 1030 ms): api/main.py:5-7 0.357 (−), api/main.py:13-20 0.344 (−), api/main.py:1-4 0.304 (−), api/main.py:23-25 0.303 (−)
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 539 ms): client/orders.py:4-9 0.353 (−), client/orders.py:1-3 0.311 (−)
- Citation: không; Code Viewer mở đúng: None
- Đánh giá: Focus A, câu ngoài phạm vi: fallback sang B, cả hai searched_no_evidence, no_evidence, không citation

### VAT_FOCUS / vi — PASS

- Câu hỏi: Hàm tính thuế VAT nằm ở đâu?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `True` / `focused_evidence_insufficient`, latency RAG 1505 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_no_evidence`, evidence 0
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_no_evidence`, evidence 0
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 563 ms): api/main.py:5-7 0.288 (−), api/main.py:13-20 0.284 (−), api/main.py:23-25 0.255 (−), api/main.py:1-4 0.251 (−)
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 937 ms): client/orders.py:4-9 0.293 (−), client/orders.py:1-3 0.245 (−)
- Citation: không; Code Viewer mở đúng: None
- Đánh giá: Focus A, câu ngoài phạm vi: fallback sang B, cả hai searched_no_evidence, no_evidence, không citation

### VAT / en — PASS

- Câu hỏi: Where is the VAT calculation function?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 549 ms
- Nguồn d40-orders-api: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 521 ms): api/main.py:5-7 0.357 (−), api/main.py:13-20 0.344 (−), api/main.py:1-4 0.304 (−), api/main.py:23-25 0.303 (−)
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 544 ms): client/orders.py:4-9 0.353 (−), client/orders.py:1-3 0.311 (−)
- Citation: không; Code Viewer mở đúng: None
- Đánh giá: ngoài phạm vi: cả A và B searched_no_evidence (không chunk nào thành evidence), no_evidence, không citation

### VAT / vi — PASS

- Câu hỏi: Hàm tính thuế VAT nằm ở đâu?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 2097 ms
- Nguồn d40-orders-api: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 935 ms): api/main.py:5-7 0.288 (−), api/main.py:13-20 0.284 (−), api/main.py:23-25 0.255 (−), api/main.py:1-4 0.251 (−)
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 2089 ms): client/orders.py:4-9 0.293 (−), client/orders.py:1-3 0.245 (−)
- Citation: không; Code Viewer mở đúng: None
- Đánh giá: ngoài phạm vi: cả A và B searched_no_evidence (không chunk nào thành evidence), no_evidence, không citation

## SJS, rerank OFF (`sjs_rerank_off`)

### SJS-01 / en — FAIL

- Câu hỏi: Which routers does the backend have and what is each router responsible for?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 1678 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 1676 ms): backend/app/services/condition_service.py:1-182 0.280 (−), backend/app/main.py:41-43 0.356 (−), backend/app/services/condition_service.py:218-234 0.280 (−), backend/app/main.py:1-40 0.350 (−), backend/app/services/condition_service.py:333-392 0.275 (−), Module/api/routes/assess.py:1-8 0.347 (−), Module/api/main.py:39-41 0.345 (−), client/src/setupTests.js:1-5 0.274 (−)
- Citation: không; Code Viewer mở đúng: None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-01 / vi — FAIL

- Câu hỏi: Backend có những router nào và mỗi router phụ trách việc gì?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 7105 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 7103 ms): backend/app/seed.py:1-57 0.293 (−), backend/app/main.py:41-43 0.309 (−), backend/app/constants.py:1-78 0.292 (−), backend/app/main.py:1-40 0.307 (−), Module/src/preprocess.py:5-33 0.292 (−), Module/api/main.py:39-41 0.298 (−), Module/api/routes/analyze.py:1-14 0.292 (−), backend/seed_demo.py:110-169 0.291 (−)
- Citation: không; Code Viewer mở đúng: None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-02 / en — PASS

- Câu hỏi: How does the create_access_token function create a token?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 5384 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 4
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 3454 ms): backend/app/services/auth_service.py:21-26 0.790 (+), backend/app/routers/auth.py:70-80 0.699 (+), backend/app/schemas/user.py:41-43 0.738 (+), client/src/context/AuthContext.jsx:19-24 0.647 (+), backend/app/services/auth_service.py:1-12 0.436 (−), backend/app/routers/auth.py:1-21 0.285 (−), backend/app/config.py:4-13 0.279 (−), backend/app/schemas/user.py:51-52 0.410 (−)
- Citation: Smart-Journaling-System:backend/app/services/auth_service.py:21-26, Smart-Journaling-System:backend/app/routers/auth.py:70-80; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1927 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-02 / vi — PASS

- Câu hỏi: Hàm create_access_token tạo token như thế nào?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 7730 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 2
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 5166 ms): backend/app/services/auth_service.py:21-26 0.766 (+), backend/app/routers/auth.py:70-80 0.697 (+), backend/app/schemas/user.py:41-43 0.433 (−), backend/app/routers/auth.py:1-21 0.285 (−), backend/app/services/auth_service.py:1-12 0.406 (−), backend/seed_demo.py:110-169 0.285 (−), client/src/context/AuthContext.jsx:19-24 0.395 (−), client/src/pages/Journaling.jsx:321-380 0.283 (−)
- Citation: Smart-Journaling-System:backend/app/services/auth_service.py:21-26; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2561 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-03 / en — PASS

- Câu hỏi: What steps does the backend take when POST /api/entries/{id}/analyze is called?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 8616 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 5
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 4143 ms): client/src/pages/Journaling.jsx:98-130 0.791 (+), backend/app/routers/entries.py:87-96 0.807 (+), backend/app/services/ai_service.py:30-89 0.779 (+), Module/api/routes/analyze.py:54-74 0.699 (+), backend/app/services/condition_service.py:333-392 0.281 (−), backend/app/services/condition_service.py:242-263 0.281 (−), backend/app/routers/entries.py:99-106 0.490 (+), backend/seed_demo.py:42-57 0.448 (−)
- Citation: Smart-Journaling-System:backend/app/routers/entries.py:87-96, Smart-Journaling-System:backend/app/services/ai_service.py:30-89, Smart-Journaling-System:Module/api/routes/analyze.py:54-74; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 4470 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-03 / vi — PASS

- Câu hỏi: Khi gọi POST /api/entries/{id}/analyze thì backend xử lý những bước nào?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 5266 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 4
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 2148 ms): client/src/pages/Journaling.jsx:98-130 0.815 (+), backend/app/routers/entries.py:87-96 0.534 (+), Module/src/preprocess.py:5-33 0.291 (−), backend/app/services/ai_service.py:30-89 0.515 (+), client/src/pages/Journaling.jsx:71-130 0.291 (−), backend/app/routers/entries.py:99-106 0.492 (+), Module/api/services/module1.py:1-32 0.290 (−), Module/api/routes/assess.py:27-38 0.289 (−)
- Citation: Smart-Journaling-System:backend/app/routers/entries.py:87-96, Smart-Journaling-System:backend/app/services/ai_service.py:30-89; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 3115 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-04 / en — FAIL

- Câu hỏi: When is a user's mental health condition marked as confirmed?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 3731 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 6
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 949 ms): backend/app/routers/trends.py:70-92 0.771 (+), backend/app/schemas/trends.py:86-89 0.758 (+), client/src/pages/Trends.jsx:351-410 0.723 (+), backend/app/models/user_condition.py:9-51 0.725 (+), backend/app/services/condition_service.py:1-182 0.722 (+), client/src/pages/Trends.jsx:360-412 0.283 (−), backend/app/schemas/trends.py:46-74 0.455 (+), backend/app/services/condition_service.py:242-263 0.283 (−)
- Citation: Smart-Journaling-System:backend/app/models/user_condition.py:9-51; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2776 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-04 / vi — FAIL

- Câu hỏi: Khi nào một tình trạng sức khỏe tâm thần của người dùng được đánh dấu confirmed?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 2258 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 1
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 1148 ms): client/src/pages/Trends.jsx:310-369 0.631 (+), backend/seed_demo.py:110-169 0.295 (−), backend/app/routers/trends.py:70-92 0.366 (−), backend/app/models/user_condition.py:9-51 0.358 (−), backend/app/constants.py:1-78 0.295 (−), backend/app/schemas/trends.py:46-74 0.356 (−), Module/api/services/module2.py:74-87 0.293 (−), client/src/pages/Trends.jsx:351-410 0.351 (−)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 1107 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-05 / en — PASS

- Câu hỏi: How is the triggered_emotions list computed and which emotion labels are excluded?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2790 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 4
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 989 ms): Module/api/services/module1.py:43-55 0.734 (+), Module/inference.py:25-84 0.726 (+), backend/app/constants.py:1-78 0.479 (+), backend/app/schemas/trends.py:41-43 0.453 (+), Module/api/routes/analyze.py:36-51 0.288 (−), backend/app/services/condition_service.py:242-263 0.285 (−), backend/app/services/condition_service.py:333-392 0.284 (−), backend/app/services/ai_service.py:1-29 0.443 (−)
- Citation: Smart-Journaling-System:Module/api/services/module1.py:43-55; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1798 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-05 / vi — FAIL

- Câu hỏi: Danh sách triggered_emotions được tính như thế nào và những nhãn cảm xúc nào bị loại?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 6164 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 2
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 2912 ms): backend/app/constants.py:1-78 0.712 (+), Module/api/services/module1.py:43-55 0.650 (+), backend/app/schemas/trends.py:34-38 0.379 (−), Module/api/services/module2.py:74-87 0.294 (−), Module/src/preprocess.py:5-33 0.294 (−), Module/inference.py:25-84 0.362 (−), backend/app/schemas/trends.py:41-43 0.360 (−), backend/app/services/ai_service.py:1-29 0.359 (−)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 3249 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-06 / en — PASS

- Câu hỏi: How does an admin deactivate a user, and is self-deactivation prevented?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2825 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 2
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 1282 ms): backend/app/services/admin_service.py:93-114 0.758 (+), backend/app/services/condition_service.py:333-392 0.281 (−), backend/app/routers/admin.py:41-47 0.464 (+), backend/app/services/condition_service.py:1-182 0.277 (−), client/src/pages/admin/AdminDashboard.jsx:64-71 0.416 (−), backend/app/services/condition_service.py:183-211 0.277 (−), backend/app/routers/trends.py:70-92 0.276 (−), client/src/pages/admin/AdminDashboard.jsx:172-231 0.388 (−)
- Citation: Smart-Journaling-System:backend/app/routers/admin.py:41-47, Smart-Journaling-System:backend/app/services/admin_service.py:93-114; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1539 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-06 / vi — PASS

- Câu hỏi: Admin vô hiệu hóa một người dùng như thế nào, có chặn tự vô hiệu hóa chính mình không?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2428 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 1
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 1013 ms): backend/app/services/admin_service.py:93-114 0.716 (+), backend/app/routers/admin.py:41-47 0.369 (−), backend/seed_demo.py:110-169 0.295 (−), backend/app/constants.py:1-78 0.294 (−), client/src/pages/admin/AdminDashboard.jsx:172-231 0.316 (−), backend/app/routers/auth.py:42-48 0.316 (−), backend/seed_demo.py:60-119 0.294 (−), client/src/pages/admin/AdminDashboard.jsx:151-210 0.310 (−)
- Citation: Smart-Journaling-System:backend/app/services/admin_service.py:93-114; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1413 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-07 / en — FAIL

- Câu hỏi: What are the trends endpoints and what data does each one return?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 5571 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 2
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 3180 ms): backend/app/routers/trends.py:1-34 0.743 (+), client/src/pages/Trends.jsx:101-160 0.690 (+), backend/app/services/condition_service.py:1-182 0.276 (−), backend/app/services/condition_service.py:242-263 0.274 (−), client/src/pages/Trends.jsx:110-169 0.444 (−), backend/app/services/condition_service.py:333-392 0.271 (−), backend/app/schemas/trends.py:41-43 0.422 (−), backend/app/services/condition_service.py:270-326 0.271 (−)
- Citation: Smart-Journaling-System:backend/app/routers/trends.py:1-34, Smart-Journaling-System:client/src/pages/Trends.jsx:101-160; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2387 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-07 / vi — FAIL

- Câu hỏi: Các endpoint thống kê xu hướng (trends) gồm những gì và mỗi endpoint trả về dữ liệu gì?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 2969 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 1
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 727 ms): client/src/pages/Trends.jsx:160-219 0.665 (+), backend/app/seed.py:1-57 0.293 (−), backend/app/routers/trends.py:1-34 0.449 (−), Module/src/preprocess.py:5-33 0.293 (−), client/src/pages/Trends.jsx:110-169 0.437 (−), backend/app/constants.py:1-78 0.291 (−), backend/app/schemas/admin.py:6-12 0.402 (−), backend/seed_demo.py:110-169 0.291 (−)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 2238 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-08 / en — PASS

- Câu hỏi: How does the backend authenticate a user from the token on each request, and when does it return 401 or 403?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 3392 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 3
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 1598 ms): backend/app/routers/auth.py:22-39 0.691 (+), backend/app/routers/auth.py:70-80 0.680 (+), client/src/api/client.js:1-24 0.678 (+), client/src/context/AuthContext.jsx:6-41 0.399 (−), backend/app/services/condition_service.py:333-392 0.285 (−), client/src/context/AuthContext.jsx:1-45 0.388 (−), backend/app/services/condition_service.py:1-182 0.284 (−), backend/app/routers/auth.py:1-21 0.284 (−)
- Citation: Smart-Journaling-System:backend/app/routers/auth.py:22-39, Smart-Journaling-System:backend/app/routers/auth.py:70-80, Smart-Journaling-System:client/src/api/client.js:1-24; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1792 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-08 / vi — FAIL

- Câu hỏi: Backend xác thực người dùng từ token trong mỗi request như thế nào, khi nào trả lỗi 401 hoặc 403?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 1406 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 1405 ms): backend/app/routers/auth.py:22-39 0.442 (−), backend/seed_demo.py:110-169 0.294 (−), backend/app/routers/auth.py:70-80 0.422 (−), backend/seed_demo.py:60-119 0.293 (−), backend/app/constants.py:1-78 0.293 (−), client/src/context/AuthContext.jsx:19-24 0.402 (−), Module/api/routes/assess.py:27-38 0.292 (−), client/src/api/client.js:1-24 0.390 (−)
- Citation: không; Code Viewer mở đúng: None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-09 / en — PASS

- Câu hỏi: What are the backend's default settings for the database, access token lifetime and the Module-1 address?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2443 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 2
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 712 ms): backend/app/config.py:4-13 0.741 (+), backend/app/schemas/user.py:41-43 0.632 (+), backend/app/services/auth_service.py:21-26 0.284 (−), backend/app/models/user_condition.py:9-51 0.284 (−), backend/app/config.py:1-3 0.381 (−), backend/app/main.py:1-40 0.355 (−), backend/app/services/condition_service.py:1-182 0.283 (−), backend/app/schemas/user.py:51-52 0.340 (−)
- Citation: Smart-Journaling-System:backend/app/config.py:4-13; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1728 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-09 / vi — FAIL

- Câu hỏi: Cấu hình mặc định của backend dùng cơ sở dữ liệu nào, access token hết hạn sau bao lâu và gọi Module-1 ở địa chỉ nào?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 2202 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 2201 ms): backend/seed_demo.py:110-169 0.294 (−), backend/app/config.py:4-13 0.417 (−), Module/src/preprocess.py:5-33 0.294 (−), backend/app/main.py:1-40 0.361 (−), backend/seed_demo.py:60-119 0.293 (−), backend/app/schemas/user.py:41-43 0.345 (−), backend/app/constants.py:1-78 0.293 (−), client/src/context/AuthContext.jsx:19-24 0.338 (−)
- Citation: không; Code Viewer mở đúng: None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-10 / en — PASS

- Câu hỏi: Where is an uploaded user avatar stored and what limits apply to it?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2846 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 5
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 750 ms): backend/app/services/user_service.py:37-62 0.782 (+), backend/app/routers/users.py:47-54 0.706 (+), backend/app/routers/users.py:57-62 0.647 (+), backend/app/services/user_service.py:65-72 0.647 (+), backend/app/services/condition_service.py:242-263 0.286 (−), client/src/pages/Settings.jsx:322-330 0.461 (+), backend/app/services/condition_service.py:333-392 0.274 (−), backend/app/services/user_service.py:1-13 0.395 (−)
- Citation: Smart-Journaling-System:backend/app/services/user_service.py:37-62, Smart-Journaling-System:backend/app/routers/users.py:47-54, Smart-Journaling-System:client/src/pages/Settings.jsx:322-330, Smart-Journaling-System:backend/app/routers/users.py:57-62, Smart-Journaling-System:backend/app/services/user_service.py:65-72; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2092 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-10 / vi — FAIL

- Câu hỏi: Ảnh đại diện người dùng tải lên được lưu ở đâu và bị giới hạn những gì?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 728 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 726 ms): backend/seed_demo.py:110-169 0.295 (−), backend/app/services/user_service.py:37-62 0.378 (−), backend/seed_demo.py:60-119 0.293 (−), client/src/pages/Settings.jsx:322-330 0.343 (−), backend/app/services/user_service.py:1-13 0.332 (−), backend/app/constants.py:1-78 0.293 (−), backend/app/seed.py:1-57 0.292 (−), backend/app/routers/users.py:1-15 0.313 (−)
- Citation: không; Code Viewer mở đúng: None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-11 / en — PASS

- Câu hỏi: How does the get_streak function compute the consecutive journaling day streak?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 4745 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 5
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 2116 ms): backend/app/services/condition_service.py:218-234 0.829 (+), backend/app/routers/trends.py:44-49 0.811 (+), backend/app/services/trends_service.py:49-104 0.804 (+), backend/app/schemas/trends.py:17-21 0.548 (+), backend/app/services/condition_service.py:270-326 0.284 (−), backend/app/services/condition_service.py:333-392 0.273 (−), client/src/pages/Trends.jsx:260-319 0.465 (+), Module/api/services/module2.py:61-71 0.273 (−)
- Citation: Smart-Journaling-System:backend/app/services/trends_service.py:49-104, Smart-Journaling-System:backend/app/schemas/trends.py:17-21, Smart-Journaling-System:backend/app/routers/trends.py:44-49; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2626 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-11 / vi — PASS

- Câu hỏi: Hàm get_streak tính chuỗi ngày viết nhật ký liên tiếp như thế nào?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 5351 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 6
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 1491 ms): client/src/pages/Trends.jsx:260-319 0.744 (+), client/src/pages/Trends.jsx:251-310 0.727 (+), backend/app/schemas/trends.py:17-21 0.505 (+), backend/app/routers/trends.py:44-49 0.503 (+), backend/app/constants.py:1-78 0.292 (−), backend/app/services/condition_service.py:218-234 0.493 (+), backend/app/services/trends_service.py:49-104 0.467 (+), client/src/pages/Settings.jsx:84-124 0.292 (−)
- Citation: Smart-Journaling-System:backend/app/services/trends_service.py:49-104, Smart-Journaling-System:backend/app/schemas/trends.py:17-21, Smart-Journaling-System:backend/app/routers/trends.py:44-49, Smart-Journaling-System:backend/app/services/condition_service.py:218-234; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 3857 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-12 / en — PASS

- Câu hỏi: Where is sending the password reset email implemented?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 1554 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 2
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 1017 ms): client/src/pages/Login.jsx:18-36 0.588 (+), backend/app/services/auth_service.py:52-60 0.593 (+), backend/app/schemas/user.py:46-48 0.343 (−), backend/app/services/condition_service.py:242-263 0.277 (−), client/src/pages/Login.jsx:101-147 0.337 (−), client/src/context/AuthContext.jsx:26-29 0.273 (−), client/src/context/AuthContext.jsx:19-24 0.330 (−), client/src/context/AuthContext.jsx:6-41 0.271 (−)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 535 ms lỗi=None
- Đánh giá: ngoài phạm vi: no_evidence, không citation

### SJS-12 / vi — PASS

- Câu hỏi: Hệ thống gửi email đặt lại mật khẩu được cài đặt ở đâu?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 4944 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 2
- Truy xuất Smart-Journaling-System (rerank=False, provider=None, 3575 ms): client/src/pages/Settings.jsx:101-160 0.509 (+), client/src/pages/Settings.jsx:151-210 0.512 (+), backend/app/schemas/user.py:46-48 0.252 (−), backend/seed_demo.py:60-119 0.291 (−), backend/app/routers/auth.py:70-80 0.242 (−), backend/seed_demo.py:110-169 0.290 (−), backend/app/seed.py:1-57 0.288 (−), client/src/context/AuthContext.jsx:19-24 0.241 (−)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 1367 ms lỗi=None
- Đánh giá: ngoài phạm vi: no_evidence, không citation

## SJS, rerank ON (`sjs_rerank_on`)

### SJS-01 / en — PASS

- Câu hỏi: Which routers does the backend have and what is each router responsible for?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 4105 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 653 ms): backend/app/main.py:1-40 0.745 (+), backend/app/routers/entries.py:1-17 0.644 (+), backend/app/routers/admin.py:1-21 0.639 (+), backend/app/routers/users.py:1-15 0.638 (+), backend/app/routers/categories.py:1-15 0.635 (+), backend/app/routers/trends.py:1-34 0.599 (+), backend/app/routers/categories.py:34-47 0.560 (+), backend/app/routers/entries.py:18-44 0.559 (+)
- Citation: Smart-Journaling-System:backend/app/main.py:1-40, Smart-Journaling-System:backend/app/routers/entries.py:1-17, Smart-Journaling-System:backend/app/routers/admin.py:1-21, Smart-Journaling-System:backend/app/routers/users.py:1-15, Smart-Journaling-System:backend/app/routers/categories.py:1-15, Smart-Journaling-System:backend/app/routers/trends.py:1-34, Smart-Journaling-System:backend/app/routers/entries.py:18-44, Smart-Journaling-System:backend/app/routers/categories.py:34-47; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 3450 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-01 / vi — PASS

- Câu hỏi: Backend có những router nào và mỗi router phụ trách việc gì?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 3513 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 7
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 751 ms): backend/app/main.py:1-40 0.711 (+), backend/app/routers/trends.py:1-34 0.561 (+), backend/app/routers/auth.py:70-80 0.523 (+), Module/api/main.py:1-31 0.519 (+), client/src/App.js:25-54 0.499 (+), Module/api/routes/analyze.py:1-14 0.465 (+), Module/api/routes/assess.py:1-8 0.458 (+), Module/api/routes/assess.py:27-38 0.448 (−)
- Citation: Smart-Journaling-System:backend/app/main.py:1-40, Smart-Journaling-System:backend/app/routers/auth.py:70-80, Smart-Journaling-System:backend/app/routers/trends.py:1-34, Smart-Journaling-System:Module/api/main.py:1-31; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2758 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-02 / en — PASS

- Câu hỏi: How does the create_access_token function create a token?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2754 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 1019 ms): backend/app/services/auth_service.py:21-26 0.896 (+), backend/app/routers/auth.py:70-80 0.688 (+), backend/app/routers/auth.py:1-21 0.574 (+), client/src/context/AuthContext.jsx:1-45 0.486 (+), backend/app/services/auth_service.py:1-12 0.475 (+), client/src/context/AuthContext.jsx:6-41 0.475 (+), backend/app/schemas/user.py:41-43 0.467 (+), client/src/context/AuthContext.jsx:19-24 0.465 (+)
- Citation: Smart-Journaling-System:backend/app/services/auth_service.py:21-26, Smart-Journaling-System:backend/app/services/auth_service.py:1-12; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1732 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-02 / vi — PASS

- Câu hỏi: Hàm create_access_token tạo token như thế nào?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2526 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 729 ms): backend/app/services/auth_service.py:21-26 0.840 (+), backend/app/routers/auth.py:70-80 0.659 (+), backend/app/routers/auth.py:1-21 0.542 (+), backend/app/schemas/user.py:41-43 0.476 (+), client/src/context/AuthContext.jsx:1-45 0.467 (+), client/src/context/AuthContext.jsx:19-24 0.459 (+), client/src/context/AuthContext.jsx:6-41 0.456 (+), client/src/api/client.js:1-24 0.450 (+)
- Citation: Smart-Journaling-System:backend/app/services/auth_service.py:21-26, Smart-Journaling-System:backend/app/routers/auth.py:70-80; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1793 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-03 / en — PASS

- Câu hỏi: What steps does the backend take when POST /api/entries/{id}/analyze is called?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 4745 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 1474 ms): backend/app/routers/entries.py:87-96 0.840 (+), backend/app/services/ai_service.py:30-89 0.823 (+), client/src/pages/Journaling.jsx:98-130 0.752 (+), client/src/pages/Journaling.jsx:71-130 0.747 (+), client/src/pages/Journaling.jsx:101-160 0.734 (+), Module/api/routes/analyze.py:54-74 0.580 (+), backend/app/routers/entries.py:99-106 0.523 (+), backend/app/services/ai_service.py:121-142 0.500 (+)
- Citation: Smart-Journaling-System:backend/app/routers/entries.py:87-96, Smart-Journaling-System:backend/app/services/ai_service.py:30-89, Smart-Journaling-System:Module/api/routes/analyze.py:54-74, Smart-Journaling-System:backend/app/services/ai_service.py:121-142; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 3258 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-03 / vi — FAIL

- Câu hỏi: Khi gọi POST /api/entries/{id}/analyze thì backend xử lý những bước nào?
- Focus: không. HTTP 504, executionStatus `None`, answerStatus `None`, fallback `None` / `None`, latency RAG None ms
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 773 ms): backend/app/routers/entries.py:87-96 0.799 (+), backend/app/services/ai_service.py:30-89 0.772 (+), client/src/pages/Journaling.jsx:98-130 0.746 (+), client/src/pages/Journaling.jsx:71-130 0.742 (+), client/src/pages/Journaling.jsx:101-160 0.726 (+), Module/api/routes/analyze.py:54-74 0.556 (+), backend/app/routers/entries.py:99-106 0.553 (+), backend/app/routers/entries.py:1-17 0.520 (+)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 59264 ms lỗi=ReadTimeout
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-04 / en — PASS

- Câu hỏi: When is a user's mental health condition marked as confirmed?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2802 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 1326 ms): backend/app/models/user_condition.py:9-51 0.745 (+), client/src/pages/Trends.jsx:310-369 0.730 (+), client/src/pages/Trends.jsx:49-108 0.726 (+), backend/app/schemas/trends.py:46-74 0.720 (+), backend/alembic/versions/a3f8b2e1d9c4_add_user_conditions_table.py:20-36 0.718 (+), backend/app/services/condition_service.py:483-527 0.717 (+), backend/app/services/condition_service.py:433-492 0.697 (+), client/src/pages/Trends.jsx:151-210 0.672 (+)
- Citation: Smart-Journaling-System:backend/app/models/user_condition.py:9-51, Smart-Journaling-System:backend/app/services/condition_service.py:433-492, Smart-Journaling-System:backend/app/services/condition_service.py:483-527; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1471 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-04 / vi — FAIL

- Câu hỏi: Khi nào một tình trạng sức khỏe tâm thần của người dùng được đánh dấu confirmed?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 3316 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 1279 ms): client/src/pages/Trends.jsx:310-369 0.746 (+), client/src/pages/Trends.jsx:49-108 0.682 (+), backend/app/models/user_condition.py:9-51 0.681 (+), client/src/pages/Trends.jsx:151-210 0.676 (+), client/src/pages/Trends.jsx:351-410 0.664 (+), backend/app/services/condition_service.py:483-527 0.660 (+), client/src/pages/Trends.jsx:360-412 0.654 (+), backend/app/services/condition_service.py:433-492 0.631 (+)
- Citation: Smart-Journaling-System:backend/app/models/user_condition.py:9-51, Smart-Journaling-System:backend/app/services/condition_service.py:483-527; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2033 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-05 / en — PASS

- Câu hỏi: How is the triggered_emotions list computed and which emotion labels are excluded?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2693 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 845 ms): Module/api/services/module1.py:43-55 0.755 (+), Module/api/routes/analyze.py:36-51 0.595 (+), Module/inference.py:75-117 0.549 (+), Module/api/services/module1.py:1-32 0.534 (+), Module/inference.py:1-24 0.524 (+), Module/inference.py:25-84 0.516 (+), backend/app/services/trends_service.py:146-169 0.513 (+), backend/app/services/ai_service.py:30-89 0.507 (+)
- Citation: Smart-Journaling-System:Module/api/services/module1.py:43-55, Smart-Journaling-System:Module/api/services/module1.py:1-32; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1844 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-05 / vi — PASS

- Câu hỏi: Danh sách triggered_emotions được tính như thế nào và những nhãn cảm xúc nào bị loại?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2711 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 893 ms): Module/api/services/module1.py:43-55 0.805 (+), Module/api/routes/analyze.py:36-51 0.650 (+), Module/api/services/module1.py:1-32 0.564 (+), client/src/pages/Journaling.jsx:1-60 0.544 (+), backend/app/services/ai_service.py:1-29 0.538 (+), Module/inference.py:75-117 0.535 (+), backend/app/constants.py:1-78 0.534 (+), Module/inference.py:1-24 0.518 (+)
- Citation: Smart-Journaling-System:Module/api/services/module1.py:43-55, Smart-Journaling-System:Module/api/services/module1.py:1-32; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1814 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-06 / en — PASS

- Câu hỏi: How does an admin deactivate a user, and is self-deactivation prevented?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2134 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 3
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 807 ms): backend/app/services/admin_service.py:93-114 0.659 (+), backend/app/routers/admin.py:41-47 0.498 (+), client/src/pages/admin/AdminDashboard.jsx:64-71 0.458 (+), client/src/pages/admin/AdminDashboard.jsx:51-110 0.430 (−), client/src/pages/admin/AdminDashboard.jsx:22-81 0.424 (−), backend/app/routers/admin.py:1-21 0.423 (−), client/src/pages/admin/AdminDashboard.jsx:172-231 0.415 (−), backend/app/services/admin_service.py:1-16 0.392 (−)
- Citation: Smart-Journaling-System:client/src/pages/admin/AdminDashboard.jsx:64-71, Smart-Journaling-System:backend/app/routers/admin.py:41-47, Smart-Journaling-System:backend/app/services/admin_service.py:93-114; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1323 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-06 / vi — PASS

- Câu hỏi: Admin vô hiệu hóa một người dùng như thế nào, có chặn tự vô hiệu hóa chính mình không?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 3845 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 1663 ms): backend/app/services/admin_service.py:93-114 0.913 (+), backend/app/routers/admin.py:41-47 0.671 (+), client/src/pages/admin/AdminDashboard.jsx:172-231 0.648 (+), client/src/pages/admin/AdminDashboard.jsx:64-71 0.630 (+), client/src/pages/admin/AdminDashboard.jsx:151-210 0.580 (+), client/src/pages/admin/AdminDashboard.jsx:22-81 0.516 (+), backend/app/routers/auth.py:22-39 0.481 (+), backend/app/routers/admin.py:1-21 0.469 (+)
- Citation: Smart-Journaling-System:client/src/pages/admin/AdminDashboard.jsx:64-71, Smart-Journaling-System:client/src/pages/admin/AdminDashboard.jsx:172-231, Smart-Journaling-System:backend/app/routers/admin.py:41-47, Smart-Journaling-System:backend/app/services/admin_service.py:93-114, Smart-Journaling-System:backend/app/routers/auth.py:22-39; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2177 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-07 / en — PASS

- Câu hỏi: What are the trends endpoints and what data does each one return?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 4438 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 765 ms): client/src/pages/Trends.jsx:101-160 0.684 (+), client/src/pages/Trends.jsx:110-169 0.670 (+), backend/app/routers/trends.py:1-34 0.642 (+), backend/app/routers/trends.py:61-67 0.592 (+), backend/app/routers/trends.py:35-41 0.587 (+), backend/app/routers/trends.py:44-49 0.579 (+), backend/app/routers/trends.py:52-58 0.578 (+), backend/app/services/trends_service.py:26-46 0.538 (+)
- Citation: Smart-Journaling-System:backend/app/routers/trends.py:1-34, Smart-Journaling-System:backend/app/routers/trends.py:35-41, Smart-Journaling-System:backend/app/services/trends_service.py:26-46, Smart-Journaling-System:backend/app/routers/trends.py:44-49, Smart-Journaling-System:backend/app/routers/trends.py:52-58, Smart-Journaling-System:client/src/pages/Trends.jsx:101-160, Smart-Journaling-System:backend/app/routers/trends.py:61-67; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 3669 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-07 / vi — PASS

- Câu hỏi: Các endpoint thống kê xu hướng (trends) gồm những gì và mỗi endpoint trả về dữ liệu gì?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 4314 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 833 ms): client/src/pages/Trends.jsx:110-169 0.682 (+), client/src/pages/Trends.jsx:101-160 0.666 (+), backend/app/routers/trends.py:1-34 0.640 (+), backend/app/routers/trends.py:44-49 0.619 (+), backend/app/routers/trends.py:52-58 0.603 (+), backend/app/routers/trends.py:61-67 0.602 (+), backend/app/services/trends_service.py:1-18 0.562 (+), backend/app/schemas/trends.py:17-21 0.520 (+)
- Citation: Smart-Journaling-System:backend/app/routers/trends.py:1-34, Smart-Journaling-System:backend/app/routers/trends.py:44-49, Smart-Journaling-System:backend/app/schemas/trends.py:17-21, Smart-Journaling-System:backend/app/routers/trends.py:52-58, Smart-Journaling-System:backend/app/routers/trends.py:61-67, Smart-Journaling-System:client/src/pages/Trends.jsx:110-169, Smart-Journaling-System:client/src/pages/Trends.jsx:101-160; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 3477 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-08 / en — PASS

- Câu hỏi: How does the backend authenticate a user from the token on each request, and when does it return 401 or 403?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 3670 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 1271 ms): backend/app/routers/auth.py:22-39 0.760 (+), client/src/api/client.js:1-24 0.637 (+), backend/app/routers/auth.py:70-80 0.603 (+), backend/app/services/auth_service.py:29-37 0.554 (+), backend/app/routers/auth.py:1-21 0.522 (+), client/src/context/AuthContext.jsx:1-45 0.490 (+), backend/app/routers/auth.py:42-48 0.481 (+), backend/app/services/auth_service.py:1-12 0.478 (+)
- Citation: Smart-Journaling-System:backend/app/routers/auth.py:22-39, Smart-Journaling-System:backend/app/routers/auth.py:1-21, Smart-Journaling-System:backend/app/services/auth_service.py:29-37, Smart-Journaling-System:backend/app/routers/auth.py:42-48, Smart-Journaling-System:backend/app/routers/auth.py:70-80, Smart-Journaling-System:client/src/api/client.js:1-24; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2396 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-08 / vi — PASS

- Câu hỏi: Backend xác thực người dùng từ token trong mỗi request như thế nào, khi nào trả lỗi 401 hoặc 403?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 6034 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 758 ms): backend/app/routers/auth.py:22-39 0.774 (+), client/src/api/client.js:1-24 0.667 (+), backend/app/routers/auth.py:70-80 0.613 (+), backend/app/services/auth_service.py:29-37 0.529 (+), backend/app/routers/auth.py:42-48 0.495 (+), backend/app/routers/auth.py:1-21 0.473 (+), client/src/context/AuthContext.jsx:1-45 0.469 (+), client/src/context/AuthContext.jsx:6-41 0.452 (+)
- Citation: Smart-Journaling-System:backend/app/routers/auth.py:22-39, Smart-Journaling-System:backend/app/routers/auth.py:1-21, Smart-Journaling-System:client/src/api/client.js:1-24, Smart-Journaling-System:backend/app/services/auth_service.py:29-37, Smart-Journaling-System:backend/app/routers/auth.py:42-48, Smart-Journaling-System:backend/app/routers/auth.py:70-80; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 5272 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-09 / en — PASS

- Câu hỏi: What are the backend's default settings for the database, access token lifetime and the Module-1 address?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2121 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 4
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 947 ms): backend/app/config.py:4-13 0.894 (+), backend/app/services/auth_service.py:21-26 0.501 (+), backend/app/services/ai_service.py:30-89 0.463 (+), backend/app/database.py:1-10 0.455 (+), backend/app/main.py:1-40 0.435 (−), backend/app/services/auth_service.py:1-12 0.420 (−), backend/app/routers/auth.py:1-21 0.414 (−), backend/seed_demo.py:1-24 0.396 (−)
- Citation: Smart-Journaling-System:backend/app/config.py:4-13, Smart-Journaling-System:backend/app/services/auth_service.py:21-26; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1170 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-09 / vi — PASS

- Câu hỏi: Cấu hình mặc định của backend dùng cơ sở dữ liệu nào, access token hết hạn sau bao lâu và gọi Module-1 ở địa chỉ nào?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2164 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 2
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 867 ms): backend/app/config.py:4-13 0.911 (+), Module/api/services/module1.py:1-32 0.451 (+), backend/app/database.py:1-10 0.440 (−), backend/app/main.py:1-40 0.437 (−), backend/app/routers/auth.py:22-39 0.417 (−), backend/app/routers/auth.py:70-80 0.398 (−), client/src/context/AuthContext.jsx:6-41 0.396 (−), backend/app/services/auth_service.py:1-12 0.391 (−)
- Citation: Smart-Journaling-System:backend/app/config.py:4-13; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1293 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-10 / en — PASS

- Câu hỏi: Where is an uploaded user avatar stored and what limits apply to it?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2050 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 756 ms): backend/app/services/user_service.py:37-62 0.798 (+), backend/app/config.py:4-13 0.564 (+), backend/app/routers/users.py:47-54 0.533 (+), client/src/pages/Settings.jsx:280-339 0.519 (+), client/src/pages/Settings.jsx:301-360 0.512 (+), client/src/pages/Settings.jsx:17-76 0.498 (+), client/src/pages/Settings.jsx:1-60 0.490 (+), client/src/pages/Settings.jsx:322-330 0.486 (+)
- Citation: Smart-Journaling-System:backend/app/services/user_service.py:37-62, Smart-Journaling-System:backend/app/config.py:4-13, Smart-Journaling-System:backend/app/routers/users.py:47-54, Smart-Journaling-System:client/src/pages/Settings.jsx:322-330; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1291 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-10 / vi — PASS

- Câu hỏi: Ảnh đại diện người dùng tải lên được lưu ở đâu và bị giới hạn những gì?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 3535 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 778 ms): backend/app/services/user_service.py:37-62 0.821 (+), client/src/pages/Settings.jsx:280-339 0.647 (+), client/src/pages/Settings.jsx:301-360 0.599 (+), backend/app/config.py:4-13 0.583 (+), client/src/pages/Settings.jsx:17-76 0.575 (+), client/src/pages/Settings.jsx:322-330 0.559 (+), client/src/pages/Settings.jsx:1-60 0.556 (+), backend/app/routers/users.py:47-54 0.521 (+)
- Citation: Smart-Journaling-System:backend/app/services/user_service.py:37-62, Smart-Journaling-System:backend/app/config.py:4-13, Smart-Journaling-System:client/src/pages/Settings.jsx:17-76, Smart-Journaling-System:backend/app/routers/users.py:47-54; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2753 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-11 / en — PASS

- Câu hỏi: How does the get_streak function compute the consecutive journaling day streak?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 4345 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 716 ms): backend/app/services/trends_service.py:49-104 0.883 (+), backend/app/services/condition_service.py:218-234 0.668 (+), backend/app/routers/trends.py:44-49 0.520 (+), client/src/pages/Trends.jsx:260-319 0.498 (+), backend/app/services/condition_service.py:333-392 0.494 (+), client/src/pages/Trends.jsx:251-310 0.483 (+), backend/app/services/condition_service.py:270-326 0.468 (+), backend/app/models/user_condition.py:9-51 0.458 (+)
- Citation: Smart-Journaling-System:backend/app/services/trends_service.py:49-104, Smart-Journaling-System:backend/app/routers/trends.py:44-49, Smart-Journaling-System:client/src/pages/Trends.jsx:260-319, Smart-Journaling-System:client/src/pages/Trends.jsx:251-310; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 3626 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-11 / vi — PASS

- Câu hỏi: Hàm get_streak tính chuỗi ngày viết nhật ký liên tiếp như thế nào?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 5245 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 808 ms): backend/app/services/trends_service.py:49-104 0.870 (+), client/src/pages/Trends.jsx:260-319 0.730 (+), client/src/pages/Trends.jsx:251-310 0.683 (+), backend/app/routers/trends.py:44-49 0.611 (+), backend/app/services/condition_service.py:218-234 0.587 (+), client/src/pages/Trends.jsx:210-269 0.579 (+), client/src/pages/Settings.jsx:84-124 0.554 (+), client/src/pages/Settings.jsx:101-160 0.526 (+)
- Citation: Smart-Journaling-System:backend/app/services/trends_service.py:49-104; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 4433 ms lỗi=None
- Đánh giá: answered + ít nhất một citation trùng khoảng đáp án ghi trước

### SJS-12 / en — PASS

- Câu hỏi: Where is sending the password reset email implemented?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 683 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 681 ms): client/src/context/AuthContext.jsx:1-45 0.423 (−), backend/app/services/auth_service.py:1-12 0.422 (−), backend/seed_demo.py:1-24 0.416 (−), client/src/pages/Login.jsx:5-64 0.412 (−), client/src/context/AuthContext.jsx:6-41 0.411 (−), client/src/pages/Login.jsx:1-60 0.411 (−), backend/app/routers/auth.py:51-67 0.398 (−), backend/app/routers/auth.py:70-80 0.396 (−)
- Citation: không; Code Viewer mở đúng: None
- Đánh giá: ngoài phạm vi: no_evidence, không citation

### SJS-12 / vi — PASS

- Câu hỏi: Hệ thống gửi email đặt lại mật khẩu được cài đặt ở đâu?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `no_evidence`, fallback `False` / `None`, latency RAG 892 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_no_evidence`, evidence 0
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 890 ms): client/src/pages/Login.jsx:5-64 0.398 (−), client/src/pages/Login.jsx:55-114 0.396 (−), backend/app/routers/auth.py:70-80 0.395 (−), client/src/context/AuthContext.jsx:19-24 0.394 (−), backend/app/services/auth_service.py:52-60 0.394 (−), client/src/pages/Login.jsx:51-110 0.389 (−), client/src/pages/Login.jsx:18-36 0.386 (−), client/src/pages/Settings.jsx:146-176 0.370 (−)
- Citation: không; Code Viewer mở đúng: None
- Đánh giá: ngoài phạm vi: no_evidence, không citation

## SJS, rerank ON, chạy lại (`sjs_rerank_on_retry`)

### SJS-03 / vi — PASS

- Câu hỏi: Khi gọi POST /api/entries/{id}/analyze thì backend xử lý những bước nào?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 4339 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 1224 ms): backend/app/routers/entries.py:87-96 0.799 (+), backend/app/services/ai_service.py:30-89 0.772 (+), client/src/pages/Journaling.jsx:98-130 0.746 (+), client/src/pages/Journaling.jsx:71-130 0.742 (+), client/src/pages/Journaling.jsx:101-160 0.726 (+), Module/api/routes/analyze.py:54-74 0.556 (+), backend/app/routers/entries.py:99-106 0.553 (+), backend/app/routers/entries.py:1-17 0.520 (+)
- Citation: Smart-Journaling-System:backend/app/routers/entries.py:87-96, Smart-Journaling-System:backend/app/services/ai_service.py:30-89, Smart-Journaling-System:Module/api/routes/analyze.py:54-74; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 3107 ms lỗi=None
- Đánh giá: retry

### SJS-04 / vi — FAIL

- Câu hỏi: Khi nào một tình trạng sức khỏe tâm thần của người dùng được đánh dấu confirmed?
- Focus: không. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2411 ms
- Nguồn Smart-Journaling-System: focused=False, fallback=False, outcome `searched_with_evidence`, evidence 8
- Truy xuất Smart-Journaling-System (rerank=True, provider=openrouter, 1291 ms): client/src/pages/Trends.jsx:310-369 0.746 (+), client/src/pages/Trends.jsx:49-108 0.682 (+), backend/app/models/user_condition.py:9-51 0.681 (+), client/src/pages/Trends.jsx:151-210 0.676 (+), client/src/pages/Trends.jsx:351-410 0.664 (+), backend/app/services/condition_service.py:483-527 0.660 (+), client/src/pages/Trends.jsx:360-412 0.654 (+), backend/app/services/condition_service.py:433-492 0.631 (+)
- Citation: Smart-Journaling-System:backend/app/models/user_condition.py:9-51, Smart-Journaling-System:backend/app/services/condition_service.py:483-527; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 1117 ms lỗi=None
- Đánh giá: retry

## E09, rerank ON, timeout lượt sinh fallback (`e09_on_timeout`)

### E09_try0 / en — PASS

- Câu hỏi: How does the Python client get total_after_discount from the API?
- Focus: d40-orders-api. HTTP 201, executionStatus `partial`, answerStatus `no_evidence`, fallback `True` / `focused_generation_no_evidence`, latency RAG 2433 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 2
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 669 ms): api/main.py:13-20 0.812 (+), api/main.py:5-7 0.714 (+), api/main.py:1-4 0.374 (−), api/main.py:23-25 0.331 (−)
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 614 ms): client/orders.py:4-9 0.888 (+), client/orders.py:1-3 0.387 (−)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 1141 ms lỗi=None; fallback 0 ms lỗi=TimeoutError
- Đánh giá: lượt sinh fallback lỗi/timeout: HTTP 201 (Web, RAG 200), partial + no_evidence, không citation

### E09_try0 / vi — PASS

- Câu hỏi: Client Python lấy total_after_discount từ API như thế nào?
- Focus: d40-orders-api. HTTP 201, executionStatus `partial`, answerStatus `no_evidence`, fallback `True` / `focused_generation_no_evidence`, latency RAG 5088 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 2
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 674 ms): api/main.py:13-20 0.820 (+), api/main.py:5-7 0.704 (+), api/main.py:1-4 0.378 (−), api/main.py:23-25 0.326 (−)
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 1051 ms): client/orders.py:4-9 0.897 (+), client/orders.py:1-3 0.394 (−)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 3356 ms lỗi=None; fallback 0 ms lỗi=TimeoutError
- Đánh giá: lượt sinh fallback lỗi/timeout: HTTP 201 (Web, RAG 200), partial + no_evidence, không citation

## E09, rerank ON, lỗi LLM lượt sinh fallback (`e09_on_llm_error`)

### E09_try0 / en — PASS

- Câu hỏi: How does the Python client get total_after_discount from the API?
- Focus: d40-orders-api. HTTP 201, executionStatus `partial`, answerStatus `no_evidence`, fallback `True` / `focused_generation_no_evidence`, latency RAG 2363 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 2
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 555 ms): api/main.py:13-20 0.812 (+), api/main.py:5-7 0.714 (+), api/main.py:1-4 0.374 (−), api/main.py:23-25 0.331 (−)
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 669 ms): client/orders.py:4-9 0.888 (+), client/orders.py:1-3 0.387 (−)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 1130 ms lỗi=None; fallback 0 ms lỗi=LLMError
- Đánh giá: lượt sinh fallback lỗi/timeout: HTTP 201 (Web, RAG 200), partial + no_evidence, không citation

### E09_try0 / vi — N/A

- Câu hỏi: Client Python lấy total_after_discount từ API như thế nào?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 3690 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 2
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `not_searched`, evidence 0
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 733 ms): api/main.py:13-20 0.820 (+), api/main.py:5-7 0.704 (+), api/main.py:1-4 0.378 (−), api/main.py:23-25 0.326 (−)
- Citation: d40-orders-api:api/main.py:13-20, d40-orders-api:api/main.py:5-7; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2954 ms lỗi=None
- Đánh giá: lượt 1 LLM không trả NO_EVIDENCE nên không vào nhánh sinh lại sau fallback

### E09_try1 / vi — PASS

- Câu hỏi: Client Python lấy total_after_discount từ API như thế nào?
- Focus: d40-orders-api. HTTP 201, executionStatus `partial`, answerStatus `no_evidence`, fallback `True` / `focused_generation_no_evidence`, latency RAG 2459 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 2
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=True, provider=openrouter, 615 ms): api/main.py:13-20 0.820 (+), api/main.py:5-7 0.704 (+), api/main.py:1-4 0.378 (−), api/main.py:23-25 0.326 (−)
- Truy xuất d40-orders-client (rerank=True, provider=openrouter, 550 ms): client/orders.py:4-9 0.897 (+), client/orders.py:1-3 0.394 (−)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 1286 ms lỗi=None; fallback 0 ms lỗi=LLMError
- Đánh giá: lượt sinh fallback lỗi/timeout: HTTP 201 (Web, RAG 200), partial + no_evidence, không citation

## E09, rerank OFF, timeout lượt sinh fallback (`e09_off_timeout`)

### E09_try0 / en — PASS

- Câu hỏi: How does the Python client get total_after_discount from the API?
- Focus: d40-orders-api. HTTP 201, executionStatus `partial`, answerStatus `no_evidence`, fallback `True` / `focused_generation_no_evidence`, latency RAG 2604 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 3
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=False, provider=None, 5 ms): api/main.py:13-20 0.755 (+), api/main.py:5-7 0.727 (+), api/main.py:23-25 0.379 (−), api/main.py:1-4 0.524 (+)
- Truy xuất d40-orders-client (rerank=False, provider=None, 4 ms): client/orders.py:4-9 0.788 (+), client/orders.py:1-3 0.404 (−)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 2589 ms lỗi=None; fallback 0 ms lỗi=TimeoutError
- Đánh giá: lượt sinh fallback lỗi/timeout: HTTP 201 (Web, RAG 200), partial + no_evidence, không citation

### E09_try0 / vi — PASS

- Câu hỏi: Client Python lấy total_after_discount từ API như thế nào?
- Focus: d40-orders-api. HTTP 201, executionStatus `partial`, answerStatus `no_evidence`, fallback `True` / `focused_generation_no_evidence`, latency RAG 2576 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 2
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=False, provider=None, 1 ms): api/main.py:13-20 0.748 (+), api/main.py:5-7 0.709 (+), api/main.py:23-25 0.403 (−), api/main.py:1-4 0.410 (−)
- Truy xuất d40-orders-client (rerank=False, provider=None, 5 ms): client/orders.py:4-9 0.773 (+), client/orders.py:1-3 0.450 (−)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 2564 ms lỗi=None; fallback 0 ms lỗi=TimeoutError
- Đánh giá: lượt sinh fallback lỗi/timeout: HTTP 201 (Web, RAG 200), partial + no_evidence, không citation

## E09, rerank OFF, lỗi LLM lượt sinh fallback (`e09_off_llm_error`)

### E09_try0 / en — PASS

- Câu hỏi: How does the Python client get total_after_discount from the API?
- Focus: d40-orders-api. HTTP 201, executionStatus `partial`, answerStatus `no_evidence`, fallback `True` / `focused_generation_no_evidence`, latency RAG 2360 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 3
- Nguồn d40-orders-client: focused=False, fallback=True, outcome `searched_with_evidence`, evidence 1
- Truy xuất d40-orders-api (rerank=False, provider=None, 4 ms): api/main.py:13-20 0.755 (+), api/main.py:5-7 0.727 (+), api/main.py:23-25 0.379 (−), api/main.py:1-4 0.524 (+)
- Truy xuất d40-orders-client (rerank=False, provider=None, 5 ms): client/orders.py:4-9 0.788 (+), client/orders.py:1-3 0.404 (−)
- Citation: không; Code Viewer mở đúng: None
- Lượt sinh: lượt 1 2343 ms lỗi=None; fallback 0 ms lỗi=LLMError
- Đánh giá: lượt sinh fallback lỗi/timeout: HTTP 201 (Web, RAG 200), partial + no_evidence, không citation

### E09_try0 / vi — N/A

- Câu hỏi: Client Python lấy total_after_discount từ API như thế nào?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 4398 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 2
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `not_searched`, evidence 0
- Truy xuất d40-orders-api (rerank=False, provider=None, 2 ms): api/main.py:13-20 0.748 (+), api/main.py:5-7 0.709 (+), api/main.py:23-25 0.403 (−), api/main.py:1-4 0.410 (−)
- Citation: d40-orders-api:api/main.py:13-20, d40-orders-api:api/main.py:5-7; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 4394 ms lỗi=None
- Đánh giá: lượt 1 LLM không trả NO_EVIDENCE nên không vào nhánh sinh lại sau fallback

### E09_try1 / vi — N/A

- Câu hỏi: Client Python lấy total_after_discount từ API như thế nào?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2625 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 2
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `not_searched`, evidence 0
- Truy xuất d40-orders-api (rerank=False, provider=None, 5 ms): api/main.py:13-20 0.748 (+), api/main.py:5-7 0.709 (+), api/main.py:23-25 0.403 (−), api/main.py:1-4 0.410 (−)
- Citation: d40-orders-api:api/main.py:13-20, d40-orders-api:api/main.py:5-7; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2616 ms lỗi=None
- Đánh giá: lượt 1 LLM không trả NO_EVIDENCE nên không vào nhánh sinh lại sau fallback

### E09_try2 / vi — N/A

- Câu hỏi: Client Python lấy total_after_discount từ API như thế nào?
- Focus: d40-orders-api. HTTP 201, executionStatus `completed`, answerStatus `answered`, fallback `False` / `None`, latency RAG 2300 ms
- Nguồn d40-orders-api: focused=True, fallback=False, outcome `searched_with_evidence`, evidence 2
- Nguồn d40-orders-client: focused=False, fallback=False, outcome `not_searched`, evidence 0
- Truy xuất d40-orders-api (rerank=False, provider=None, 3 ms): api/main.py:13-20 0.748 (+), api/main.py:5-7 0.709 (+), api/main.py:23-25 0.403 (−), api/main.py:1-4 0.410 (−)
- Citation: d40-orders-api:api/main.py:13-20, d40-orders-api:api/main.py:5-7; Code Viewer mở đúng: True
- Lượt sinh: lượt 1 2294 ms lỗi=None
- Đánh giá: lượt 1 LLM không trả NO_EVIDENCE nên không vào nhánh sinh lại sau fallback

