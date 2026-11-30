from logging.config import fileConfig

from alembic import context

from app.core.config import settings
from app.core.database import Base
from app import models

# Alembic Config
config = context.config

# Cấu hình logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Lấy DATABASE_URL từ file .env
config.set_main_option(
    "sqlalchemy.url",
    settings.DATABASE_URL.replace("%", "%%")
)

# Metadata của SQLAlchemy
target_metadata = Base.metadata