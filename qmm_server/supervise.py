"""Run a command for as long as the program that started this one wants it, and leave nothing of it behind.

The first line of standard input goes to the command. When standard input closes, the command ends with everything it
started. The system closes it when the other program dies, so a crash there ends here too.
"""

import os
import signal
import subprocess
import sys
import threading
from contextlib import suppress

import psutil


def main():
    done = threading.Event()
    for number in (signal.SIGINT, signal.SIGTERM):
        signal.signal(number, lambda *_: done.set())
    command = psutil.Popen(sys.argv[1:], stdin=subprocess.PIPE)

    def listen():
        with suppress(OSError), command.stdin:
            command.stdin.write(sys.stdin.buffer.readline())
        sys.stdin.buffer.read()
        done.set()

    def watch():
        command.wait()
        done.set()

    for wait in (listen, watch):
        threading.Thread(target=wait, daemon=True).start()

    started = {command}
    while True:  # look while the command runs, because what it started has no known parent afterwards
        ended = done.wait(1)
        with suppress(psutil.Error):
            started.update(command.children(recursive=True))
        if ended:
            break
    with suppress(psutil.Error):
        command.terminate()  # marimo then ends its kernels itself
    _, left = psutil.wait_procs(started, timeout=5)
    for process in left:
        with suppress(psutil.Error):
            process.kill()
    os._exit((command.wait() or 0) % 256)  # a thread may still be reading standard input


if __name__ == "__main__":
    main()
