
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    text,
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.sql import quoted_name

from app.database.session import Base


class User(Base):
    __tablename__ = quoted_name("USER", True)
    __table_args__ = {"schema": "dbo"}

    user_id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(100), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(10), nullable=False)
    is_active = Column(Boolean, nullable=False, server_default=text("1"))
    created_at = Column(DateTime, nullable=False)


class Worker(Base):
    __tablename__ = "WORKER"
    __table_args__ = {"schema": "dbo"}

    worker_id = Column(Integer, primary_key=True, autoincrement=True)

    user_id = Column(
        Integer,
        ForeignKey("dbo.USER.user_id"),
        nullable=False,
        unique=True,
    )

    full_name = Column(String(150), nullable=False)
    job_title = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=True)
    status = Column(String(10), nullable=False)
    registered_at = Column(DateTime, nullable=False)


class FaceEncoding(Base):
    __tablename__ = "FACE_ENCODING"
    __table_args__ = {"schema": "dbo"}

    face_id = Column(Integer, primary_key=True, autoincrement=True)

    worker_id = Column(
        Integer,
        ForeignKey("dbo.WORKER.worker_id", ondelete="CASCADE"),
        nullable=False,
    )

    embedding = Column(LargeBinary, nullable=False)
    image_path = Column(String(500), nullable=True)
    created_at = Column(DateTime, nullable=False)
