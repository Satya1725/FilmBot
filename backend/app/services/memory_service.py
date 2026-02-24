from collections import defaultdict, deque

_MEMORY = defaultdict(lambda: deque(maxlen=6))

def add_turn(session: str, role: str, text: str):
    _MEMORY[session].append({"role": role, "text": text})

def get_memory(session: str):
    return list(_MEMORY[session])
