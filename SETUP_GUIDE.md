# HƯỚNG DẪN CÀI ĐẶT & CHẠY DỰ ÁN (SETUP GUIDE)

Dự án **JobFit** sử dụng Docker Compose để khởi chạy 6 service (PostgreSQL, Redis, Django, FastAPI, Celery, Next.js). Để chạy dự án trên máy cá nhân, vui lòng làm theo các bước sau:

## 1. Chuẩn bị các API Keys

### Google Gemini API Key (Khuyên dùng - MIỄN PHÍ)
1. Đăng nhập/Đăng ký tài khoản tại [Google AI Studio](https://aistudio.google.com/).
2. Nhấp vào **Get API key** ở thanh menu.
3. Nhấp vào nút **Create API key** và chọn tạo trong một project mới hoặc có sẵn.
4. Sao chép API key này để điền vào biến `GEMINI_API_KEY` trong file `.env`.
*Lưu ý: Gemini 1.5 Flash có gói miễn phí vô cùng hào phóng (15 requests/phút, 1 triệu tokens/phút).*

### Anthropic Claude API Key (Tùy chọn)
1. Đăng nhập hoặc đăng ký tài khoản tại [Anthropic Console](https://console.anthropic.com/).
2. Nạp credit vào tài khoản (nếu cần).
3. Đi đến mục **API Keys** và tạo một Key mới.
4. Sao chép để điền vào biến `ANTHROPIC_API_KEY` trong file `.env`.

### Telegram Bot Token (Tùy chọn)
1. Chat với [@BotFather](https://t.me/BotFather) trên Telegram.
2. Gửi lệnh `/newbot` và đặt tên cho Bot của bạn.
3. BotFather sẽ gửi lại một chuỗi API token.

---

## 2. Cấu hình File Môi trường `.env`

Tạo một file `.env` nằm ở thư mục gốc của dự án (`c:\JobFit\.env`) bằng cách copy từ file `.env.example` và bổ sung các thông tin cần thiết:

```bash
cp .env.example .env
```

Nội dung cơ bản của file `.env` cần có:

```env
# Database & Redis (Docker Compose sử dụng)
POSTGRES_DB=jobfit
POSTGRES_USER=jobfit
POSTGRES_PASSWORD=jobfit_secret
DATABASE_URL=postgresql://jobfit:jobfit_secret@postgres:5432/jobfit
REDIS_URL=redis://redis:6379/0

# Django
DJANGO_SECRET_KEY=long_random_django_secret_key_here
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,django-backend

# FastAPI
FASTAPI_BASE_URL=http://fastapi-backend:8001
INTERNAL_API_SECRET=change-this-internal-secret

# Anthropic Claude API Key (Tùy chọn)
ANTHROPIC_API_KEY=

# Google Gemini API Key (Khuyên dùng - MIỄN PHÍ)
GEMINI_API_KEY=AIzaSy...

# Cấu hình Crawl
CRAWLER_DELAY_SECONDS=2
MAX_JOBS_PER_SOURCE=20

# Telegram Bot Token (Nếu có)
TELEGRAM_BOT_TOKEN=
```

---

## 3. Khởi chạy Hệ thống

Đảm bảo bạn đã cài đặt Docker và Docker Desktop trên máy. Mở Terminal (PowerShell/Bash) tại thư mục gốc `c:\JobFit` và chạy:

```bash
# Build và start các service
docker-compose up --build
```

Lần chạy đầu tiên sẽ tự động tải các Docker image, cài đặt dependencies và tải mô hình embedding `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` về container FastAPI (dung lượng khoảng 120MB).

Sau khi hệ thống khởi chạy thành công:
- **Frontend (Next.js):** [http://localhost:3000](http://localhost:3000)
- **Django API Dashboard / Admin:** [http://localhost:8000/admin](http://localhost:8000/admin)
- **FastAPI Core / Docs:** [http://localhost:8001/docs](http://localhost:8001/docs)

---

## 4. Khởi tạo Database (Seeding Job Sources)

Khi container Django backend chạy lần đầu, các lệnh migrate database và seed danh sách các nguồn tuyển dụng (`TopCV`, `ITviec`, `CareerViet`, `VietnamWorks`, `LinkedIn`, v.v.) sẽ tự động chạy thông qua command:
```bash
python manage.py migrate
python manage.py seed_sources
```
Nếu bạn muốn chạy thủ công lệnh này, bạn có thể thực hiện thông qua Docker:
```bash
docker-compose exec django-backend python manage.py seed_sources
```

---

## 5. Sử dụng Demo

1. Truy cập [http://localhost:3000](http://localhost:3000)
2. Bấm vào nút đăng ký tài khoản mới.
3. Tải lên một file CV ở định dạng PDF.
4. Nhập công việc muốn ứng tuyển (ví dụ: "Python", "React", "Data Analyst") và chọn Level thích hợp.
5. Bấm nút bắt đầu để Crawler chạy ngầm quét dữ liệu từ các website tuyển dụng.
6. Xem kết quả phân tích xếp hạng & gợi ý CV cụ thể cho từng vị trí.
