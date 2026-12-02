    # BarberHub – Hệ thống quản lý Barber Shop

    Dự án nhóm 3 tuần (15 ngày làm việc), 7 thành viên.
    Công nghệ: ReactJS (Vite), FastAPI, MySQL, SQLAlchemy, JWT, PBKDF2-SHA256.

    ## Cấu trúc thư mục

    ```
    barberhub/
    ├── backend/             FastAPI + SQLAlchemy
    │   ├── app/
    │   │   ├── core/        config, database, security, deps
    │   │   ├── models/      SQLAlchemy models
    │   │   ├── schemas/     Pydantic schemas
    │   │   ├── routers/     API theo module
    │   │   ├── services/    nghiệp vụ
    │   │   └── utils/       response/error chung
    │   ├── migrations/      Alembic
    │   └── tests/
    ├── frontend/            React (Vite)
    │   └── src/
    │       ├── api/         API client
    │       ├── components/  component dùng chung
    │       ├── context/     AuthContext...
    │       ├── layouts/     layout dùng chung
    │       ├── pages/       auth, customer, admin, booking, barber, common
    │       ├── routes/      router
    │       └── mocks/       dữ liệu mẫu (Sprint 2)
    ├── docs/                scope, ERD, wireframe, quy ước API
    ├── docker-compose.yml   MySQL dev
    └── CONTRIBUTING.md      quy tắc Git
    ```

    ## Chạy dự án local (Windows)

    BarberHub dùng MySQL cài trên máy; không cần Docker. Hướng dẫn cài đặt đầy đủ,
    cấu hình Vercel và checklist demo nằm tại [docs/DEMO_SETUP.md](docs/DEMO_SETUP.md).
    Backend sẽ báo lỗi nếu không kết nối được MySQL thay vì tự chuyển sang SQLite.
    Sau khi khởi động, mở `http://localhost:8000/` và xác nhận `db_backend` là `mysql`.

    1. Cấu hình `backend\.env` từ `backend\.env.example`, sau đó khởi tạo MySQL:
       ```powershell
       Set-Location backend
       py -m venv .venv
       .\.venv\Scripts\Activate.ps1
       python -m pip install -r requirements.txt
       Copy-Item .env.example .env
       # Sửa DATABASE_URL và SECRET_KEY trong .env trước khi chạy:
       python init_mysql.py
       uvicorn app.main:app --reload
       ```
       Swagger: http://localhost:8000/docs

    2. Mở terminal khác để chạy frontend:
       ```powershell
       Set-Location frontend
       npm ci
       Copy-Item .env.example .env
       npm run dev
       ```
       Ứng dụng: http://localhost:5173

    3. Slide trình bày: [docs/DEMO_SLIDES.html](docs/DEMO_SLIDES.html).
       Có thể mở bằng trình duyệt, dùng phím mũi tên để chuyển trang hoặc in/lưu PDF.

    Frontend triển khai Vercel với thư mục gốc `frontend`; backend và MySQL vẫn chạy
    trên máy demo theo [hướng dẫn nghiệm thu](docs/DEMO_SETUP.md).

    ## Phân công (mỗi người một phần riêng)

    | Thành viên | Module | Phạm vi |
    |---|---|---|
    | Trần Việt Anh | Nhóm trưởng | Layout, Router, API client, tích hợp, deploy |
| Lương Trọng Đạt | Customer Module | UI và API khách hàng |
| Trần Văn Thắng | Admin Module | UI và API quản trị |
| Thiều Tiến Dũng | Authentication | Đăng ký, đăng nhập, JWT, phân quyền |
| Vũ Anh Đức | Appointment & Schedule | Lịch làm việc và đặt lịch |
| Đỗ Ngọc Dân | Database & Backend Foundation | MySQL, SQLAlchemy, nền tảng FastAPI |
| Vũ Quốc Khánh | Barber Module | UI và API thợ cắt tóc, API dịch vụ |

    Thư mục từng người phụ trách xem `docs/MODULE_OWNERS.md`. Chỉ sửa file trong phần của mình;
    cần sửa phần người khác thì báo họ hoặc tạo Pull Request để họ duyệt.
