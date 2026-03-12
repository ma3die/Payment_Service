import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import NullPool
from fastapi.testclient import TestClient
from testcontainers.postgres import PostgresContainer

from src.db.base import AbsBase
from src.db.session import get_async_session
from src.bootstrap import create_app


@pytest.fixture(scope="session")
def postgres_container():
    """Запускаем контейнер с PostgreSQL один раз на всю сессию тестов."""
    with PostgresContainer("postgres:15") as postgres:
        yield postgres


@pytest_asyncio.fixture
async def engine(postgres_container):
    """Создаем движок, подключенный к тестовой БД в контейнере."""
    sync_url = postgres_container.get_connection_url()
    async_url = sync_url.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(
        async_url,
        echo=False,
        poolclass=NullPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(AbsBase.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def session(engine):
    """Создаем сессию для каждого теста. После теста удаляем все данные."""
    async_session_maker = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with async_session_maker() as session:
        yield session
    async with engine.begin() as conn:
        for table in reversed(AbsBase.metadata.sorted_tables):
            await conn.execute(table.delete())
    await engine.dispose()


@pytest.fixture
def client(session):
    """Тестовый клиент FastAPI с подменой зависимости get_async_session."""
    app = create_app()

    async def override_get_async_session():
        yield session

    app.dependency_overrides[get_async_session] = override_get_async_session
    return TestClient(app)


@pytest.fixture
def mock_bank_client(mocker):
    """Мок BankClient для изоляции от внешнего API."""
    mock = mocker.patch("src.services.payment_service.BankClient", autospec=True)
    instance = mock.return_value
    instance.start_payment = mocker.AsyncMock(return_value="test_bank_id_123")
    instance.refund_payment = mocker.AsyncMock()
    instance.check_payment = mocker.AsyncMock(return_value={"status": "success"})
    return instance
