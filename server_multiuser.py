import random
import socket
import sys
import threading
from typing import Dict, List, Optional, Set, Tuple

HOST = "0.0.0.0" 
PORT = 5001
TOTAL_ROUNDS = 3
VALID_MOVES = ("rock", "paper", "scissors")


def send_line(sock: socket.socket, message: str) -> None:
    sock.sendall((message + "\n").encode("utf-8"))


def recv_line(reader) -> Optional[str]:
    line = reader.readline()
    if not line:
        return None
    return line.rstrip("\n")


def beats(a: str, b: str) -> bool:
    return (
        (a == "rock" and b == "scissors")
        or (a == "paper" and b == "rock")
        or (a == "scissors" and b == "paper")
    )


def calc_round_winners(round_moves: Dict[str, str]) -> List[str]:
    unique_moves = set(round_moves.values())
    if len(unique_moves) != 2:
        return []

    m1, m2 = tuple(unique_moves)
    winning_move = m1 if beats(m1, m2) else m2
    return [name for name, mv in round_moves.items() if mv == winning_move]


def scoreboard_table(scores: Dict[str, int]) -> List[str]:
    lines = ["Name   | Score", "-------|------"]
    for name, score in scores.items():
        lines.append(f"{name:<6} | {score}")
    return lines


def normalize_name(raw_name: str, used_names: Set[str]) -> str:
    name = raw_name.strip() or "User"
    if name == "Server":
        name = "User"

    base = name
    idx = 2
    while name in used_names or name == "Server":
        name = f"{base}_{idx}"
        idx += 1
    used_names.add(name)
    return name


def recv_valid_move(conn: socket.socket, reader, name: str, round_id: int) -> Optional[str]:
    send_line(conn, f"INPUT_MOVE Round {round_id}: please enter rock/paper/scissors")
    while True:
        mv = recv_line(reader)
        if mv is None:
            return None
        mv = mv.strip().lower()
        if mv in VALID_MOVES:
            return mv
        send_line(conn, "ERROR Invalid move. Use rock/paper/scissors.")
        send_line(conn, f"INPUT_MOVE Round {round_id}: please enter rock/paper/scissors")
        print(f"[Round {round_id}] {name} gave invalid move: {mv}")


def parse_bind_target() -> Tuple[str, int]:
    host = HOST
    port = PORT
    if len(sys.argv) >= 2:
        host = sys.argv[1]
    if len(sys.argv) >= 3:
        try:
            port = int(sys.argv[2])
        except ValueError:
            raise ValueError("Port must be an integer, e.g. 5001")
    if port <= 0 or port > 65535:
        raise ValueError("Port must be between 1 and 65535")
    return host, port


def main() -> None:
    try:
        host, port = parse_bind_target()
    except ValueError as exc:
        print(f"Argument error: {exc}")
        print("Usage: python server_multiuser.py <bind_ip> <bind_port>")
        return

    if host in {"127.0.0.1", "localhost"}:
        print("Warning: assignment forbids using 127.0.0.1/localhost for grading.")

    print(f"Multi-user server starting on {host}:{port}")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_sock:
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind((host, port))
        server_sock.listen(5)
        print("[*] Waiting for 2 clients...")

        clients: List[socket.socket] = []
        readers = []
        names = []
        used_names: Set[str] = set()

        for i in range(2):
            conn, addr = server_sock.accept()
            reader = conn.makefile("r", encoding="utf-8", newline="\n")
            raw_name = recv_line(reader)
            if not raw_name:
                conn.close()
                raise RuntimeError("Client disconnected before sending user_name.")

            name = normalize_name(raw_name, used_names)
            clients.append(conn)
            readers.append(reader)
            names.append(name)
            send_line(conn, f"Welcome Game {name}")
            print(f"[+] Client {i + 1} connected: {addr}, name={name}")
            if i == 0:
                send_line(conn, "Waiting for player 2 to connect...")

        scores = {"Server": 0, names[0]: 0, names[1]: 0}
        send_text = (
            f"Both players connected: {names[0]}, {names[1]}. "
            f"Game will run for {TOTAL_ROUNDS} rounds."
        )
        for conn in clients:
            send_line(conn, send_text)

        completed_rounds = 0

        for round_id in range(1, TOTAL_ROUNDS + 1):
            print(f"\n=== Round {round_id} ===")
            server_move = random.choice(VALID_MOVES)
            result_moves: Dict[str, Optional[str]] = {names[0]: None, names[1]: None}
            lock = threading.Lock()

            def collect(idx: int) -> None:
                mv = recv_valid_move(clients[idx], readers[idx], names[idx], round_id)
                with lock:
                    result_moves[names[idx]] = mv

            threads = [
                threading.Thread(target=collect, args=(0,), daemon=True),
                threading.Thread(target=collect, args=(1,), daemon=True),
            ]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

            if result_moves[names[0]] is None or result_moves[names[1]] is None:
                for conn in clients:
                    try:
                        send_line(conn, "GAME_OVER A player disconnected. Game terminated.")
                    except OSError:
                        pass
                print("[-] A player disconnected. Stop game.")
                break

            round_moves = {
                "Server": server_move,
                names[0]: str(result_moves[names[0]]),
                names[1]: str(result_moves[names[1]]),
            }
            winners = calc_round_winners(round_moves)

            if winners:
                for w in winners:
                    scores[w] += 1
                round_text = f"ROUND_RESULT Winners: {', '.join(winners)} (+1 point each)"
            else:
                round_text = "ROUND_RESULT Draw / cyclic clash, no points this round"

            info_text = (
                f"ROUND_INFO Round {round_id} moves -> "
                f"Server={round_moves['Server']}, {names[0]}={round_moves[names[0]]}, "
                f"{names[1]}={round_moves[names[1]]}"
            )
            print(info_text)
            print(round_text)

            for conn in clients:
                send_line(conn, info_text)
                send_line(conn, round_text)
                send_line(conn, "SCOREBOARD")
                for line in scoreboard_table(scores):
                    send_line(conn, line)

            completed_rounds += 1

        print("\n=== Final Scoreboard ===")
        for line in scoreboard_table(scores):
            print(line)

        for conn in clients:
            try:
                if completed_rounds == TOTAL_ROUNDS:
                    send_line(conn, "GAME_OVER Game finished after 3 rounds.")
                for line in scoreboard_table(scores):
                    send_line(conn, line)
            except OSError:
                pass
            conn.close()


if __name__ == "__main__":
    main()
