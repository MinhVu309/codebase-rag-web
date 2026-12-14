# Việc Frontend: UI đa ngôn ngữ và chat nhiều repo

Ngày: 2026-12-14. Người làm: Phi Anh. Đi kèm báo cáo `docs/reports/multilang-review-2026-12-14.md`.

Đối chiếu Web `main` 083c6ab (frontend/src) với RAG `main` 7533b89 (contract v0.4.0). Số dòng là số dòng hiện tại trên `main`.

Phụ thuộc: các field đa ngôn ngữ (`languages`, `parseFailures`, `failureSamples`, `partial`) và `GET /api/config` chỉ có sau khi Vũ làm xong backend. FE khai báo chúng là optional/nullable và vẫn chạy khi thiếu. Phần chat nhiều repo test được ngay với `RAG_MODE=fake` + `RAG_QUERY_API=multi`: câu hỏi có `fake:fallback`, `fake:partial`, `fake:no_evidence`, `fake:unavailable` ra đúng ca tương ứng.

Tiêu chí chung: `npm run build` và `npm run lint` xanh; không dùng `dangerouslySetInnerHTML`; enum lạ (outcome, reason, language) hiện nguyên chuỗi, không crash.

## (A) UI đa ngôn ngữ (khoảng 12 giờ)

A0. Bổ sung type (1 giờ), làm trước
- `frontend/src/types/api.ts:26-41` RepositoryDto: thêm `files`, `chunks` (backend trả từ trước nhưng type thiếu), `languages?: {language, files, chunkedFiles, chunks, failed}[] | null`, `parseFailures?`, `failureSamples?: {path, language, code}[] | null`, `partial?`.
- `:95-106` CitationDto thêm `displayName?`; `:110-119` MessageDto thêm `executionStatus, answerStatus, fallbackTriggered, fallbackReason, scopeSnapshot, focusRepositoryIds, sources` (nullable); `:121-124` AskRequest thêm `focusRepositoryIds?`; `:87-89` CreateConversationRequest thêm `initialRepositoryId?`.
- Type mới: `ScopeRepositoryDto`, `ScopeSnapshotDto`, `SourceDto`, `AppConfigDto {multiRepository, scopeMax, supportedLanguages}`.

A1. Helper ngôn ngữ (0,5 giờ): file mới `frontend/src/lib/languages.ts`
- Nhãn: python→Python, javascript→JavaScript, typescript→TypeScript, tsx→TSX, java→Java, c_sharp→C#; null→"Plain text"; giá trị lạ giữ nguyên.
- Tên cho thư viện highlight: c_sharp→csharp, tsx→tsx; null hoặc lạ → không highlight.

A2. Tóm tắt ngôn ngữ trên thẻ repository (2 giờ)
- `frontend/src/pages/projects/ProjectDetailPage.tsx:374-387`, `frontend/src/components/repository/IndexingPipelineStepper.tsx:62-90`.
- Badge mỗi ngôn ngữ, sắp theo số file giảm dần, ví dụ "Python · 120 file · 1.830 chunk", có lỗi thì thêm "(3 lỗi)"; hiện tổng files/chunks. `languages` null (repo index trước bản này) → chỉ hiện tổng hoặc ẩn.

A3. Trạng thái "Index một phần" (2 giờ)
- `ProjectDetailPage.tsx:437-446`, `IndexingPipelineStepper.tsx:67-71`, chỉ báo nhỏ ở `frontend/src/pages/chat/ChatPage.tsx:339-346`.
- `partial === true`: badge vàng "Index một phần" + câu "N file không parse được nên không dùng khi tìm câu trả lời; vẫn xem được trong trình xem code". Danh sách thu gọn từ `failureSamples` (path, ngôn ngữ, code) dạng text; nếu `parseFailures` > số mẫu thì ghi "chỉ hiện 20 file đầu". Không chặn chat.

A4. Thông báo lỗi index theo errorCode (1,5 giờ)
- Thêm `getRepoErrorMessage(code)` trong `frontend/src/lib/utils.ts`, thay chỗ hiện mã thô: `ProjectDetailPage.tsx:90`, `:444`, `IndexingPipelineStepper.tsx:75`, `ChatPage.tsx:86`.
- `PARSER_ERROR`: "Không đọc được file mã nguồn nào trong repository (mọi file hỗ trợ đều lỗi parser)". `INVALID_REPO`: xem C5. Mã lạ giữ chuỗi gốc.

A5. Tô màu cú pháp (4 giờ)
- Component mới `frontend/src/components/code/CodeLines.tsx`, dùng ở `frontend/src/components/chat/CitationDrawer.tsx:136-158` và `frontend/src/pages/explorer/CodeExplorerPage.tsx:264-302`; giữ số dòng và phần tô dòng trích dẫn.
- Ngôn ngữ lấy từ `language` của `GET /api/repositories/{id}/files`. Citation không có language → khi rơi về snippet thì plain text.
- Gợi ý `prism-react-renderer` (trả phần tử React nên an toàn); kiểm có sẵn java/csharp chưa, thiếu thì nạp thêm. Nếu dùng highlight.js thì KHÔNG gắn HTML bằng `dangerouslySetInnerHTML` với nội dung chưa escape (file repo có thể chứa `<script>`). Ghi package mới trong PR.
- Xong khi: 6 ngôn ngữ đều tô màu; `language: null` ra plain text; file chứa `<script>alert(1)</script>` hiện đúng chữ đó.

A6. Ô Language trong Code Explorer (0,5 giờ): `CodeExplorerPage.tsx:109`, `:155`, `:323-324` đang đoán theo đuôi file → đổi sang `fileData.language` qua helper A1.

A7. Gợi ý trong form import (0,5 giờ): một dòng "Hỗ trợ Python, JavaScript, TypeScript/TSX, Java, C#. Các file khác (Markdown, Go…) không được index."

## (B) UI chat nhiều repo (khoảng 18,5 giờ)

Bật/tắt theo `GET /api/config` (`multiRepository`). Ở chế độ single thì ẩn Scope/Focus.

B1. Tạo hội thoại có `initialRepositoryId` (2 giờ): `ChatPage.tsx:129-139`, `:186`, `:251`, `frontend/src/services/chatService.ts:18`. 1 repo ready → gửi luôn; nhiều repo → bộ chọn, mặc định repo active nếu ready; không có repo ready → khóa nút "New Chat" và giải thích. Xử lý 400 `errors.InitialRepositoryId`, 409 `REPOSITORY_NOT_READY`.

B2. Quản lý Scope (4 giờ): thêm `getScope/addToScope/removeFromScope` (GET/POST/DELETE `/api/conversations/{id}/repositories`); thay khối "Indexed Repo" `ChatPage.tsx:339-346` bằng panel Scope (displayName, commit rút gọn, status, badge partial). Nút "+ Add repository" luôn hiện. Còn 1 repo thì khóa nút bỏ. Lỗi 409 `SCOPE_LIMIT_REACHED` (tối đa 5), `SCOPE_CANNOT_BE_EMPTY`, `REPOSITORY_NOT_READY`.

B3. Chọn Focus khi hỏi (3 giờ): `ChatPage.tsx:520-562`, `handleSend :175-220`, `chatService.ts:37-43`. Chip chọn nhiều repo từ Scope; không chọn = cả Scope (`[]`). 400 `FOCUS_NOT_IN_SCOPE` → tải lại Scope, bỏ id sai. Tin user hiện chip Focus (`MessageItem.tsx:50-67`).

B4. Điều kiện cho gửi (1 giờ): `ChatPage.tsx:61-62`, `:178`, `:527`, `:547` đang chỉ xét repo active. Ở multi: Scope có ít nhất 1 repo ready là gửi được; xử lý 409 `NO_REPOSITORY_IN_SCOPE`.

B5. Badge trạng thái + dòng fallback (2,5 giờ): `MessageItem.tsx:81-93`. Answered = completed+answered; No evidence = completed+no_evidence (không phải lỗi); Partial = partial; Failed = có errorCode. `fallbackTriggered` → một dòng theo `fallbackReason`. Field null (single/tin cũ) → không hiện badge mới.

B6. Danh sách nguồn `sources` (2,5 giờ): khối thu gọn dưới citations (`MessageItem.tsx:142-203`): displayName, commit, nhãn Focus/Fallback, outcome/reason tiếng Việt, evidenceCount. failed/unavailable đánh dấu trên dòng đó. Tin có errorCode vẫn hiện sources.

B7. Citation ghi tên repo (1 giờ): `MessageItem.tsx:162-180`, `CitationDrawer.tsx:86-94` thêm tiền tố `owner/repo` khi có `displayName`; mở file theo `citation.repositoryId`.

B8. Mã lỗi mới + lượt lỗi được lưu (1,5 giờ): `utils.ts:62-111`, catch ở `ChatPage.tsx:210-219`. Thêm thông báo cho `REPOSITORY_NOT_READY`, `SCOPE_LIMIT_REACHED`, `SCOPE_CANNOT_BE_EMPTY`, `NO_REPOSITORY_IN_SCOPE`, `FOCUS_NOT_IN_SCOPE`, `ALL_SOURCES_UNAVAILABLE`. Backend vẫn lưu lượt lỗi 409/502/503/504 → trong catch invalidate `['messages', convId]`.

B9. Nút thử lại cho lượt lỗi (1 giờ): `MessageItem.tsx:98-104`, người dùng bấm mới gửi lại cùng câu hỏi + Focus; không tự retry.

## (C) Lỗi nhỏ sửa kèm (đã kiểm trong code, khoảng 7 giờ)

- C1. `ChatPage.tsx:186` tạo hội thoại bằng `{}` → ở multi backend trả 400. Sửa trong B1.
- C2. Mở Explorer từ citation không truyền repoId (`CitationDrawer.tsx:67-75`, `MessageItem.tsx:152`, `:187-191`) → mở nhầm repo active. Thêm `repoId`, dựng URL bằng `URLSearchParams`; repo đã xóa thì báo rõ (1 giờ).
- C3. `CodeExplorerPage.tsx:93` tính `lineStart - 10` → dòng 2–10 ra start ≤ 0, backend trả 400. Dùng `Math.max(1, lineStart - 10)`, giới hạn ≤ 2000 dòng, chặn NaN ở `:34-35` (0,5 giờ).
- C4. Ô Language đoán theo đuôi file. Sửa trong A6.
- C5. `utils.ts:83-85` gộp `INVALID_REPO` với `INVALID_REQUEST`. Tách riêng: "Repository không có file mã nguồn được hỗ trợ (Python, JavaScript, TypeScript/TSX, Java, C#)" (0,5 giờ).
- C6. Thiếu nhãn "phiên bản cũ": `CitationDrawer.tsx:41` có `isError` mà không dùng, `:63` lặng lẽ hiện snippet; `CodeExplorerPage.tsx:98` che 404 bằng chú thích giả. Khi 404 hiện banner "Phiên bản cũ: file không còn đọc được, đang hiện đoạn trích lưu lúc trả lời"; 502/504 thì báo không tải được và cho thử lại (1,5 giờ).
- C7. Polling 3 đường (`ProjectDetailPage.tsx:44-56` refetch project chỉ đọc DB, `:61-104` setInterval, `ChatPage.tsx:65-98`). Gộp thành hook `useRepositoryPolling` chỉ gọi `GET /api/repositories/{id}` 2 giây/lần cho repo chưa xong (2 giờ).
- C8. `types/api.ts` thiếu field. Sửa trong A0.
- C9. Bỏ thông báo mẫu "FakeRagClient" ở `frontend/src/stores/notificationStore.ts:67` và `NotificationDrawer.tsx:55` (0,25 giờ).
- C10. Explorer có danh sách file giả (`CodeExplorerPage.tsx:33`, `:66-72`, tên file của backend Web) → bỏ, hiện trạng thái trống (0,5 giờ).
- C11. `ChatPage.tsx:192` xóa ô nhập trước khi gọi API, lỗi là mất câu hỏi → trả lại nội dung khi lượt không được lưu (0,5 giờ).
- C12. `MessageItem.tsx:102` hiện "Lỗi RAG: X" thô → dùng thông báo đã map (0,25 giờ).
- C13. `review.txt` ở gốc repo: xóa hoặc chuyển vào `docs/`.

Tổng khoảng 37–38 giờ. Thứ tự đề xuất: (1) A0, C1/B1, C2, C3, C6, C5; (2) B2–B9; (3) C7, A2–A7 (A2–A4 cần backend mới); (4) còn lại.
