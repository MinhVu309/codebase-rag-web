# Tài liệu dự án

Thư mục này chứa các báo cáo tiến độ và kiểm thử của backend `codebase-rag-web`. Plan gốc nằm ngoài repo (`BACKEND_PLAN.md`); các báo cáo ghi lại cái gì đã làm so với plan đó.

## Báo cáo

Mới nhất ở trên cùng.

| Ngày | Báo cáo | Phạm vi |
| --- | --- | --- |
| 2026-11-29 | [Kiểm thử E2E D40 với RAG thật](reports/e2e-d40-2026-11-29.md) | Hỏi nhiều repository, Focus và fallback, lỗi, lịch sử bất biến; chạy lại sau PR #11 của RAG và với LLM thật (2026-12-02) |
| 2026-11-23 | [Rà soát backend D40](reports/d40-web-backend-review-2026-11-23.md) | Phản hồi của Web Backend về đề xuất hợp đồng D40 (đã hợp nhất vào Contract v2, duyệt 25/11) |
| 2026-11-21 | [Rà soát và tăng cường bảo mật](reports/security-review-2026-11.md) | Rate limit, CORS, security header, giới hạn body, rà log và quyền sở hữu; checklist D10/D11/D21/D22 |
| 2026-11-21 | [E2E với RAG thật chạy local](reports/e2e-local-2026-11-21.md) | Chat, citation, lịch sử, lỗi, cách ly user; đo latency và chốt timeout 65s |
| 2026-11-06 | [Tiến độ giai đoạn đầu](reports/2026-11-06-progress-phase-a-e.md) | Các hạng mục đầu tiên của backend |

## Cách thêm báo cáo mới

1. Sao chép [reports/TEMPLATE.md](reports/TEMPLATE.md) thành `reports/YYYY-MM-DD-<tên-ngắn>.md`.
2. Điền các mục. Ghi số liệu thật (số test, trạng thái PR), không ghi dự đoán.
3. Thêm một dòng vào bảng ở trên, báo cáo mới nhất ở đầu bảng.
4. Đi qua quy trình bình thường: nhánh `feature/*` hoặc `fix/*`, PR, CI xanh, merge.

Báo cáo là ảnh chụp tại một ngày. Đừng sửa báo cáo cũ cho khớp tình hình mới; hãy viết báo cáo mới.

## Quy ước

- Viết bằng tiếng Việt, câu ngắn, mở đầu mỗi mục bằng điều quan trọng nhất.
- Không đưa secret, API key, token hay dữ liệu cá nhân vào báo cáo.
- Cái chưa kiểm chứng phải nói rõ là chưa kiểm chứng (ví dụ chưa chạy với RAG thật).
