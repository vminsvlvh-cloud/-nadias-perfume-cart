import os
import socket
from pathlib import Path

os.environ["CREWAI_STORAGE_DIR"] = str(Path(__file__).parent / ".crewai-test-storage")

import pytest


@pytest.fixture(autouse=True)
def offline(monkeypatch, tmp_path):
    def refuse(*args, **kwargs):
        raise RuntimeError("test tried to use the network")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setenv("PERFUME_SPREADSHEET_ID", "sheet-123")
    monkeypatch.setenv("MODEL", "openai/gpt-5.6-terra")
    monkeypatch.chdir(tmp_path)
