"""Start the game server:  python run_server.py  [--port 5555]"""

import argparse
import logging
import socket
import time
from pathlib import Path

from ttt.repository import SqliteMatchRepository
from ttt.server import GameServer


def lan_address():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))  # sends nothing, just picks an interface
            return s.getsockname()[0]
        except OSError:
            return "unknown"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5555)
    parser.add_argument("--db", default=str(Path(__file__).parent / "matches.db"))
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")
    db_path = Path(args.db).resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)  # make the folder if missing
    try:
        repository = SqliteMatchRepository(str(db_path))  # creates the file and table
    except Exception as e:
           raise SystemExit(f"Could not open the database at {db_path}: {e}")
    server = GameServer(repository, port=args.port)
    
    try:
        server.start()
    except OSError as e:
        raise SystemExit(f"Could not start on port {args.port}: {e}\n"
                         "Is the server already running? Try: python run_server.py --port 5556")
    print(f"Server is running on port {server.port}.")
    print("Same laptop:      connect to 127.0.0.1")
    print(f"Another laptop:   connect to {lan_address()}  (same Wi-Fi)")
    print("Press Ctrl+C to stop.\n", flush=True)
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopping...")
        server.stop()


if __name__ == "__main__":
    main()
