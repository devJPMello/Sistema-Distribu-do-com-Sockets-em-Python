#!/usr/bin/env python3
"""
Cliente do sistema distribuído: representa um nó que se conecta ao servidor
para registrar, enviar heartbeats, consultar nós ativos e desconectar.
"""

import socket
import sys
import threading
import time

# Configurações padrão
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 9999
BUFFER_SIZE = 4096
ENCODING = "utf-8"
HEARTBEAT_INTERVAL = 3  # segundos entre heartbeats automáticos


def read_message(conn: socket.socket) -> str | None:
    """Lê uma mensagem terminada em newline."""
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


def send_message(conn: socket.socket, message: str) -> bool:
    """Envia uma mensagem terminada em newline. Retorna False em erro."""
    try:
        conn.sendall((message.strip() + "\n").encode(ENCODING))
        return True
    except (ConnectionResetError, ConnectionAbortedError, OSError):
        return False


def request(conn: socket.socket, message: str, lock: threading.Lock) -> str | None:
    """Envia mensagem e lê resposta de forma atômica (com lock)."""
    with lock:
        if not send_message(conn, message):
            return None
        return read_message(conn)


def heartbeat_loop(
    conn: socket.socket,
    node_id: str,
    stop_event: threading.Event,
    lock: threading.Lock,
) -> None:
    """Thread que envia HEARTBEAT periodicamente para manter o nó ativo."""
    while not stop_event.wait(HEARTBEAT_INTERVAL):
        resp = request(conn, f"HEARTBEAT:{node_id}", lock)
        if resp != "OK:HEARTBEAT":
            break


def run_client(host: str, port: int) -> None:
    conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        conn.connect((host, port))
    except (ConnectionRefusedError, OSError) as e:
        print(f"Erro ao conectar em {host}:{port}: {e}", file=sys.stderr)
        sys.exit(1)

    node_id: str | None = None
    heartbeat_stop = threading.Event()
    heartbeat_thread: threading.Thread | None = None
    sock_lock = threading.Lock()

    print("Conectado ao servidor. Comandos: REGISTER <id> | HEARTBEAT | LIST | QUIT")
    print("Use REGISTER <id> primeiro. Após registrar, heartbeats automáticos são enviados.\n")

    try:
        while True:
            try:
                line = input("> ").strip()
            except EOFError:
                break
            if not line:
                continue

            parts = line.split(maxsplit=1)
            cmd = parts[0].upper()
            arg = parts[1].strip() if len(parts) > 1 else ""

            if cmd == "REGISTER":
                if not arg:
                    print("Uso: REGISTER <node_id>")
                    continue
                if node_id:
                    print("Você já está registrado. Use QUIT antes de registrar outro nó.")
                    continue
                resp = request(conn, f"REGISTER:{arg}", sock_lock)
                if resp is None:
                    print("Erro ao enviar comando.")
                    break
                if resp == "OK:REGISTERED":
                    node_id = arg
                    print("Registrado com sucesso.")
                    heartbeat_stop.clear()
                    heartbeat_thread = threading.Thread(
                        target=heartbeat_loop,
                        args=(conn, node_id, heartbeat_stop, sock_lock),
                        daemon=True,
                    )
                    heartbeat_thread.start()
                else:
                    print(f"Resposta: {resp}")

            elif cmd == "HEARTBEAT":
                if not node_id:
                    print("Registre-se antes com REGISTER <id>.")
                    continue
                resp = request(conn, f"HEARTBEAT:{node_id}", sock_lock)
                if resp is None:
                    print("Erro ao enviar.")
                    break
                print(resp)

            elif cmd == "LIST":
                resp = request(conn, "LIST", sock_lock)
                if resp is None:
                    print("Erro ao enviar.")
                    break
                if resp.startswith("NODES:"):
                    nodes = resp[6:].strip()
                    if nodes:
                        print("Nós ativos:", nodes)
                    else:
                        print("Nenhum nó ativo.")
                else:
                    print(resp)

            elif cmd == "QUIT":
                if not node_id:
                    print("Nenhum nó registrado.")
                    continue
                heartbeat_stop.set()
                resp = request(conn, f"QUIT:{node_id}", sock_lock)
                if resp is None:
                    print("Erro ao enviar.")
                    break
                print(resp if resp else "(conexão fechada)")
                break

            else:
                print("Comando desconhecido. Use: REGISTER, HEARTBEAT, LIST, QUIT")
    finally:
        heartbeat_stop.set()
        try:
            conn.close()
        except OSError:
            pass


def main() -> None:
    host = DEFAULT_HOST
    port = DEFAULT_PORT
    if len(sys.argv) >= 2:
        host = sys.argv[1]
    if len(sys.argv) >= 3:
        try:
            port = int(sys.argv[2])
        except ValueError:
            print("Porta inválida.", file=sys.stderr)
            sys.exit(1)
    run_client(host, port)


if __name__ == "__main__":
    main()
