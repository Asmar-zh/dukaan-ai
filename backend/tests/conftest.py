import os
import sys
import tempfile
from pathlib import Path

# Must be set before the app is imported so tests never touch the dev database
_db = Path(tempfile.mkdtemp()) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_db}"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from fastapi.testclient import TestClient

from main import app
from seed import seed


@pytest.fixture()
def client():
    # Entering the context runs the startup hook; reseed for isolation between tests
    with TestClient(app) as c:
        seed()
        yield c
