from sqlalchemy import text
from app.core.database import engine

try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT DATABASE()"))
        print("Kết nối MySQL thành công!")
        print("Database:", result.scalar())

except Exception as e:
    print("Kết nối MySQL thất bại!")
    print(e)