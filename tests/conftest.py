import os

import pytest
from dotenv import load_dotenv

# Load environment variables.
load_dotenv(override=True)

# Point application imports to the dedicated test database.
test_database_url = os.getenv("TEST_DATABASE_URL")

if not test_database_url:
    raise ValueError("TEST_DATABASE_URL is not configured.")

os.environ["DATABASE_URL"] = test_database_url

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.database.base import Base
import backend.app.models


@pytest.fixture(scope="session")
def test_engine():
    database_url = os.getenv("TEST_DATABASE_URL")

    if not database_url.endswith("customer_support_test_db"):
        raise ValueError("Tests must use the dedicated test database.")

    engine = create_engine(database_url)

    Base.metadata.create_all(bind=engine)

    yield engine

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    with TestingSessionLocal() as session:
        yield session
