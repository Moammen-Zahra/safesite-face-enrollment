
from sqlalchemy import (
    Boolean,
    Column,
    ForeignKey,
    Integer,
    LargeBinary,
    Unicode,
    text,
)
from sqlalchemy.dialects.mssql import DATETIME2
from sqlalchemy.sql import quoted_name

from app.database.session import Base


class User(Base):
    __tablename__ = quoted_name("USER", True)
    __table_args__ = {"schema": "dbo"}

    user_id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(Unicode(100), nullable=False, unique=True)
    password_hash = Column(Unicode(255), nullable=False)
    role = Column(Unicode(10), nullable=False)

    is_active = Column(
        Boolean,
        nullable=False,
        server_default=text("1"),
    )

    created_at = Column(
        DATETIME2(precision=0),
        nullable=False,
        server_default=text("SYSUTCDATETIME()"),
    )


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

    full_name = Column(Unicode(150), nullable=False)
    job_title = Column(Unicode(100), nullable=True)
    phone = Column(Unicode(30), nullable=True)

    status = Column(
        Unicode(10),
        nullable=False,
        server_default=text("N'Active'"),
    )

    registered_at = Column(
        DATETIME2(precision=0),
        nullable=False,
        server_default=text("SYSUTCDATETIME()"),
    )


class FaceEncoding(Base):
    __tablename__ = "FACE_ENCODING"
    __table_args__ = {"schema": "dbo"}

    face_id = Column(Integer, primary_key=True, autoincrement=True)

    worker_id = Column(
        Integer,
        ForeignKey(
            "dbo.WORKER.worker_id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    embedding = Column(LargeBinary, nullable=False)
    image_path = Column(Unicode(500), nullable=True)

    created_at = Column(
        DATETIME2(precision=0),
        nullable=False,
        server_default=text("SYSUTCDATETIME()"),
    )
