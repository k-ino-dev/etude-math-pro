import os
import tempfile
import pytest

# Force all pytest runs to use an isolated temporary SQLite database
# so the live production database (backend/data/math_prof.db) is NEVER touched.
_TEMP_DB_DIR = tempfile.mkdtemp(prefix="mathprof_pytest_")
_TEMP_DB_FILE = os.path.join(_TEMP_DB_DIR, "test_math_prof.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_TEMP_DB_FILE}"


@pytest.fixture(scope="session", autouse=True)
def verify_isolated_test_database():
    from backend.app import database
    assert _TEMP_DB_FILE in str(database.engine.url), (
        f"Test safety check failed: expected isolated DB {_TEMP_DB_FILE}, got {database.engine.url}"
    )
    yield
