from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import Base, DB_BACKEND, SessionLocal, engine
from app.core.seed import seed_initial_data
import app.models  # noqa: F401 - nạp toàn bộ SQLAlchemy models để khởi tạo bảng
from app.routers import admin, appointments, auth, barber, customer, schedules, services

Base.metadata.create_all(bind=engine)
with SessionLocal() as _init_db:
    seed_initial_data(_init_db)

app = FastAPI(title="BarberHub API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1")
app.include_router(customer.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")
app.include_router(appointments.router, prefix="/api/v1")
app.include_router(schedules.router, prefix="/api/v1")
app.include_router(barber.router, prefix="/api/v1")
app.include_router(services.router, prefix="/api/v1")


@app.get("/")
def home():
    return {
        "message": "BarberHub API is running",
        "status": "success",
        "db_backend": DB_BACKEND,
    }


@app.get("/api/v1/health", tags=["health"])
def health():
    return {"status": "ok"}
