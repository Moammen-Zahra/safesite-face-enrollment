from sqlalchemy import Boolean, Column, DateTime, String, JSON, func
from app.database.session import Base

class Worker(Base):
    __tablename__ = "workers"

    # HR provisions this record before the worker enrolls.
    worker_id = Column(String(64), primary_key=True, index=True)
    full_name = Column(String(200), nullable=False)
    email = Column(String(320), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False, default="worker")
    is_active = Column(Boolean, nullable=False, default=True)

    # NULL means the worker has not enrolled yet.
    # JSON keeps the initial implementation portable; PostgreSQL stores 512 floats.
    face_embedding = Column(JSON, nullable=True)
    face_enrolled_at = Column(DateTime(timezone=True), nullable=True)
