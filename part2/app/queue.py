from pathlib import Path
from time import sleep


def clean_name(name):
    if not isinstance(name, str) or len(name.strip()) not in range(1, 41) or len(("x" + name + "x").splitlines()) != 1:
        raise ValueError("invalid name")
    return name.strip()


def read_queue(path):
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []


def join(path, name):
    name = clean_name(name)
    path = Path(path)
    names = read_queue(path)
    sleep(0.025)
    names.append(name)
    path.write_text("\n".join(names) + "\n", encoding="utf-8")
    return len(names)


def take(path):
    path = Path(path)
    names = read_queue(path)
    if not names:
        raise LookupError("empty")
    name = names.pop(0)
    path.write_text("".join(item + "\n" for item in names), encoding="utf-8")
    return name
