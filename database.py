import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

# 1. Initialize the Engine and Session Creator
DATABASE_URL = "sqlite:///coopllm.db"
engine = create_engine(
    DATABASE_URL, echo=False
)  # Set echo=True if you want to watch raw SQL logs stream
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# 2. Define the Declarative Base Inheritor
class Base(DeclarativeBase):
    pass


# 3. Model: The User Table
class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid.uuid4())
    )
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )


# 4. Model: The Encrypted Credentials Pool
class APIKeyModel(Base):
    __tablename__ = "api_keys"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), nullable=False)
    provider: Mapped[str] = mapped_column(
        String, nullable=False
    )  # 'openai', 'anthropic'
    encrypted_key_blob: Mapped[str] = mapped_column(String, nullable=False)
    key_status: Mapped[str] = mapped_column(
        String, default="ACTIVE"
    )  # 'ACTIVE', 'RATE_LIMITED'
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )


# Helper to build the physical files on deployment
def initialize_database():
    Base.metadata.create_all(bind=engine)
