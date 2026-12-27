"""Shared test setup.

`app.py` and `db.py` read their configuration from environment variables when
they are imported, so the variables must be set *before* `import app`.
Everything goes to a temporary directory: the real `images.db` and `uploads/`
are never touched.
"""
import os
import tempfile
from pathlib import Path

import pytest

_tmp = tempfile.TemporaryDirectory(prefix="simple-image-server-tests-")
os.environ["IMAGES_DB"] = str(Path(_tmp.name) / "images.db")
os.environ["UPLOAD_DIR"] = str(Path(_tmp.name) / "uploads")
os.environ["MAX_UPLOAD_SIZE"] = str(5 * 1024 * 1024)

from starlette.testclient import TestClient  # noqa: E402

import app as server  # noqa: E402


@pytest.fixture
def client():
    # The `with` block runs the app's lifespan, which creates the upload
    # directory and the `images` table.
    with TestClient(server.app) as client:
        yield client
