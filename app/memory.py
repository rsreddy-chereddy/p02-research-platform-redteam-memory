"""Long-term agent memory: Mem0 if MEMORY_BACKEND=mem0, else a small local JSON store.

Both expose add(user_id, text) and search(user_id, query, k) so the agent doesn't care which is used.
"""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path


class LocalMemory:
    def __init__(self, path: str = "memory.json"):
        self.path = Path(path)
        self._lock = threading.Lock()
        self.data: dict[str, list[str]] = json.loads(self.path.read_text()) if self.path.exists() else {}

    def add(self, user_id: str, text: str) -> None:
        with self._lock:
            items = self.data.setdefault(user_id, [])
            if text not in items:
                items.append(text)
            self.data[user_id] = items[-200:]
            self.path.write_text(json.dumps(self.data))

    def search(self, user_id: str, query: str, k: int = 3) -> list[str]:
        q = set(query.lower().split())
        items = self.data.get(user_id, [])
        scored = sorted(items, key=lambda t: -len(q & set(t.lower().split())))
        return [t for t in scored[:k] if q & set(t.lower().split())]


class Mem0Memory:
    def __init__(self):
        from mem0 import Memory
        self.m = Memory()

    def add(self, user_id: str, text: str) -> None:
        self.m.add(text, user_id=user_id)

    def search(self, user_id: str, query: str, k: int = 3) -> list[str]:
        res = self.m.search(query, user_id=user_id, limit=k)
        items = res.get("results", res) if isinstance(res, dict) else res
        return [r["memory"] for r in items]


def get_memory():
    if os.getenv("MEMORY_BACKEND") == "mem0":
        return Mem0Memory()
    return LocalMemory(os.getenv("MEMORY_PATH", "memory.json"))
