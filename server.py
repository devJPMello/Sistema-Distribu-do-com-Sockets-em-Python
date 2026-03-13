#!/usr/bin/env python3
"""
Servidor central do sistema distribuído de consulta de nós ativos.
Escuta conexões TCP, processa comandos dos clientes e mantém o estado dos nós.
"""

import socket
import threading
import time

# Configurações
HOST = "0.0.0.0"
PORT = 9999
NODE_TIMEOUT_SECONDS = 10
BUFFER_SIZE = 4096
ENCODING = "utf-8"


class NodeRegistry:
    """Registro em memória dos nós conectados com timestamp do último heartbeat."""

    def __init__(self, timeout_seconds: float = NODE_TIMEOUT_SECONDS):
        self._nodes: dict[str, float] = {}  # node_id -> last_heartbeat (timestamp)
        self._lock = threading.Lock()
        self._timeout = timeout_seconds

    def register(self, node_id: str) -> None:
        with self._lock:
            self._nodes[node_id] = time.monotonic()

    def heartbeat(self, node_id: str) -> bool:
        """Atualiza o heartbeat do nó. Retorna True se o nó estava registrado."""
        with self._lock:
            if node_id not in self._nodes:
                return False
            self._nodes[node_id] = time.monotonic()
            return True

    def remove(self, node_id: str) -> None:
        with self._lock:
            self._nodes.pop(node_id, None)

    def get_active_nodes(self) -> list[str]:
        """Retorna apenas nós ativos (heartbeat nos últimos timeout_seconds)."""
        now = time.monotonic()
        with self._lock:
            active = [
                nid for nid, ts in self._nodes.items()
                if (now - ts) <= self._timeout
            ]
        return sorted(active)

    def is_registered(self, node_id: str) -> bool:
        with self._lock:
            if node_id not in self._nodes:
                return False
            return (time.monotonic() - self._nodes[node_id]) <= self._timeout


def read_message(conn: socket.socket) -> str | None:
    """Lê uma mensagem terminada em newline. Retorna None em caso de EOF/erro."""
    buffer = []
    while True:
        try:
            data = conn.recv(BUFFER_SIZE)
            if not data:
                return None
            chunk = data.decode(ENCODING)
            if "\n" in chunk:
                buffer.append(chunk.split("\n", 1)[0])
                return "".join(buffer).strip()
            buffer.append(chunk)
        except (ConnectionResetError, ConnectionAbortedError, OSError):
            return None


def send_message(conn: socket.socket, message: str) -> None:
    """Envia uma mensagem terminada em newline."""
    try:
        conn.sendall((message.strip() + "\n").encode(ENCODING))
    except (ConnectionResetError, ConnectionAbortedError, OSError):
        pass


def handle_client(conn: socket.socket, addr: tuple, registry: NodeRegistry) -> None:
    """Processa mensagens de um cliente em uma thread dedicada."""
    node_id: str | None = None
    try:
        while True:
            msg = read_message(conn)
            if msg is None:
                break

            parts = msg.split(":", 1)
            cmd = parts[0].strip().upper()
            arg = parts[1].strip() if len(parts) > 1 else ""

            if cmd == "REGISTER":
                if not arg:
                    send_message(conn, "ERROR:INVALID_NODE_ID")
                    continue
                node_id = arg
                registry.register(node_id)
                send_message(conn, "OK:REGISTERED")
                print(f"[{addr}] Nó registrado: {node_id}")

            elif cmd == "HEARTBEAT":
                if not arg:
                    send_message(conn, "ERROR:INVALID_NODE_ID")
                    continue
                if registry.heartbeat(arg):
                    send_message(conn, "OK:HEARTBEAT")
                else:
                    send_message(conn, "ERROR:NOT_REGISTERED")

            elif cmd == "LIST":
                nodes = registry.get_active_nodes()
                send_message(conn, "NODES:" + ",".join(nodes) if nodes else "NODES:")

            elif cmd == "QUIT":
                if not arg:
                    send_message(conn, "ERROR:INVALID_NODE_ID")
                    continue
                registry.remove(arg)
                send_message(conn, "OK:BYE")
                print(f"[{addr}] Nó desconectado: {arg}")
                break

            else:
                send_message(conn, "ERROR:UNKNOWN_COMMAND")
    finally:
        if node_id:
            registry.remove(node_id)
        try:
            conn.close()
        except OSError:
            pass


def main() -> None:
    registry = NodeRegistry(timeout_seconds=NODE_TIMEOUT_SECONDS)
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind((HOST, PORT))
        server.listen()
        print(f"Servidor escutando em {HOST}:{PORT}")
        print(f"Nós expiram após {NODE_TIMEOUT_SECONDS}s sem heartbeat.\n")
        while True:
            conn, addr = server.accept()
            thread = threading.Thread(
                target=handle_client,
                args=(conn, addr, registry),
                daemon=True,
            )
            thread.start()
    except KeyboardInterrupt:
        print("\nEncerrando servidor...")
    finally:
        server.close()


if __name__ == "__main__":
    main()
