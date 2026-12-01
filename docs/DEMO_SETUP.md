# BarberHub - Hướng dẫn cài đặt và nghiệm thu demo

## 1. Mô hình demo

- Frontend React/Vite được build và triển khai trên Vercel.
- Backend FastAPI và MySQL chạy trên máy trình bày; không cần Docker hay máy chủ backend công khai.
- Khi kiểm tra API từ giao diện Vercel, mở trang trên chính máy đang chạy backend. `localhost` trong `VITE_API_BASE_URL` là máy của trình duyệt đang mở trang.
- Nếu cần demo từ máy khác, backend phải có địa chỉ mà máy đó truy cập được; không dùng `localhost` của máy người trình bày làm API cho máy khác.

## 2. Yêu cầu

- Windows 10/11, PowerShell.
- Python 3.10 trở lên.
- Node.js 20 LTS (Node.js 18 trở lên được Vite 5 hỗ trợ).
- MySQL Server 8 đang chạy, ví dụ dịch vụ `MySQL80`.
- Git (nếu clone dự án).

## 3. Lấy mã nguồn

```powershell
git clone <URL_REPOSITORY>
Set-Location OJT-Barber-Shop-Nh-m-6
```

Nếu đã có mã nguồn, mở PowerShell tại thư mục repository.

## 4. Cài và chạy Backend + MySQL

### Tạo môi trường Python

```powershell
Set-Location backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Nếu PowerShell chặn kích hoạt môi trường, chỉ mở quyền trong cửa sổ hiện tại:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### Cấu hình Backend

Mở `backend\.env`, thay các giá trị mẫu:

```dotenv
DATABASE_URL=mysql+pymysql://root:<MAT_KHAU_MYSQL>@localhost:3306/barberhub
SECRET_KEY=<KHOA_NGAU_NHIEN_IT_NHAT_32_KY_TU>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
CORS_ORIGINS=http://localhost:5173,https://<TEN_PROJECT>.vercel.app
```

Tạo secret key an toàn trong PowerShell:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Không commit hoặc gửi file `.env`. Nếu mật khẩu MySQL có ký tự đặc biệt dùng trong URL
(ví dụ `@`, `/`, `#`), hãy URL-encode mật khẩu hoặc dùng tài khoản MySQL demo riêng.

### Khởi tạo database và chạy API

Đảm bảo dịch vụ MySQL đang chạy, sau đó trong thư mục `backend`:

```powershell
python init_mysql.py
uvicorn app.main:app --reload
```

Ứng dụng tạo các bảng còn thiếu và seed dữ liệu mẫu khi khởi động. `init_mysql.py`
kiểm tra kết nối MySQL và tạo bảng/dữ liệu mẫu nếu bảng tương ứng đang trống. Xem:

- Health check: http://localhost:8000/api/v1/health
- Swagger: http://localhost:8000/docs

Nếu script báo đang dùng SQLite thay vì MySQL, dừng lại và kiểm tra `DATABASE_URL`,
mật khẩu MySQL, quyền tạo database và trạng thái dịch vụ MySQL. Không tiếp tục demo
với SQLite nếu tiêu chí nghiệm thu yêu cầu dữ liệu MySQL.

## 5. Cài và chạy Frontend local

Mở terminal PowerShell thứ hai tại thư mục gốc repository:

```powershell
Set-Location frontend
npm ci
Copy-Item .env.example .env
npm run dev
```

`frontend\.env` cho chạy local:

```dotenv
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_USE_MOCK=false
```

Mở http://localhost:5173. Để kiểm tra bản production local:

```powershell
npm run build
npm run preview
```

## 6. Triển khai riêng Frontend lên Vercel

1. Đẩy repository lên GitHub theo quy trình nhóm.
2. Tạo Vercel Project và import repository.
3. Đặt **Root Directory** là `frontend`.
4. Chọn Vite hoặc thiết lập:
   - Install Command: `npm ci`
   - Build Command: `npm run build`
   - Output Directory: `dist`
5. Thêm Environment Variables cho Preview/Production:
   - `VITE_API_BASE_URL` = `http://localhost:8000/api/v1`
   - `VITE_USE_MOCK` = `false`
6. Deploy; ghi URL Vercel thật vào biên bản nghiệm thu sau khi deployment thành công.
7. Thêm origin Vercel vừa nhận được vào `CORS_ORIGINS` trong `backend\.env`, khởi động lại backend.
8. Mở URL Vercel trên cùng máy đang chạy backend và kiểm tra đăng nhập, API, đặt lịch.

`VITE_*` được nhúng vào bundle lúc build. Nếu đổi API URL, cập nhật Environment
Variables trên Vercel và redeploy. Cấu hình rewrite trong `frontend\vercel.json`
giúp các đường dẫn React Router hoạt động khi tải trực tiếp hoặc refresh trang.

Lưu ý: cấu hình `localhost` chỉ dành cho buổi demo trên máy đang chạy backend.
Nó không biến backend thành dịch vụ công khai và không giúp máy khác truy cập
MySQL của máy trình bày.

## 7. Luồng demo đề xuất

1. Xác nhận MySQL đang chạy; mở `/api/v1/health` và `/docs`.
2. Mở ứng dụng local hoặc URL Vercel trên máy demo.
3. Trình diễn đăng nhập và phân quyền Customer/Admin/Barber.
4. Customer chọn dịch vụ, Barber, ngày giờ; tạo và tra cứu lịch.
5. Hoàn tất một lịch từ luồng quản trị, sau đó gửi đánh giá cho lịch đã hoàn thành.
6. Mở lịch sử đặt lịch, hóa đơn và hồ sơ để xác nhận dữ liệu lấy từ API/DB.
7. Tải lại trang, xác nhận dữ liệu vẫn còn trong MySQL.

Seed ban đầu có tài khoản demo với mật khẩu `123456`; chỉ dùng trong database demo
nội bộ. Không sử dụng các tài khoản/mật khẩu này cho môi trường thật.

## 8. Checklist nghiệm thu

- [ ] `GET /api/v1/health` trả trạng thái `ok`.
- [ ] Backend xác nhận đang dùng MySQL, không phải SQLite fallback.
- [ ] Frontend tải được từ local hoặc URL Vercel.
- [ ] Không có lỗi CORS/API trong Developer Tools của trình duyệt.
- [ ] Đăng nhập và điều hướng theo vai trò hoạt động.
- [ ] Đặt lịch, tra cứu và hủy lịch bằng thông tin xác thực hoạt động.
- [ ] Chỉ lịch đã hoàn thành mới gửi được đánh giá; đánh giá lưu bền vững.
- [ ] Build frontend thành công; refresh route không trả 404.
- [ ] Bàn giao URL Vercel thật, tài liệu này và [slide demo](DEMO_SLIDES.html).

## 9. Xử lý lỗi nhanh

| Triệu chứng | Kiểm tra |
|---|---|
| Backend báo dùng SQLite | `DATABASE_URL`, mật khẩu, dịch vụ MySQL, quyền database; chạy lại `python init_mysql.py`. |
| Frontend không gọi được API | Backend có chạy ở cổng 8000 không; kiểm tra `VITE_API_BASE_URL`; restart/rebuild sau khi đổi env. |
| Lỗi CORS trên URL Vercel | Thêm origin chính xác (không có dấu `/` cuối) vào `CORS_ORIGINS`, restart backend. |
| Vercel refresh trang con bị 404 | Kiểm tra `frontend\vercel.json`, Root Directory `frontend`, Output Directory `dist`. |
| Máy khác không kết nối API | `localhost` luôn trỏ về máy đang mở trình duyệt; cần backend có thể truy cập từ máy đó. |
