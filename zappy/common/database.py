from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from typing import Iterator

from zappy.common.config import database_path


@contextmanager
def connect(service: str) -> Iterator[sqlite3.Connection]:
    path = database_path(service)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=2)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        with connection:
            yield connection
    finally:
        connection.close()
