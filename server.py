import random
import socket
import sys
from typing import Optional, Tuple

HOST = "0.0.0.0"
PORT = 5000
VALID_MOVES = ("rock", "paper", "scissors")


def send_line(sock: socket.socket, message: str) -> None:
    sock.sendall((message + "\n").encode("utf-8"))


def recv_line(reader) -> Optional[str]:
    line = reader.readline()
    if not line:
        return None
    return line.rstrip("\n")


def judge(client_move: str, server_move: str) -> str:
    if client_move == server_move:
        return "draw"
    if (
        (client_move == "rock" and server_move == "scissors")
        or (client_move == "paper" and server_move == "rock")
        or (client_move == "scissors" and server_move == "paper")
    ):
        return "win"
    return "lose"


def handle_single_client(conn: socket.socket, addr) -> None:
    print(f"[+] Client connected: {addr}")
    with conn:
        reader = conn.makefile("r", encoding="utf-8", newline="\n")
        user_name = recv_line(reader)
        if not user_name:
            print("[-] Client disconnected before sending user_name.")
            return

        welcome = f"Welcome Game {user_name}"
        send_line(conn, welcome)
        print(f"[>] {welcome}")

        client_win_count = 0
        round_id = 1

        while client_win_count < 3:
            send_line(
                conn,
                f"INPUT_MOVE Round {round_id}: please enter rock/paper/scissors",
            )
            client_move = recv_line(reader)
            if client_move is None:
                print("[-] Client disconnected during game.")
                return

            client_move = client_move.strip().lower()
            if client_move not in VALID_MOVES:
                send_line(conn, "ERROR Invalid move. Use rock/paper/scissors.")
                continue

            server_move = random.choice(VALID_MOVES)
            result = judge(client_move, server_move)

            if result == "win":
                client_win_count += 1
                print(f"[Round {round_id}] server lose")
            elif result == "lose":
                print(f"[Round {round_id}] server win")
            else:
                print(f"[Round {round_id}] draw")

            send_line(conn, f"SERVER_MOVE {server_move}")
            send_line(conn, f"ROUND_RESULT {result}")
            send_line(conn, f"CLIENT_WINS {client_win_count}")

            round_id += 1

        send_line(conn, "GAME_OVER You won against server 3 times. Game finished.")
        print(f"[=] Game over for {user_name}.")


def parse_bind_target() -> Tuple[str, int]:
    host = HOST
    port = PORT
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
        host, port = parse_bind_target()
    except ValueError as exc:
        print(f"Argument error: {exc}")
        print("Usage: python server.py <bind_ip> <bind_port>")
        return

    if host in {"127.0.0.1", "localhost"}:
        print("Warning: assignment forbids using 127.0.0.1/localhost for grading.")

    print(f"Server starting on {host}:{port}")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_sock:
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind((host, port))
        server_sock.listen(5)
        print("[*] Listening for TCP connections...")

        try:
            while True:
                conn, addr = server_sock.accept()
                handle_single_client(conn, addr)
        except KeyboardInterrupt:
            print("\nServer stopped by user.")


if __name__ == "__main__":
    main()
