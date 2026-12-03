import pytest
from backend.database import init_db


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "test_daily_brew.db"
    monkeypatch.setenv("DAILY_BREW_DB_PATH", str(db_file))
    init_db()
    yield
