# TÀI LIỆU KỸ THUẬT PHÂN HỆ THỢ CẮT TÓC (BARBER MODULE)
## DỰ ÁN BARBERHUB – HỆ THỐNG QUẢN LÝ TIỆM CẮT TÓC

- **Người phụ trách:** **Vũ Quốc Khánh** (Mã sinh viên: **B25DTCN326**)
- **Phân hệ đảm nhiệm:** **Barber Module & Services Module** (UI Barber Portal + API Dịch vụ & Thợ cắt tóc)
- **Thời gian hoàn thành:** Sprint 4 (26/11 – 02/12/2026)
- **Mã Task liên quan:** `T06AEBC`, `T06AED8`, `T06AF14`, `T06AF34`, `T06AF4E`, `T06AF72`

---

## 1. TỔNG QUAN PHÂN HỆ

Phân hệ Thợ cắt tóc (Barber Module) là trung tâm tác nghiệp hàng ngày của đội ngũ thợ tại BarberHub, đồng thời cung cấp nền tảng danh mục dịch vụ công khai và thông tin thợ cho khách hàng đặt lịch.

### Mục tiêu chính:
1. **Dành cho Khách hàng & Công chúng (Customer / Public):**
   - Xem danh mục dịch vụ, tìm kiếm theo tên, lọc theo khoảng giá, thời lượng cắt và sắp xếp linh hoạt.
   - Xem đội ngũ thợ chuyên nghiệp, thâm niên tay nghề, các dịch vụ thợ đảm nhiệm và điểm đánh giá thực tế.
2. **Dành cho Thợ cắt tóc (Barber Portal):**
   - **Bàn làm việc hôm nay (Dashboard):** Xem nhanh các chỉ số ca hẹn hôm nay, khách mới trong tuần, đánh giá trung bình và danh sách ca sắp phục vụ.
   - **Lịch cắt & Yêu cầu (Appointments):** Quản lý chi tiết lịch hẹn được phân công, lọc theo ngày/trạng thái, thực hiện chuyển trạng thái 4 bước: *Xác nhận* -> *Đang phục vụ* -> *Hoàn thành* -> *Khách không đến*.
   - **Hồ sơ thợ (Profile):** Xem và cập nhật số năm kinh nghiệm, tiểu sử giới thiệu, ảnh đại diện và các kỹ năng chuyên môn.
   - **Đánh giá khách hàng (Reviews):** Xem phản hồi từ khách, thống kê phân bổ tỷ lệ sao (1★ đến 5★) và điểm số trung bình.
   - **Thu nhập & Hoa hồng (Earnings):** Theo dõi doanh thu cá nhân, hoa hồng thực nhận 50% theo ngày/tuần/tháng và lịch sử từng ca cắt hoàn thành.
3. **Dành cho Quản trị viên (Admin):**
   - Thêm mới, chỉnh sửa thông tin hoặc ẩn/bật các gói dịch vụ trên hệ thống.

---

## 2. CẤU TRÚC THƯ MỤC VÀ TỆP TIN PHỤ TRÁCH

Theo phân công tại [docs/MODULE_OWNERS.md](file:///c:/Projects/OJT-Barber-Shop-Nh-m-6/docs/MODULE_OWNERS.md), toàn bộ mã nguồn của phân hệ được tổ chức chuẩn hóa:

```
barberhub/
├── backend/
│   ├── app/
│   │   ├── routers/
│   │   │   ├── barber.py        # API Barber công khai, Barber Portal & Thu nhập
│   │   │   └── services.py      # API Dịch vụ (Public tra cứu + Admin quản lý)
│   │   └── schemas/
│   │       └── barber.py        # Pydantic Schemas request/response của Barber
│   └── tests/
│       ├── test_services.py                     # 17 tests: CRUD dịch vụ, lọc giá, sắp xếp
│       ├── test_barber.py                       # 9 tests: Danh sách thợ, profile cá nhân
│       ├── test_barber_appointments.py          # 10 tests: Lịch hẹn, chuyển trạng thái
│       ├── test_barber_dashboard_and_reviews.py # 4 tests: Dashboard KPI & đánh giá
│       ├── test_booking_flow_integration.py     # 9 tests: Kiểm thử luồng tích hợp
│       └── test_barber_rbac.py                  # 12 tests: Kiểm thử phân quyền RBAC
└── frontend/
    └── src/
        ├── layouts/
        │   └── BarberLayout.jsx     # Bố cục Sidebar/Topbar + Bộ lọc chặn Customer (403)
        └── pages/
            └── barber/
                ├── BarberDashboard.jsx    # Dashboard bàn làm việc
                ├── BarberAppointments.jsx # Quản lý lịch hẹn & chuyển trạng thái
                ├── BarberProfile.jsx      # Hồ sơ chuyên môn cá nhân
                ├── BarberReviews.jsx      # Đánh giá & phân bổ sao
                └── BarberEarnings.jsx     # Thống kê thu nhập & hoa hồng thực tế
```

---

## 3. DANH MỤC API ENDPOINTS ĐẦY ĐỦ

### 3.1. Phân hệ Dịch vụ (`/api/v1/services`)
| Method | Endpoint | Quyền hạn | Mô tả |
|---|---|---|---|
| `GET` | `/api/v1/services` | Public / Khách hàng | Lấy danh sách dịch vụ mở bán (hỗ trợ search, min/max price, duration, sort) |
| `GET` | `/api/v1/services/{id}` | Public / Khách hàng | Xem chi tiết dịch vụ cụ thể |
| `POST` | `/api/v1/services` | Chỉ Admin | Thêm gói dịch vụ mới vào hệ thống |
| `PUT` | `/api/v1/services/{id}` | Chỉ Admin | Cập nhật thông tin gói dịch vụ |
| `PATCH`| `/api/v1/services/{id}/hide` | Chỉ Admin | Ẩn nhanh dịch vụ khỏi trang bán hàng |
| `PATCH`| `/api/v1/services/{id}/status` | Chỉ Admin | Bật/tắt trạng thái hoạt động của dịch vụ |

### 3.2. Phân hệ Thợ cắt tóc (`/api/v1/barber`)
| Method | Endpoint | Quyền hạn | Mô tả |
|---|---|---|---|
| `GET` | `/api/v1/barber/public` | Public / Khách hàng | Danh sách thợ công khai kèm dịch vụ và điểm đánh giá |
| `GET` | `/api/v1/barber/{id}/public` | Public / Khách hàng | Chi tiết thợ, tiểu sử và nhận xét từ khách |
| `GET` | `/api/v1/barber/dashboard` | **Chỉ Barber** | Thống kê số liệu ca hôm nay, tuần này, danh sách ca sắp tới |
| `GET` | `/api/v1/barber/appointments` | **Chỉ Barber** | Danh sách lịch hẹn của thợ (lọc theo ngày, trạng thái) |
| `PATCH`| `/api/v1/barber/appointments/{id}/status` | **Chỉ Barber** | Đổi trạng thái: `confirmed`, `in_progress`, `completed`, `no_show` |
| `GET` | `/api/v1/barber/profile` | **Chỉ Barber** | Xem thông tin cá nhân của chính thợ đang đăng nhập |
| `PUT` | `/api/v1/barber/profile` | **Chỉ Barber** | Cập nhật số năm kinh nghiệm, bio, dịch vụ phụ trách |
| `GET` | `/api/v1/barber/reviews` | **Chỉ Barber** | Xem đánh giá nhận được, lọc theo số sao (1-5★) |
| `GET` | `/api/v1/barber/earnings` | **Chỉ Barber** | Thống kê thu nhập ngày/tuần/tháng, số ca cắt, bảng hoa hồng |

---

## 4. CƠ CHẾ PHÂN QUYỀN VAI TRÒ (ROLE-BASED ACCESS CONTROL - RBAC)

Hệ thống bảo vệ phân hệ Barber chặt chẽ tại cả 2 tầng:

### 4.1. Tầng Backend: Dependency `require_barber`
- Khi nhận yêu cầu tới các endpoint bảo vệ (`/barber/appointments`, `/barber/dashboard`, `/barber/profile`, `/barber/earnings`, `/barber/reviews`):
  1. **Kiểm tra Header `X-Role`**: Nếu là `customer`, hệ thống lập tức từ chối với `HTTP 403 Forbidden` (`detail: "Bạn không có quyền truy cập chức năng này (yêu cầu vai trò Barber)."`).
  2. **Kiểm tra Bearer Token / JWT**:
     - Token mang role `customer` (hoặc `customer-token`): Ném ngoại lệ `HTTP 403 Forbidden` (`detail: "Tài khoản khách hàng không có quyền truy cập phân hệ Barber."`).
     - Token không hợp lệ / bị giả mạo: Ném ngoại lệ `HTTP 401 Unauthorized` (`detail: "Token xác thực không hợp lệ hoặc đã hết hạn."`).
     - Token hợp lệ mang role `barber` hoặc `admin`: Giải mã payload, lấy `barber_id` và cho phép truy cập tài nguyên.
  3. **Độc quyền dữ liệu (Data Isolation):** Mỗi Barber chỉ có quyền xem và thao tác trên lịch hẹn của chính mình (`Appointment.barber_id == current_barber.barber_id`), tuyệt đối không can thiệp vào lịch của thợ khác.

### 4.2. Tầng Frontend: `BarberLayout.jsx`
- Layout tự động kiểm tra `user.role` từ `AuthContext`:
  - Nếu người dùng đăng nhập với tài khoản Khách hàng (`role === 'customer'`), giao diện sẽ **chặn toàn bộ nội dung** và hiển thị Card thông báo:  
    `🚫 403 - Quyền truy cập bị từ chối: Tài khoản của bạn mang vai trò Khách hàng (Customer). Bạn không có quyền truy cập vào Cổng công việc dành cho Barber.`
  - Cung cấp phím tắt an toàn quay về trang chủ khách hàng hoặc đăng nhập tài khoản khác.

---

## 5. HƯỚNG DẪN CÀI ĐẶT & CHẠY KIỂM THỬ

### 5.1. Khởi động ứng dụng
```bash
# 1. Chạy Backend
cd backend
.venv\Scripts\activate   # Trên Windows
uvicorn app.main:app --reload

# 2. Chạy Frontend
cd frontend
npm run dev
```
- Mở Swagger API: `http://localhost:8000/docs`
- Mở Frontend: `http://localhost:5173`

### 5.2. Chạy bộ kiểm thử tự động (Pytest)
Toàn bộ **61/61 unit test cases** đã được viết và kiểm thử pass 100%:
```bash
cd backend
.venv\Scripts\python -m pytest tests/test_services.py tests/test_barber.py tests/test_barber_appointments.py tests/test_barber_dashboard_and_reviews.py tests/test_booking_flow_integration.py tests/test_barber_rbac.py -v
```

### 5.3. Chạy riêng bộ kiểm thử phân quyền RBAC
```bash
cd backend
.venv\Scripts\python -m pytest tests/test_barber_rbac.py -v
```
**Kết quả: 12/12 test cases PASSED** khẳng định mọi API bảo vệ của Barber đều chặn hoàn toàn tài khoản Customer với mã `HTTP 403 Forbidden`.
