# JobFit — Web Thu Thập & Phân Tích Tin Tuyển Dụng

JobFit là một công cụ phân tích tin tuyển dụng thông minh được tích hợp trí tuệ nhân tạo (AI). Hệ thống cho phép người dùng tải lên hồ sơ cá nhân (CV), sau đó tự động thu thập (crawl) các tin tuyển dụng liên quan từ nhiều nguồn lớn, thực hiện so khớp (semantic matching) và đề xuất cách tối ưu hóa CV cụ thể để nâng cao khả năng trúng tuyển.

## 🚀 Các Tính Năng Chính
1. **Quét dữ liệu CV thông minh:** Tự động chuyển đổi PDF thành văn bản thuần và cấu trúc hóa thông tin (kỹ năng, số năm kinh nghiệm, học vấn) thông qua mô hình Gemini 1.5 Flash hoặc Claude 3.5.
2. **Thu thập tin tuyển dụng đa nguồn:** Adapter pattern thông minh hỗ trợ bật/tắt crawler độc lập cho TopCV, ITviec, CareerViet, VietnamWorks. Các nguồn có rủi ro ToS (LinkedIn, Facebook, Zalo, Telegram) ở dạng placeholder/disabled.
3. **So khớp ngữ nghĩa (Semantic Matching):**
   - Bộ lọc nhanh dùng mô hình embedding ngôn ngữ (`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`) chạy local miễn phí.
   - Phân tích chi tiết dùng mô hình Gemini/Claude LLM để chấm điểm thực tế.
4. **Đề xuất CV cá nhân hóa:** Chi tiết các từ khóa ATS còn thiếu, các dự án cần làm nổi bật và lời khuyên chuẩn bị phỏng vấn cho từng JD cụ thể.
5. **Giao diện hiện đại (Premium Dark UI):** Glassmorphic cards, biểu đồ điểm % động, sidebar lưu lịch sử phiên phân tích hoạt động mượt mà.

---

## 🛠️ Công Nghệ Sử Dụng

### Frontend
- **Framework:** Next.js (App Router, TypeScript)
- **Styling:** TailwindCSS, Vanilla CSS, Custom glassmorphic utilities
- **Icons:** Lucide React
- **HTTP Client:** Axios (Tự động đính kèm và refresh JWT)

### Django Backend (Core & Auth)
- **Framework:** Django + Django REST Framework (DRF)
- **Auth:** SimpleJWT (JWT tokens)
- **Database:** PostgreSQL
- **Admin Panel:** Quản lý cấu hình bật/tắt nguồn crawl tuyển dụng

### FastAPI Backend (AI Processing)
- **Framework:** FastAPI (Async API)
- **PDF Parser:** pdfplumber / PyPDF2
- **Matching:** Local sentence-transformers (paraphrase-multilingual)
- **LLM Scorer:** Google Gemini API (preferred free option) or Anthropic Claude API (structured output)

### Background Workers
- **Message Broker:** Redis
- **Queue Task Runner:** Celery (Crawl, Parse, Match song song)

---

## 🏗️ Kiến trúc thư mục dự án

```
c:\JobFit\
├── frontend/               # Next.js frontend code
├── backend-django/         # Django backend code
├── backend-fastapi/        # FastAPI & Celery code
├── docker-compose.yml      # Local dev services compose file
├── .env.example            # Bản mẫu file môi trường
├── SETUP_GUIDE.md          # Hướng dẫn chi tiết thiết lập và chạy
└── README.md
```

## ⚙️ Hướng dẫn cài đặt nhanh

Đọc kỹ tài liệu chi tiết [SETUP_GUIDE.md](file:///c:/JobFit/SETUP_GUIDE.md) để bắt đầu. Các bước cơ bản:

1. Copy `.env.example` sang `.env` và điền key của bạn.
2. Khởi chạy hệ thống bằng Docker Compose:
   ```bash
   docker-compose up --build
   ```
3. Mở trình duyệt truy cập:
   - Next.js Web: [http://localhost:3000](http://localhost:3000)
   - Django Admin: [http://localhost:8000/admin](http://localhost:8000/admin)
   - FastAPI Docs: [http://localhost:8001/docs](http://localhost:8001/docs)

*Lưu ý: LinkedIn, Facebook, Zalo, Telegram adapters bị vô hiệu hóa mặc định để tuân thủ ToS của nền tảng.*