"""Entry point. A toy illustration on synthetic data.

Inspired by Peters et al., Mode Crossing (no arXiv id, doi 10.1145/3828681).

Question asked of the toy: when a value of an abstract type must cross to a
stronger mode (for example to be used by another thread), how many truly
safe uses does a checker reject if the abstract type has
  (a) no kind information (opaque),
  (b) one constant kind bound,
  (c) a kind that is a monotone function of its argument's kind?
The expanded view, which looks through to the hidden definition, is the toy
reference. All lattice, grammar and sweep choices are the toy's own.

Dependencies: standard library only. If matplotlib is installed it draws
the figure; otherwise a small built-in PNG writer (plain_png.py) is used.
results.json does not depend on which renderer is used.

Run from the repo root:  python3 src/run_demo.py
"""

import json
import os
import random
import sys
import time

try:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError:
    plt = None

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import toy_kinds as tk  # noqa: E402
import plain_png as pp  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "results")

SEED_LIB = 7
SEED_SITES = 11
N_ABS = 12            # abstract constructors in the toy library
N_SITES = 3000        # use sites per sweep point
DEPTH_MAIN = 4        # type depth for the abstract-share sweep
P_ABS_GRID = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
DEPTH_GRID = [1, 2, 3, 4, 5, 6]
P_ABS_DEPTH = 0.3     # abstract share for the depth sweep

LABELS = {
    "expanded": "expanded (toy reference)",
    "argument": "argument-dependent kind",
    "constant": "constant kind",
    "opaque": "opaque",
}
TITLE = "Toy modal kinds for abstract types (synthetic data)"
X1_LABEL = "share of inner nodes that are abstract types"
Y1_LABEL = "share of use sites accepted"
X2_LABEL = "maximum type depth"
Y2_LABEL = "share of safe uses rejected"


def site_rng(offset):
    """Independent fixed-seed generator for one sweep point."""
    return random.Random(SEED_SITES * 1000 + offset)


def evaluate(lib, rng, depth, p_abs):
    """Generate N_SITES use sites and score each view.

    Returns acceptance rate per view, false rejection share per view (truly
    safe uses rejected, divided by truly safe uses), the number of sites where
    the argument view disagrees with the expanded view, and the number of
    unsafe acceptances (a view accepts but the expanded view rejects).
    """
    req_bounds = list(tk.REQUIREMENTS.values())
    accepted = {v: 0 for v in tk.VIEWS}
    false_rej = {v: 0 for v in tk.VIEWS}
    n_safe, mismatch, unsound = 0, 0, 0
    for _ in range(N_SITES):
        ty = tk.gen_type(rng, depth, p_abs, N_ABS)
        bound = req_bounds[rng.randrange(len(req_bounds))]
        kinds = {v: tk.kind(ty, v, lib) for v in tk.VIEWS}
        mismatch += int(kinds["argument"] != kinds["expanded"])
        safe = tk.leq(kinds["expanded"], bound)
        n_safe += int(safe)
        for v in tk.VIEWS:
            ok = tk.leq(kinds[v], bound)
            accepted[v] += int(ok)
            false_rej[v] += int(safe and not ok)
            unsound += int(ok and not safe)
    return {
        "accept": {v: accepted[v] / float(N_SITES) for v in tk.VIEWS},
        "falserej": {v: false_rej[v] / float(max(n_safe, 1)) for v in tk.VIEWS},
        "mismatch": mismatch,
        "unsound": unsound,
    }


def make_figure_mpl(abs_runs, depth_runs, path):
    """Two black-and-white panels with matplotlib."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.5, 4.5), dpi=120)
    styles = {
        "expanded": dict(color="black", linestyle="-", marker=None),
        "argument": dict(color="black", linestyle="none", marker="x"),
        "constant": dict(color="0.35", linestyle="-.", marker="s"),
        "opaque": dict(color="0.55", linestyle=":", marker="^"),
    }
    for v in tk.VIEWS:
        ax1.plot(P_ABS_GRID, [r["accept"][v] for r in abs_runs],
                 markerfacecolor="white", label=LABELS[v], **styles[v])
    ax1.set_xlabel(X1_LABEL)
    ax1.set_ylabel(Y1_LABEL)
    ax1.set_title("Acceptance (depth %d)" % DEPTH_MAIN, fontsize=10)
    ax1.set_ylim(0, 1)
    ax1.legend(fontsize=7, loc="upper right")

    for v in ["constant", "opaque"]:
        ax2.plot(DEPTH_GRID, [r["falserej"][v] for r in depth_runs],
                 markerfacecolor="white", label=LABELS[v], **styles[v])
    ax2.set_xlabel(X2_LABEL)
    ax2.set_ylabel(Y2_LABEL)
    ax2.set_title("Safe uses rejected (abstract share %.1f)" % P_ABS_DEPTH,
                  fontsize=10)
    ax2.set_ylim(0, 1)
    ax2.legend(fontsize=7, loc="upper left")

    fig.suptitle(TITLE, fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def make_figure_plain(abs_runs, depth_runs, path):
    """Same two panels with the standard-library PNG writer."""
    styles = {
        "expanded": dict(gray=0, line="solid", marker=None),
        "argument": dict(gray=0, line="none", marker="x"),
        "constant": dict(gray=89, line="dashdot", marker="s"),
        "opaque": dict(gray=140, line="dot", marker="^"),
    }
    cv = pp.Canvas(900, 540)
    yticks = [0, 0.2, 0.4, 0.6, 0.8, 1.0]

    s1 = [dict(x=P_ABS_GRID, y=[r["accept"][v] for r in abs_runs],
               label=LABELS[v], **styles[v]) for v in tk.VIEWS]
    pp.line_chart(cv, (90, 70, 430, 450), (-0.03, 0.63), (0, 1), P_ABS_GRID,
                  yticks, s1, "Acceptance (depth %d)" % DEPTH_MAIN,
                  X1_LABEL, Y1_LABEL, legend_loc="upper right")

    s2 = [dict(x=DEPTH_GRID, y=[r["falserej"][v] for r in depth_runs],
               label=LABELS[v], **styles[v]) for v in ["constant", "opaque"]]
    pp.line_chart(cv, (550, 70, 880, 450), (0.75, 6.25), (0, 1), DEPTH_GRID,
                  yticks, s2,
                  "Safe uses rejected (abstract share %.1f)" % P_ABS_DEPTH,
                  X2_LABEL, Y2_LABEL, legend_loc="upper left")

    cv.text(450 - pp.text_width(TITLE, 2) / 2.0, 12, TITLE, scale=2)
    cv.save(path)


def make_figure(abs_runs, depth_runs, path):
    if plt is not None:
        make_figure_mpl(abs_runs, depth_runs, path)
        return "matplotlib"
    make_figure_plain(abs_runs, depth_runs, path)
    return "built-in PNG writer (matplotlib not installed)"


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)

    lib = tk.build_library(random.Random(SEED_LIB), N_ABS)
    passed, total, dependent = tk.check_library(lib)

    abs_runs = [evaluate(lib, site_rng(i), DEPTH_MAIN, p)
                for i, p in enumerate(P_ABS_GRID)]
    depth_runs = [evaluate(lib, site_rng(100 + i), d, P_ABS_DEPTH)
                  for i, d in enumerate(DEPTH_GRID)]

    i30 = min(range(len(P_ABS_GRID)), key=lambda i: abs(P_ABS_GRID[i] - 0.3))
    r30, rd6 = abs_runs[i30], depth_runs[-1]
    mismatch = sum(r["mismatch"] for r in abs_runs + depth_runs)
    unsound = sum(r["unsound"] for r in abs_runs + depth_runs)

    results = {
        "kind_form_checks_passed": passed,
        "kind_form_checks_total": total,
        "arg_vs_expanded_mismatch": mismatch,
        "unsound_accepts": unsound,
        "accept_expanded_p30": round(r30["accept"]["expanded"], 4),
        "accept_argument_p30": round(r30["accept"]["argument"], 4),
        "accept_constant_p30": round(r30["accept"]["constant"], 4),
        "accept_opaque_p30": round(r30["accept"]["opaque"], 4),
        "falserej_constant_p30": round(r30["falserej"]["constant"], 4),
        "falserej_opaque_p30": round(r30["falserej"]["opaque"], 4),
        "falserej_constant_d6": round(rd6["falserej"]["constant"], 4),
        "falserej_opaque_d6": round(rd6["falserej"]["opaque"], 4),
    }
    with open(os.path.join(OUT, "results.json"), "w") as f:
        json.dump(results, f, indent=2)
    renderer = make_figure(abs_runs, depth_runs, os.path.join(OUT, "figure.png"))

    print(TITLE)
    print("abstract constructors: %d, kind tables of form b join (m meet x): %d of %d"
          % (N_ABS, passed, total))
    print("constructors whose kind depends on the argument: %d of %d" % (dependent, total))
    print("sites where argument view differs from expanded view: %d" % mismatch)
    print("unsafe acceptances across all views: %d" % unsound)
    print("at abstract share 0.3, depth %d (%d sites):" % (DEPTH_MAIN, N_SITES))
    for v in tk.VIEWS:
        print("  %-9s accepted %.3f   safe uses rejected %.3f"
              % (v, r30["accept"][v], r30["falserej"][v]))
    print("at depth 6, abstract share %.1f: safe uses rejected, constant %.3f, opaque %.3f"
          % (P_ABS_DEPTH, rd6["falserej"]["constant"], rd6["falserej"]["opaque"]))
    print("figure drawn with: %s" % renderer)
    print("wrote results/results.json and results/figure.png in %.1f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
