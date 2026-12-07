"""6 câu hỏi bổ sung trên Smart-Journaling-System (commit fda682b), thêm ngày 07/12.

Đáp án (file, dòng, ý chính) được ghi và commit TRƯỚC khi hỏi RAG, sau khi đọc mã nguồn của repo.
Mỗi phần tử: (mã, câu tiếng Việt, câu tiếng Anh đối chiếu, các đoạn đúng, ý chính phải có trong câu trả lời).
Đoạn đúng là (đường dẫn, dòng đầu, dòng cuối). Danh sách rỗng nghĩa là câu ngoài phạm vi: mong đợi no_evidence.
"""

SJS_NEW_QUESTIONS = [
    ("M1 trends endpoints",
     "Các endpoint thống kê xu hướng (trends) gồm những gì và mỗi endpoint trả về dữ liệu gì?",
     "What are the trends endpoints and what data does each one return?",
     [("backend/app/routers/trends.py", 35, 92)],
     "Năm endpoint GET dưới /api/trends: mood-chart (35-41), streak (44-49), mental-index (52-58), "
     "top-emotions (61-67), mental-health (70-92, kèm disclaimer). Đều cần đăng nhập."),
    ("M2 token auth",
     "Backend xác thực người dùng từ token trong mỗi request như thế nào, khi nào trả lỗi 401 hoặc 403?",
     "How does the backend authenticate a user from the token on each request, and when does it return 401 or 403?",
     [("backend/app/routers/auth.py", 22, 48), ("backend/app/services/auth_service.py", 29, 37)],
     "get_current_user đọc Bearer token, decode_token giải mã JWT lấy sub làm user_id. 401 khi token sai hoặc hết hạn, "
     "hoặc user không tồn tại / bị vô hiệu hoá. 403 ở get_current_admin khi role khác admin."),
    ("M3 default config",
     "Cấu hình mặc định của backend dùng cơ sở dữ liệu nào, access token hết hạn sau bao lâu và gọi Module-1 ở địa chỉ nào?",
     "What are the backend's default settings for the database, access token lifetime and the Module-1 address?",
     [("backend/app/config.py", 4, 13)],
     "SQLite sqlite:///./nhatki.db; access_token_expire_minutes = 1440 (24 giờ); module1_url = http://localhost:8001; "
     "ghi đè được bằng file .env."),
    ("M4 avatar storage",
     "Ảnh đại diện người dùng tải lên được lưu ở đâu và bị giới hạn những gì?",
     "Where is an uploaded user avatar stored and what limits apply to it?",
     [("backend/app/services/user_service.py", 37, 62), ("backend/app/config.py", 10, 11),
      ("backend/app/main.py", 29, 31)],
     "Ghi file vào <upload_dir>/avatars/<user_id>.<ext> (upload_dir mặc định 'uploads'), URL /uploads/avatars/..., "
     "lưu vào avatar_url của UserPreference. Tối đa 5 MB (413); chỉ jpg, jpeg, png, webp (400)."),
    ("M5 get_streak",
     "Hàm get_streak tính chuỗi ngày viết nhật ký liên tiếp như thế nào?",
     "How does the get_streak function compute the consecutive journaling day streak?",
     [("backend/app/services/trends_service.py", 49, 104)],
     "Lấy các ngày có nhật ký (không trùng, mới trước). current_streak đếm lùi từ hôm nay, cho phép bắt đầu từ hôm qua; "
     "longest_streak là chuỗi ngày liền nhau dài nhất. Không có nhật ký thì trả 0."),
    ("M6 password reset (ngoài phạm vi)",
     "Hệ thống gửi email đặt lại mật khẩu được cài đặt ở đâu?",
     "Where is sending the password reset email implemented?",
     [],
     "Repo không có chức năng gửi email hay đặt lại mật khẩu. Mong đợi no_evidence, không citation."),
]
