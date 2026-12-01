"""Script khởi tạo nhanh MySQL database `barberhub`, tạo toàn bộ bảng và seed dữ liệu mẫu.

Chạy sau khi điền mật khẩu MySQL vào `backend/.env`:
    cd backend
    .\.venv\Scripts\python.exe init_mysql.py
"""
from sqlalchemy import text

from app.core.database import Base, DB_BACKEND, SessionLocal, engine
from app.core.seed import seed_initial_data
import app.models  # noqa: F401


def main():
    print(f"Đang sử dụng database backend: {DB_BACKEND.upper()}")
    if DB_BACKEND != "mysql":
        print("⚠️  Chưa kết nối được MySQL! Hãy kiểm tra mật khẩu trong file `backend/.env` rồi chạy lại.")
        return

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
        with engine.connect() as conn:
            db_name = conn.execute(text("SELECT DATABASE()")).scalar()
            tables = [row[0] for row in conn.execute(text("SHOW TABLES")).fetchall()]
        print(f"✅ Kết nối MySQL thành công tới database `{db_name}`!")
        print(f"✅ Danh sách bảng đã sẵn sàng ({len(tables)} bảng): {', '.join(tables)}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
