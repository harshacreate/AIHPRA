"""Render the manuscript table from frozen experiment results."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def render():
    data = json.loads((ROOT / "benchmarks/evidence-budget-v1/results.json").read_text())
    names = (("fixed_order", "Fixed order"), ("trained_static", "Trained static"),
             ("naive_bayes", "Naive Bayes"),
             ("adaptive", "Adaptive"), ("adaptive_no_regime", "No regime"),
             ("full_consensus", "Full consensus"))
    lines = [
        r"\begin{table}[t]", r"\centering",
        r"\caption{Held-out synthetic results, 200 cases.}",
        r"\begin{tabular}{lrrrr}", r"\toprule",
        r"Method & Coverage (\%) & Wrong & Cost & Loss \\", r"\midrule",
    ]
    for key, name in names:
        m = data["test"][key]
        lines.append(f'{name} & {100*m["coverage"]:.1f} & {m["wrong_decisions"]} & '
                     f'{m["mean_query_cost"]:.2f} & {m["mean_loss"]:.4f} ' + r"\\")
    lines += [r"\bottomrule", r"\end{tabular}",
              r"\label{tab:results}", r"\end{table}"]
    return "\n".join(lines) + "\n"


def render_figure():
    data = json.loads((ROOT / "benchmarks/evidence-budget-v1/results.json").read_text())
    names = (("fixed_order", "Fixed"), ("trained_static", "Static"),
             ("naive_bayes", "Naive Bayes"),
             ("adaptive", "Adaptive"), ("adaptive_no_regime", "No regime"),
             ("full_consensus", "Consensus"))
    lines = [r"\setlength{\unitlength}{1mm}", r"\begin{picture}(82,54)"]
    for i, (key, label) in enumerate(names):
        value = data["test"][key]["mean_loss"]
        y = 45 - 9 * i
        width = 40 * value / 0.7
        lines.extend((f"\\put(0,{y}){{\\makebox(23,6)[l]{{\\scriptsize {label}}}}}",
                      f"\\put(24,{y + 2}){{\\rule{{{width:.2f}mm}}{{2.5mm}}}}",
                      f"\\put(66,{y}){{\\makebox(16,6)[l]{{\\scriptsize {value:.3f}}}}}"))
    return "\n".join(lines + [r"\end{picture}"]) + "\n"


if __name__ == "__main__":
    (ROOT / "paper/results-table.tex").write_text(render(), encoding="utf-8")
    (ROOT / "paper/loss-figure.tex").write_text(render_figure(), encoding="utf-8")
