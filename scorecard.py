"""Build an offline FieldBench scorecard from a verified export.

Use the published scorecard itself as the template. Replace its numerical
payload in a new file, so running another study cannot change the original.
"""

import argparse
import json
from pathlib import Path

from field.data import AREAS, HIDDEN, NAMES, TASKS, read
from report import analyze

TEMPLATE = Path(__file__).resolve().with_name("scorecard.html")
MARKER = '<script type="application/json" id="scores">'
TITLES = {
    ("astra", "gpt-6.3-astra"): "Astra 6.3",
    ("sol", "gpt-6-sol"): "Sol",
    ("opus56", "claude-opus-5-6"): "Opus 5.6",
    ("opus55", "claude-opus-5-5"): "Opus 5.5",
    ("opus48", "claude-opus-4-8"): "Opus 4.8",
}
NOTES = {
    "all": "Four areas get equal weight. Control uses a fixed strategy per task, chosen on practice cases.",
    "planning": "Lower costs are better. Divide the starter’s cost by the program’s cost on matching inputs.",
    "services": "A simulator measures outage delays, recovery time and durable writes. Higher ratios mean lower cost.",
    "games": "The objectives are cash, points and log-scaled apple harvests. Every game has a fixed move limit.",
}


def screen(row, category, labels):
    """Only the planned overall comparisons use simultaneous screening limits."""
    registered = category == "all" and "screen" in row
    r = row["screen"] if registered else row["ordinary"][category]
    note = "This comparison is descriptive. The interval shows how sensitive the ratio is to the tasks and attempts sampled."
    if registered:
        if r["verdict"] == "uncertain":
            note = "The interval is too wide to establish a lead over 5% or a practical tie."
        elif r["verdict"] == "tie":
            note = "The whole interval falls inside the study’s 5% tolerance for a practical tie."
        else:
            name = labels[row[r["verdict"]]]
            note = f"The full interval supports a lead of more than 5% for {name} on these tasks."
    if r["interval"][1] is None:
        note += " An upper limit of ∞ means some resamples gave the second model a zero score."
    if r["interval"][0] == 0:
        note += " Some resamples gave the first model a zero score."
    return {"range": r["interval"], "level": "97.5%" if registered else "95%", "note": note}


def payload(data, study):
    """Share only scores, short labels and comparison intervals with the page."""
    rows = [data[s]["index"] for s in ("primary", "repeat")]
    labels = {m: TITLES.get((m, spec["model"]), m) for m, spec in study["models"].items()}
    labels["control"] = "Control"
    if set(rows[0]) != set(rows[1]) or set(rows[0]) != set(labels):
        raise ValueError("The two sets must cover the same models")
    unit = {"cycles": "CPU cycles", "thread-ns": "thread CPU time", "elapsed-ns": "elapsed time"}[
        study["meter"]
    ]
    categories = ["all", *AREAS]
    grades = {}
    groups = [{"title": "Summary", "values": categories}]
    for key in [*categories, *TASKS]:
        bucket = "tasks" if key in TASKS else "scores"
        card = {
            "label": NAMES[key][0] if key in TASKS else "Overall" if key == "all" else key.title(),
            "scores": {m: [r[m][bucket][key] for r in rows] for m in labels},
        }
        if key in TASKS:
            card["loads"] = {m: rows[0][m]["loads"][key] for m in labels}
            left, right = NAMES[key][1:]
            card["note"] = (
                f"Workloads in order are {left} and {right}. Each has {HIDDEN[key]} cases per attempt."
            )
            missing = [labels[m] for m in labels for t, _ in rows[0][m]["missing"] if t == key]
            if missing:
                card["note"] += " Missing submissions by " + ", ".join(missing) + "."
        elif key == "speed":
            card["note"] = (
                f"A 2× gain means the program used half the starter’s {unit} for the same correct answers."
            )
        else:
            card["note"] = NOTES[key]
        grades[key] = card
    for area, tasks in AREAS.items():
        groups.append({"title": area.title(), "values": tasks})
    pairs = []
    for row in data["primary"]["comparisons"]:
        a, b = row["first"], row["second"]
        pairs.append(
            {
                "label": labels[a] + " / " + labels[b],
                "first": a,
                "second": b,
                "intervals": {key: screen(row, key, labels) for key in categories},
            }
        )
    return {
        "models": list(study["models"]),
        "labels": labels,
        "groups": groups,
        "grades": grades,
        "pairs": pairs,
    }


def render(template, content):
    """Embed inert JSON. Escape less-than signs so data cannot close the script element."""
    if template.count(MARKER) != 1:
        raise ValueError("Expected one score block")
    before, after = template.split(MARKER)
    _, end, tail = after.partition("</script>")
    if not end:
        raise ValueError("Unterminated score block")
    encoded = json.dumps(content, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return before + MARKER + encoded.replace("<", r"\u003c") + end + tail


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path("results"))
    parser.add_argument("--output", type=Path, required=True, help="a new HTML file")
    args = parser.parse_args()
    data = analyze(args.directory)
    study = read(args.directory / "study-lock.json")
    content = payload(data, {**study, "models": data["models"]})
    page = render(TEMPLATE.read_text(encoding="utf-8"), content)
    with args.output.open("x", encoding="utf-8") as out:
        out.write(page)


if __name__ == "__main__":
    main()
