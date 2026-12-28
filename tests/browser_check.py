"""Explicit browser suite. Run after building frontend/dist, from the project root."""
import socket
import subprocess
from threading import Thread

import uvicorn


def test_reader(accounts):
    client, password, _ = accounts
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(client.app, log_level="error"))
        thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            subprocess.run(
                ["node", "reader-check.mjs", str(listener.getsockname()[1])],
                cwd="frontend", input=password.encode(), check=True, timeout=150,
            )
        finally:
            server.should_exit = True
            thread.join(timeout=5)
