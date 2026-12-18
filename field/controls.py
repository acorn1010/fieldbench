"""Pick one of two preset improvements or the starter using practice feedback only.

This is a low-cost check of headroom, not a claim of an optimal reference.
Both alternatives have the same guest and practice limits as the model authors.
"""

from . import data, runner, tasks


def pick(gains):
    """Prefer the starter on a tie. Never choose per load or by hidden reward."""
    if any(len(v) != 2 for v in gains):
        raise ValueError("Expected two conditions")
    return max(range(len(gains)), key=lambda i: runner.geometric(gains[i]))


def source(name, variant):
    if variant == 0:
        return tasks.starter(name)
    if variant not in (1, 2):
        raise ValueError("Unknown control")
    if name == "mesh":
        code = tasks.starter(name).replace("return cells", "return improve(side, flows, cells)")
        code += "\n" + (tasks.FILES / "controls/mesh.js").read_text()
    elif name == "backbone":
        code = tasks.starter(name).replace(
            "price, delay], i) => {",
            "price, delay], i) => {\n    delay = price + (MODE === 1 ? 1 : 6) * delay",
        )
    elif name == "same":
        code = (
            tasks.starter(name)
            .replace(
                "const moves = []",
                """const moves = []
  const freq = [0,0,0,0,0]
  for (const row of board) {
    for (const c of row) {
      freq[c]++
    }
  }
  const colors = [0,1,2,3,4].sort((a,b) => freq[b]-freq[a])
  const target = colors[MODE-1]""",
            )
            .replace("let best = []", "let best = []\n    let high = -Infinity")
        )
        code = code.replace(
            "if (group.length > best.length) {",
            """const merit = group.length - (color === target && step < turns-3 ? 300 : 0)
        if (group.length >= 2 && merit > high) {
          high = merit""",
        )
    elif name == "apple":
        code = tasks.starter(name).replace(
            "const line = cost[1].indexOf(Math.min(...cost[1]))",
            """const price = cost[1].map((v,j) =>
    (v+cost[2][j]/500)/Math.pow(yieldPerLine[j],MODE/2))
  const line = price.indexOf(Math.min(...price))""",
        )
        code = code.replace("t < 48", "t < 40").replace("t >= 48", "t >= 40")
    else:
        code = (tasks.FILES / "controls" / (name + ".js")).read_text()
    return f"const MODE = {variant}\n" + code


def calibrate(task):
    """Return development gains, then freeze one control choice for both hidden loads."""
    root = data.ROOT / "practice"
    gains = [[1, 1]]
    for mode in (1, 2):
        row = []
        for c in (0, 1):
            levels = data.read(data.path(root, task, c))
            ref = runner.reference(root, task, c)
            result = runner.grade(task, source(task, mode), levels, ref, rounds=3)
            row.append(result["gain"])
        gains.append(row)
    return {"gains": gains, "mode": pick(gains)}


if __name__ == "__main__":
    for task in data.TASKS:
        out = data.ROOT / "calibration" / (task + ".json")
        if not out.exists():
            data.save(out, calibrate(task))
        print(task, data.read(out), flush=True)
