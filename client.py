import socket
import threading
import sys

HOST = "127.0.0.1"
PORT = 5000
HEARTBEAT_INTERVAL = 3


def send_command(sock, command):
    """Send a command and return the server's response."""
    sock.sendall((command + "\n").encode("utf-8"))
    data = sock.recv(1024)
    return data.decode("utf-8").strip()


def heartbeat_loop(sock, node_id, stop_event):
    """Background thread that sends periodic heartbeats."""
    while not stop_event.is_set():
        try:
            response = send_command(sock, f"HEARTBEAT:{node_id}")
            print(f"  [heartbeat] {response}")
        except (ConnectionResetError, BrokenPipeError, OSError):
            print("  [heartbeat] Connection lost.")
            break
        stop_event.wait(HEARTBEAT_INTERVAL)


def print_menu():
    print("\n--- Commands ---")
    print("  1) LIST        - show active nodes")
    print("  2) QUIT        - disconnect and exit")
    print("  (heartbeats are sent automatically)")
    print("----------------")


def main():
    if len(sys.argv) < 2:
        print(f"Usage: python {sys.argv[0]} <node_id>")
        sys.exit(1)

    node_id = sys.argv[1]

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((HOST, PORT))
    except ConnectionRefusedError:
        print(f"Could not connect to server at {HOST}:{PORT}")
        sys.exit(1)

    response = send_command(sock, f"REGISTER:{node_id}")
    print(f"[REGISTER] {response}")
    if not response.startswith("OK"):
        sock.close()
        sys.exit(1)

    stop_event = threading.Event()
    hb_thread = threading.Thread(
        target=heartbeat_loop, args=(sock, node_id, stop_event), daemon=True
    )
    hb_thread.start()

    print_menu()

    try:
        while True:
            choice = input("> ").strip()

            if choice == "1":
                response = send_command(sock, "LIST")
                if response.startswith("NODES:"):
                    node_list = response[len("NODES:"):]
                    if node_list:
                        print("Active nodes: " + node_list)
                    else:
                        print("No active nodes.")
                else:
                    print(response)

            elif choice == "2":
                response = send_command(sock, f"QUIT:{node_id}")
                print(f"[QUIT] {response}")
                break

            else:
                print("Invalid option. Use 1 (LIST) or 2 (QUIT).")
    except (KeyboardInterrupt, EOFError):
        print("\nDisconnecting...")
        try:
            send_command(sock, f"QUIT:{node_id}")
        except OSError:
            pass
    finally:
        stop_event.set()
        hb_thread.join(timeout=2)
        sock.close()
        print("Connection closed.")


if __name__ == "__main__":
    main()
