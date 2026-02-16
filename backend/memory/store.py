from collections import defaultdict, deque
from typing import Dict, List

class MemoryStore:
    def __init__(self, max_messages: int = 20):
        self.max_messages = max_messages

        # session_id -> chat_id -> deque(messages)
        self.store: Dict[str, Dict[str, deque]] = defaultdict(
            lambda: defaultdict(lambda: deque(maxlen=self.max_messages))
        )

    def add(self, session_id: str, chat_id: str, role: str, content: str):
        self.store[session_id][chat_id].append({
            "role": role,
            "content": content
        })

    def get(self, session_id: str, chat_id: str) -> List[Dict[str, str]]:
        return list(self.store[session_id][chat_id])

    def list_chats(self, session_id: str) -> List[str]:
        return list(self.store[session_id].keys())


memory_store = MemoryStore()
