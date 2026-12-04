import os
import tempfile

import pytest

_tmp_dir = tempfile.mkdtemp()
_db_path = os.path.join(_tmp_dir, "test_kairox.db")
os.environ["KAIROX_DATABASE_URL"] = f"sqlite+aiosqlite:///{_db_path}"
os.environ["KAIROX_FAKE_MODE"] = "1"


@pytest.fixture(scope="session", autouse=True)
def _cleanup():
    yield
    if os.path.exists(_db_path):
        os.remove(_db_path)
