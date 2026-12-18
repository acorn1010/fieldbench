"""Fetch and build the external generators in runs/tools. Never publish the cache."""

from hashlib import sha256
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from arcade import setup
from field.data import ROOT

YCSB = "https://raw.githubusercontent.com/brianfrankcooper/YCSB/0.17.0/workloads/"
FILES = {
    "ycsb-core.jar": (
        "https://repo.maven.apache.org/maven2/site/ycsb/core/0.17.0/core-0.17.0.jar",
        "e1c64d09bfc642715428c2e53ec129b0a98a0e634ee32bf0ae77e5b4eebb3cda",
    ),
    "workloada": (YCSB + "workloada", "54b8ef52cd6056b4192377f80e557caf73ccf9eed22a471c217a3864ba26e80f"),
    "workloadc": (YCSB + "workloadc", "c5c6019eb1e8959a5ab3cb9058b34b0a8869e47cb74718630094b69ccf3f09e1"),
}


def ycsb():
    """Verify the original bytes before normalizing the final newline on workload text."""
    for name, (url, expected) in FILES.items():
        with urlopen(url, timeout=45) as response:
            raw = response.read(2 << 20)
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f"Unexpected download for {name}")
        if name.startswith("workload"):
            raw = raw.rstrip() + b"\n"
        (setup.SOURCE / name).write_bytes(raw)
    out = setup.SOURCE / "ycsb-bin"
    out.mkdir(exist_ok=True)
    run(["javac", "-classpath", setup.SOURCE / "ycsb-core.jar", "-d", out, "native/Trace.java"], check=True)


def main():
    """Build source adapters in a scratch directory and keep only the finished tools."""
    if (ROOT / "lock.json").exists():
        raise SystemExit("This checkout already hosts a locked run. Set up a fresh checkout.")
    setup.CACHE.mkdir(parents=True, exist_ok=True)
    ycsb()
    print("YCSB ready", flush=True)
    with TemporaryDirectory(prefix="fieldbench-build-") as scratch:
        for name in setup.JUDGE:
            setup.atcoder(name, Path(scratch))
            print(name, "ready", flush=True)
        setup.samegame(Path(scratch))
    print("same ready")


if __name__ == "__main__":
    main()
