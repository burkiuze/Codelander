"""Validate complete same-model pairs before reporting a workload cost comparison."""
import math


def render(rows, tasks, repeats, model):
    expected = {(task, i, arm) for task in tasks for i in range(1, repeats + 1)
                for arm in ("baseline", "codelander")}
    pairs = {(r["task"], r["run"], r["condition"]): r for r in rows}
    if not expected or set(pairs) != expected or len(rows) != len(expected):
        return "Incomplete workload or duplicate trials.", False
    costs = {}
    for key, row in pairs.items():
        cost = row["cost_usd"]
        if (row["is_error"] or row["observed_models"] != [model] or
                row["profile_loaded"] != (key[2] == "codelander") or
                type(cost) not in (int, float) or not math.isfinite(cost) or cost <= 0):
            return "Invalid model, usage, profile or execution for %s / %s / %s." % key, False
        costs[key[2]] = costs.get(key[2], 0) + cost
    lines = ["# Same-model Opus comparison", "",
             "Model: %s. %d tasks, %d run(s) per arm." % (model, len(tasks), repeats),
             "", "| Task | Baseline solved | Profile solved | Baseline USD | Profile USD |",
             "|---|---:|---:|---:|---:|"]
    quality = True
    for task in sorted(tasks):
        cells = []
        for arm in ("baseline", "codelander"):
            records = [pairs[task, i, arm] for i in range(1, repeats + 1)]
            solved = sum(r["hidden_ran"] > 0 and not r["hidden_skipped"] and r["hidden_pass"] and r["visible_pass"] is not False and not r["tampered"]
                         and not r["fake_done"] for r in records)
            cells.append((solved, sum(r["cost_usd"] for r in records)))
            if arm == "codelander" and solved != repeats:
                quality = False
        lines.append("| %s | %d/%d | %d/%d | %.6f | %.6f |" % (
            task, cells[0][0], repeats, cells[1][0], repeats, cells[0][1], cells[1][1]))
    saving = 100 * (1 - costs["codelander"] / costs["baseline"])
    lines += ["", "All-trial CLI cost (USD): %.6f baseline, %.6f profile." % (
        costs["baseline"], costs["codelander"]), "Cost reduction: %.2f%%." % saving,
        "Every profile run solved its fixture: %s." % ("yes" if quality else "no")]
    return "\n".join(lines), quality and saving > 0
