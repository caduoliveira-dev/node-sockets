import socket
import threading
import time

HOST = "127.0.0.1"
PORT = 5000
HEARTBEAT_TIMEOUT = 10

nodes = {}
nodes_lock = threading.Lock()


def get_active_nodes():
    """Return list of node IDs whose last heartbeat is within the timeout."""
    now = time.time()
    with nodes_lock:
        return [
            nid for nid, info in nodes.items()
            if now - info["last_heartbeat"] <= HEARTBEAT_TIMEOUT
        ]


def cleanup_expired_nodes():
    """Background thread that removes expired nodes every 5 seconds."""
    while True:
        time.sleep(5)
        now = time.time()
        with nodes_lock:
            expired = [
                nid for nid, info in nodes.items()
                if now - info["last_heartbeat"] > HEARTBEAT_TIMEOUT
            ]
            for nid in expired:
                del nodes[nid]
                print(f"[EXPIRED] {nid} removed (no heartbeat)")


def handle_client(conn, addr):
    """Handle a single client connection, processing commands in a loop."""
    print(f"[CONNECTED] {addr}")
    try:
        while True:
            data = conn.recv(1024)
            if not data:
                break

            message = data.decode("utf-8").strip()
            print(f"[RECV] {addr} -> {message}")
            response = process_command(message, addr)
            #print(f"[SEND] {addr} <- {response}")
            conn.sendall((response + "\n").encode("utf-8"))

            if response == "OK:BYE":
                break
    except ConnectionResetError:
        print(f"[DISCONNECTED] {addr} (connection reset)")
    finally:
        conn.close()
        print(f"[CLOSED] {addr}")


def process_command(message, addr):
    """Parse and execute a protocol command, returning the response string."""
    if message.startswith("REGISTER:"):
        node_id = message[len("REGISTER:"):]
        if not node_id:
            return "ERROR:EMPTY_NODE_ID"
        with nodes_lock:
            nodes[node_id] = {
                "last_heartbeat": time.time(),
                "addr": addr,
            }
        print(f"[REGISTER] {node_id}")
        return "OK:REGISTERED"

    elif message.startswith("HEARTBEAT:"):
        node_id = message[len("HEARTBEAT:"):]
        with nodes_lock:
            if node_id not in nodes:
                return "ERROR:NOT_REGISTERED"
            nodes[node_id]["last_heartbeat"] = time.time()
        return "OK:HEARTBEAT"

    elif message == "LIST":
        active = get_active_nodes()
        if active:
            return "NODES:" + ",".join(active)
        return "NODES:"

    elif message.startswith("QUIT:"):
        node_id = message[len("QUIT:"):]
        with nodes_lock:
            if node_id in nodes:
                del nodes[node_id]
        print(f"[QUIT] {node_id}")
        return "OK:BYE"

    else:
        return "ERROR:UNKNOWN_COMMAND"


def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()
    server.settimeout(1.0)
    print(f"[SERVER] Listening on {HOST}:{PORT}")

    cleaner = threading.Thread(target=cleanup_expired_nodes, daemon=True)
    cleaner.start()

    try:
        while True:
            try:
                conn, addr = server.accept()
            except socket.timeout:
                continue
            thread = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            thread.start()
    except KeyboardInterrupt:
        print("\n[SERVER] Shutting down.")
    finally:
        server.close()


if __name__ == "__main__":
    main()
