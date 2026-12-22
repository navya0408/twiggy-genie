import os
import socket
import tempfile
import threading
import time

# pytest loads this file before any test, so the app can never see the real database.
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-123456"

import pytest
import uvicorn


@pytest.fixture(scope="session")
def server_url():
    """One real server for the whole test run (MCP can only be started once)."""
    from tests.test_auth import app
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join()
