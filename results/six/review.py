"""Print anonymous reviewer packets or decode the recorded reviews and check the win rule."""
from statistics import fmean
import sys

brief = """Independent blind methods review. No tools or other sources. Use only these anonymized briefs. Score utility for distinguishing advanced AI agents as capability increases. Give five integer scores each 0–20 in order H (frontier headroom), I (integrity against gaming/leakage), R (repeatability), T (transfer to real work and breadth), V (validation including humans and independent samples). 10 means useful with major limitations, 15 strong with limitations, 20 exceptional demonstrated. Equal weight. Give totals, reasons, unresolved concerns and flag recognition. Do not rely on reputation or speculate about ownership."""
cards = {
    "RE-Bench": "Seven open-ended research engineering tasks optimize numerical objectives using compute. Multiple agents and 71 eight-hour runs by 61 experts. Comparable budgets and reference solutions. Some scores need manual checks for shortcuts. Small fixed set, hardware and duration influence results.",
    "FieldBench 4": "Twelve optimization tasks spanning planning, algorithm speed, service design and games. Relative improvements over starters on 408 generated cases plus another draw, independent validators and isolated timed speed tests. Five models, three attempts, no humans. Fixed sizes and disclosed author exceptions.",
    "ARC-AGI-3": "Multi-stage interactive puzzles. Infer rules on novel games, two sets of 55 held-out games and 25 public. Human median action baselines, per-game completion and efficiency caps. Fixed games with evaluators and model comparisons. Generalization beyond games uncertain.",
    "FieldBench 6": "Seven tasks across database repairs, services, replication, simulated instruments and caching. Fresh cases, distribution shifts, extendable levels, quality discounted by measured work. Isolated deterministic replays and separate arithmetic checks. Two models’ 20 older programs on two tasks only. Six policies checked against short production access samples. No human runs.",
    "Humanity's Last Exam": "Broad fixed expert-authored academic questions with short answers across disciplines and images. Accuracy and calibration, public and held-out questions. Many models, expert contributors. Limited interaction and finite answer set.",
    "SWE-bench Pro v2": "642 real software change tasks in 11 public repositories. Reproducible containers, hardened hidden tests, restricted network, reference patches, expert review, multiple models and agent tools. Public code exposure, pass on first try, finite test coverage. Separate hard subset selected from frontier failures.",
    "FrontierCS 2": "Research codebases with central contributions removed. Hidden workloads, multiple metrics, pass requires beating the original across metrics. Statistical index uses reference margins, difficulty and task resampling. Multiple models and published harness exceptions. Public paper exposure and possible recall. Some tasks private.",
    "MLE-bench": "75 past data science competitions with public data split again for testing, per-competition metrics, standings relative to historical participants, headline fraction earning medals. Published scripts, varied agent runs. Training can be expensive and nondeterministic. Human conditions differ.",
}

updated = "Seven tasks across database repairs, services, replication, simulated instruments and caching. Fresh shifts and extendable levels. Quality discounted by measured work. Reproducible code, isolated deterministic replay, separate arithmetic checks. Three single-model sessions, 20/21 pair orders stable across draws. Two-model archives for two tasks. Six policies versus short production samples. No humans."
orders = {
    "c": dict(zip("STUVWXYZ", [list(cards)[i] for i in [2, 3, 6, 7, 5, 4, 0, 1]])),
    "d": dict(zip("12345678", [list(cards)[i] for i in [1, 0, 7, 2, 4, 6, 3, 5]])),
    "a": dict(zip("ABCDEFGH", cards)),
    "b": dict(zip("JKLMNPQR", [list(cards)[i] for i in [6, 4, 7, 5, 1, 0, 3, 2]])),
}
scores = {
    "c": dict(S=[17,17,18,10,16], T=[17,15,18,16,9], U=[19,14,15,18,15], V=[14,12,13,16,15],
              W=[16,16,18,18,16], X=[12,12,18,10,14], Y=[19,12,14,17,18], Z=[17,15,16,15,13]),
    "d": dict(zip("12345678", [[16,15,16,15,11], [18,12,12,17,19], [14,12,12,16,15], [16,17,17,8,14],
                                [11,12,18,10,13], [18,15,16,17,14], [18,16,18,17,8], [14,16,18,18,13]])),
    "a": dict(A=[17,12,13,15,18], B=[16,15,17,15,13], C=[17,17,18,10,17], D=[17,16,17,16,6],
              E=[11,12,18,9,14], F=[15,15,18,17,16], G=[18,14,14,17,14], H=[14,11,13,16,15]),
    "b": dict(J=[18,14,15,18,14], K=[12,12,18,10,15], L=[16,13,13,17,16], M=[15,16,18,18,15],
              N=[17,16,17,15,10], P=[18,13,12,17,18], Q=[18,15,17,16,6], R=[17,16,17,8,16]),
}


def compare(panel):
    """Check every individual dimension before calling a lead."""
    reviews = []
    for key in panel:
        order = orders[key]
        if set(cards) != set(order.values()) or set(order) != set(scores[key]):
            raise ValueError("Incomplete review")
        review = {name: scores[key][letter] for letter, name in order.items()}
        for row in review.values():
            if len(row) != 5 or any(type(x) is not int or not 0 <= x <= 20 for x in row):
                raise ValueError("Invalid mark")
        reviews.append(review)
    totals = {name: [sum(r[name]) for r in reviews] for name in cards}
    for name in sorted(cards, key=lambda n: -fmean(totals[n])):
        print(name, *totals[name], fmean(totals[name]))
    for review in reviews:
        own = review["FieldBench 6"]
        margins = [value - max(row[i] for name, row in review.items() if name != "FieldBench 6")
                   for i, value in enumerate(own)]
        print("Margins", margins, "clears all five", min(margins) >= 2)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(brief)
        for letter, name in orders[sys.argv[1]].items():
            print(letter + ": " + (updated if sys.argv[1] in ("c", "d") and name == "FieldBench 6" else cards[name]))
    else:
        compare("ab")
        compare("cd")
