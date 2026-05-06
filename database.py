from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

SQLALCHEMY_DATABASE_URL = "sqlite+aiosqlite:///./blog.db"

engine = create_async_engine(
SQLALCHEMY_DATABASE_URL,
connect_args={"check_same_thread":False}
)

AsynSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False # prevents issues with expired objects after commit
)


class Base(DeclarativeBase):
    pass

async def get_db():
   async with AsynSessionLocal() as session:
        yield session