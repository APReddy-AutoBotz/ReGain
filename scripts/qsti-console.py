"""Open the private QEMU serial console in an operator's Ubuntu terminal."""
import argparse
import os
from pathlib import Path
import select
import socket
import sys
import termios
import tty


def console(path):
    if not sys.stdin.isatty():
        raise ValueError("Open this console in an interactive terminal.")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as guest:
        guest.connect(str(path))
        print("QNX guest console. Press Ctrl+] at the shell prompt to return control.", flush=True)
        saved = termios.tcgetattr(sys.stdin.fileno())
        tty.setraw(sys.stdin.fileno())
        try:
            guest.sendall(b"\r")
            while True:
                readable, _, _ = select.select([guest, sys.stdin], [], [])
                if guest in readable:
                    data = guest.recv(4096)
                    if not data:
                        return
                    sys.stdout.buffer.write(data)
                    sys.stdout.buffer.flush()
                if sys.stdin in readable:
                    data = os.read(sys.stdin.fileno(), 4096)
                    if not data or b"\x1d" in data:
                        return
                    guest.sendall(data)
        finally:
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, saved)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("serial_socket", type=Path)
    console(parser.parse_args().serial_socket.expanduser())
