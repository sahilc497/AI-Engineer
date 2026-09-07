import logging
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.config import settings
from app.database.models import Base

logger = logging.getLogger("app.database")

_engine = None
_session_maker = None

def _create_sqlite_engine():
    global _engine, _session_maker
    sqlite_path = settings.data_path / "app.db"
    sqlite_url = f"sqlite+aiosqlite:///{sqlite_path}"
    logger.info(f"Using SQLite database engine at {sqlite_path}")
    _engine = create_async_engine(sqlite_url, echo=False)
    _session_maker = async_sessionmaker(_engine, class_=AsyncSession, expire_on_commit=False)
    return _engine

def get_engine():
    global _engine, _session_maker
    if _engine is not None:
        return _engine

    db_url = settings.DATABASE_URL

    if db_url and "postgres" in db_url:
        try:
            logger.info("Initializing Supabase PostgreSQL engine (PgBouncer compatible)...")
            connect_args = {
                "statement_cache_size": 0,
                "prepared_statement_cache_size": 0,
                "server_settings": {"application_name": "ai_swe_system"}
            } if "asyncpg" in db_url else {}

            _engine = create_async_engine(
                db_url,
                echo=False,
                pool_pre_ping=True,
                pool_size=5,
                max_overflow=10,
                connect_args=connect_args
            )
            _session_maker = async_sessionmaker(_engine, class_=AsyncSession, expire_on_commit=False)
            return _engine
        except Exception as e:
            logger.warning(f"Failed to configure Postgres engine ({e}), falling back to SQLite.")
            return _create_sqlite_engine()

    return _create_sqlite_engine()

def get_session() -> AsyncSession:
    """Returns an AsyncSession instance, initializing the engine on demand."""
    get_engine()
    return _session_maker()

class _SessionMakerProxy:
    """Proxy callable to allow `async with AsyncSessionLocal() as session:` anytime."""
    def __call__(self, *args, **kwargs):
        get_engine()
        return _session_maker(*args, **kwargs)

AsyncSessionLocal = _SessionMakerProxy()

async def init_db():
    global _engine, _session_maker
    eng = get_engine()
    try:
        async with eng.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables verified and initialized.")
    except Exception as e:
        logger.warning(f"Postgres schema init failed ({e}). Switching to local SQLite database.")
        eng = _create_sqlite_engine()
        async with eng.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Local SQLite database tables initialized.")

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with get_session() as session:
        try:
            yield session
        finally:
            await session.close()
