import socket
import sys
from typing import Optional, Tuple

DEFAULT_SERVER_IP = "192.168.208.55"
DEFAULT_SERVER_PORT = 5000
VALID_MOVES = {"rock", "paper", "scissors"}


def send_line(sock: socket.socket, message: str) -> None:
    sock.sendall((message + "\n").encode("utf-8"))


def recv_line(reader) -> Optional[str]:
    line = reader.readline()
    if not line:
        return None
    return line.rstrip("\n")


def parse_target() -> Tuple[str, int]:
    host = DEFAULT_SERVER_IP
    port = DEFAULT_SERVER_PORT

    if len(sys.argv) >= 2:
        host = sys.argv[1]
    if len(sys.argv) >= 3:
        try:
            port = int(sys.argv[2])
        except ValueError:
            raise ValueError("Port must be an integer, e.g. 5000")

    if port <= 0 or port > 65535:
        raise ValueError("Port must be between 1 and 65535")

    return host, port


def main() -> None:
    try:
        host, port = parse_target()
    except ValueError as exc:
        print(f"Argument error: {exc}")
        print("Usage: python client.py <server_ip> <server_port>")
        return

    if host in {"127.0.0.1", "localhost"}:
        print("Warning: assignment forbids using 127.0.0.1/localhost for grading.")

    print(f"Target Server: {host}:{port}")

    user_name = input("Please enter your student ID (user_name): ").strip()
    while not user_name:
        user_name = input("user_name cannot be empty, please re-enter: ").strip()

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client_sock:
            client_sock.connect((host, port))
            reader = client_sock.makefile("r", encoding="utf-8", newline="\n")
            send_line(client_sock, user_name)

            while True:
                message = recv_line(reader)
                if message is None:
                    print("Connection closed by server.")
                    break

                if message.startswith("INPUT_MOVE"):
                    prompt = message[len("INPUT_MOVE") :].strip()
                    if prompt:
                        print(prompt)
                    move = input("Your move (rock/paper/scissors): ").strip().lower()
                    while move not in VALID_MOVES:
                        print("Invalid move. Please type rock, paper, or scissors.")
                        move = input("Your move (rock/paper/scissors): ").strip().lower()
                    send_line(client_sock, move)
                    continue

                if message.startswith("SERVER_MOVE"):
                    print(f"Server 出拳: {message[len('SERVER_MOVE') :].strip()}")
                    continue

                if message.startswith("ROUND_RESULT"):
                    print(f"本回合結果: {message[len('ROUND_RESULT') :].strip()}")
                    continue

                if message.startswith("CLIENT_WINS"):
                    print(f"你目前累積勝場: {message[len('CLIENT_WINS') :].strip()}")
                    continue

                if message.startswith("ROUND_INFO"):
                    print(message)
                    continue

                if message.startswith("SCOREBOARD"):
                    print("\n=== SCOREBOARD ===")
                    continue

                if message.startswith("ERROR"):
                    print(f"[Error] {message[len('ERROR') :].strip()}")
                    continue

                if message.startswith("GAME_OVER"):
                    print(message)
                    break

                print(message)
    except KeyboardInterrupt:
        print("\nClient interrupted by user.")
    except ConnectionRefusedError:
        print("Connection refused. Check server IP/port and firewall settings.")
    except OSError as exc:
        print(f"Network error: {exc}")


if __name__ == "__main__":
    main()
