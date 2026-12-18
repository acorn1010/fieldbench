"""Build the optional Linux thread clock with the local Node headers."""

import shutil
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    node = shutil.which("node")
    if not node or sys.platform != "linux":
        raise SystemExit("Use the Linux Node installation.")
    if Path("runs/field-2/lock.json").exists():
        raise SystemExit("Do not change the timer in a locked study.")
    target = Path("runs/tools/thread.node")
    target.parent.mkdir(parents=True, exist_ok=True)
    include = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(node).resolve().parents[1] / "include/node"
    if not (include / "node_api.h").is_file():
        raise SystemExit("Pass the directory containing your Node installation's node_api.h.")
    subprocess.run(
        ["c++", "-O2", "-fPIC", "-shared", "-I", include, "native/thread.cpp", "-o", target], check=True
    )
    subprocess.run(
        ["node", "-e", "console.log(require('./runs/tools/thread.node').nanoseconds())"], check=True
    )
