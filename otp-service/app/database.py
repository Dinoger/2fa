# Подключение к базе данных PostgreSQL через SQLAlchemy (асинхронный драйвер asyncpg)
# Адрес БД задаётся через переменную окружения DATABASE_URL.

import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

# Строка подключения: по умолчанию идёт в контейнер postgres через Docker-сеть
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://twofa_user:twofa_pass@postgres:5432/twofa"
)

# Движок: пул на 10 соединений, максимум 20 в пике
engine = create_async_engine(DATABASE_URL, echo=False, pool_size=10, max_overflow=20)
async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


# Базовый класс для моделей SQLAlchemy
class Base(DeclarativeBase):
    pass


# Генератор сессий: при успехе коммит, при ошибке откат, в любом случае закрытие
async def get_session() -> AsyncSession:
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
