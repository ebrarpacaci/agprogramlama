from __future__ import annotations

import json
import socket
from typing import Any, Dict

from config import SOCKET_BUFFER_SIZE


def send_json(sock: socket.socket, payload: Dict[str, Any]) -> None:
    message = json.dumps(payload, ensure_ascii=False) + "\n"
    sock.sendall(message.encode("utf-8"))


def recv_json(sock: socket.socket) -> Dict[str, Any]:
    buffer = b""
    while b"\n" not in buffer:
        chunk = sock.recv(SOCKET_BUFFER_SIZE)
        if not chunk:
            break
        buffer += chunk

    if not buffer:
        raise ValueError("Boş veri alındı")

    line = buffer.split(b"\n", 1)[0].decode("utf-8")
    return json.loads(line)
