import fcntl
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


def clean_name(name):
    if not isinstance(name, str):
        raise ValueError("invalid name")
    cleaned = name.strip()
    if not 1 <= len(cleaned) <= 40 or len(("x" + name + "x").splitlines()) != 1:
        raise ValueError("invalid name")
    return cleaned


def read_queue(path):
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []


def join(path, name):
    name = clean_name(name)
    path = Path(path)
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        names = read_queue(path)
        with path.open("a", encoding="utf-8") as queue:
            queue.write(name + "\n")
        return len(names) + 1


def take(path):
    path = Path(path)
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        names = read_queue(path)
        if not names:
            raise LookupError("empty")
        with NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as temp:
            temp_path = Path(temp.name)
            try:
                with temp:
                    temp.writelines(name + "\n" for name in names[1:])
                os.replace(temp_path, path)
            finally:
                temp_path.unlink(missing_ok=True)
        return names[0]
