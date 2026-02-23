from sqlmodel import SQLModel, create_engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

# Async SQLite URL
DATABASE_URL = "sqlite+aiosqlite:///./threatpulse.db"

engine = create_async_engine(DATABASE_URL, echo=False, future=True)

async def init_db():
    # Import all models so their tables are registered with SQLModel metadata
    from app.models.user import User  # noqa: F401
    from app.models.scan_history import ScanHistory  # noqa: F401
    from app.models.honeypot import HoneypotAttack  # noqa: F401
    from app.models.schedule import Schedule  # noqa: F401
    from app.models.organization import Organization, OrgMembership  # noqa: F401
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all) # Resetting for schema changes
        await conn.run_sync(SQLModel.metadata.create_all)

async def get_session() -> AsyncSession:
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with async_session() as session:
        yield session
