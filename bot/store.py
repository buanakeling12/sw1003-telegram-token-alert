"""JSON state store: per-chat watchlists, thresholds, last snapshots."""
from __future__ import annotations
import json, os, threading

class Store:
    def __init__(self, path: str):
        self.path = path
        self.lock = threading.Lock()
        self.data = {"chats": {}}
        if os.path.exists(path):
            try:
                with open(path) as f:
                    self.data = json.load(f)
            except (ValueError, OSError):
                pass

    def save(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.data, f)
        os.replace(tmp, self.path)

    def chat(self, chat_id: str) -> dict:
        return self.data["chats"].setdefault(str(chat_id), {
            "tokens": {}, "wallets": {},
            "cfg": {"price_pct": 10.0, "volume_spike_x": 3.0}})
