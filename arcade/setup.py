"""Build four independent offline game tools from verified downloads in the ignored lab cache."""

import shutil
from hashlib import sha256
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

SOURCE = Path("runs/tools/sources")

CACHE = SOURCE / "arcade"
PIN = "446ebbb8448570f5e70735449ed270223fc3c55e"
ARCHIVES = {
    "rail.zip": (
        "https://img.atcoder.jp/ahc043/de43f43a9c.zip",
        "be1de3e41c6a1b6897a2825635fc308b72b3b434f71a440599b09c32fb16bd70",
    ),
    "apple.zip": (
        "https://img.atcoder.jp/ahc058/UpvAVdx6.zip",
        "580fa32d99059c78dbe87310b6de771cb64c385c4bf461c7f2865336c9a99ac8",
    ),
    "same.zip": (
        "https://codeload.github.com/acatai/SameGame/zip/" + PIN,
        "203c30dfa6fc089bbd309476ee76b77d23d650ef0b62ac57e2e51615a2fd937d",
    ),
    "puzzles.deb": (
        "https://archive.ubuntu.com/ubuntu/pool/universe/s/sgt-puzzles/sgt-puzzles_20230410.71cf891-2build2_amd64.deb",
        "c83929406a36f9625cc4f3c28017ae6a94eb812da6d0dc343c8eb3f64a95b3f2",
    ),
}

# The original visualizers write HTML. Use the same judge functions without a renderer.
JUDGE = {
    "rail": "tools::judge(&input, &output, &mut vec![], &mut tools::Input::new()).unwrap().score",
    "apple": """{
        let input = tools::parse_input(&input);
        let out = tools::parse_output(&input, &output).unwrap();
        let (n, error) = tools::compute_score(&input, &out);
        assert!(error.is_empty(), "{}", error);
        n
    }""",
}


def archive(name):
    """Verify all third-party code before extraction. Keep the two public example sets out."""
    url, sha = ARCHIVES[name]
    path = CACHE / name
    if not path.is_file():
        with urlopen(url, timeout=45) as r:
            raw = r.read(8 << 20)
        if sha256(raw).hexdigest() != sha:
            raise ValueError(f"Unexpected download for {name}")
        path.write_bytes(raw)
    if sha256(path.read_bytes()).hexdigest() != sha:
        raise ValueError(f"Source changed for {name}")
    return path


def atcoder(name, tmp):
    root = tmp / name
    with ZipFile(archive(name + ".zip")) as package:
        for src in package.namelist():
            if src.startswith("tools/src/") or src in ("tools/Cargo.lock", "tools/Cargo.toml"):
                package.extract(src, root)
    root = root / "tools"
    (root / "src/bin/score.rs").write_text(
        """fn main() {
    let input = std::fs::read_to_string(std::env::args().nth(1).unwrap()).unwrap();
    let output = std::io::read_to_string(std::io::stdin()).unwrap();
    let value = """
        + JUDGE[name]
        + """;
    println!("{}", value);
}
""",
        encoding="utf8",
    )
    run(
        ["cargo", "build", "--locked", "--release", "-q", "-j2", "--bin", "gen", "--bin", "score"],
        cwd=root,
        check=True,
    )
    for binary in ("gen", "score"):
        shutil.copy2(root / "target/release" / binary, CACHE / (name + "-" + binary))


def samegame(tmp):
    """Supply a board via the original Java referee's input API. Its game rules stay unmodified."""
    target = CACHE / "java"
    target.mkdir(exist_ok=True)
    with ZipFile(archive("same.zip")) as package:
        for cls in ("GameState", "Constants", "Action", "ActionErrorException"):
            name = cls + ".java"
            (tmp / name).write_bytes(
                package.read("SameGame-" + PIN + "/src/main/java/com/codingame/game/engine/" + name)
            )
    for cls in (
        "game.Player",
        "gameengine.module.entities.GraphicEntityModule",
        "gameengine.module.entities.Text",
    ):
        domain, name = cls.rsplit(".", 1)
        (tmp / (name + ".java")).write_text(f"package com.codingame.{domain}; public class {name} {{}}\n")
    (tmp / "SoloGameManager.java").write_text("""package com.codingame.gameengine.core;
public class SoloGameManager<P> {
    public java.util.List<String> lines;
    public java.util.List<String> getTestCaseInput() { return lines; }
}
""")
    run(["javac", "-d", target, "arcade/SameReplay.java", *sorted(tmp.glob("*.java"))], check=True)
    run(["dpkg-deb", "-x", archive("puzzles.deb"), CACHE / "sgt"], check=True)


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="fieldbench-games-") as scratch:
        for name in JUDGE:
            atcoder(name, Path(scratch))
            print(name, "ready", flush=True)
        samegame(Path(scratch))
        print("same ready")
