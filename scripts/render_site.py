import re
import sys
from pathlib import Path

version = sys.argv[1]
if not re.fullmatch(r"v-[0-9a-f]{40}", version):
    raise SystemExit("Expected a published v-<commit SHA> tag")
page = Path("part2/site/index.html").read_text(encoding="utf-8")
assert page.count("__VERSION__") == 1
Path("public").mkdir(exist_ok=True)
Path("public/index.html").write_text(page.replace("__VERSION__", version), encoding="utf-8")
