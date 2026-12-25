"""Recompute the benchmark from per-request observations, offline."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "figures"
NAVY, TEAL, ORANGE = "#173453", "#007f77", "#bf511a"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#cbd5df", "text.color": NAVY,
                     "axes.labelcolor": NAVY, "font.size": 11, "legend.frameon": False,
                     "axes.prop_cycle": plt.cycler(color=[NAVY, TEAL, ORANGE])})


def measure(d):
    ok = d[(d.status == 200) & (d.error == 0)]
    seconds = (d.start_s + d.client_ms / 1000).max() - d.start_s.min()
    return dict(requests=len(d), failures=len(d)-len(ok), instances=d.instance.nunique(),
                throughput=len(ok)/seconds, attempts=len(d)/seconds,
                server_ms=ok.server_ms.median(), client_ms=ok.client_ms.median(),
                mean_ms=ok.client_ms.mean(), p95_ms=ok.client_ms.quantile(.95))


def summary():
    d = pd.read_csv(ROOT / "data/requests.csv.gz")
    return pd.DataFrame.from_dict(
        {name: measure(group) for name, group in d.groupby("run")}, orient="index"
    ).rename_axis("run")


def chart(name, title, x, y, series, base=None):
    fig, ax = plt.subplots(figsize=(10, 4.7), layout="constrained")
    ax.set_title(title, loc="left", weight="bold", color=NAVY, fontsize=15, pad=18)
    ax.set(xlabel=x, ylabel=y)
    ax.grid(axis="y", color="#e1e9ee")
    ax.set_axisbelow(True)
    for label, xs, ys, style, color in series:
        ax.plot(xs, ys, style, label=label, lw=2.3, markersize=5, color=color)
    if base:
        ax.set_xscale("log", base=base)
        ticks = sorted({v for _, xs, *_ in series for v in xs})
        ax.set_xticks(ticks, labels=ticks)
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper left", ncol=2 if len(series) > 3 else 1)
    fig.savefig(OUT / (name + ".png"), dpi=150)
    plt.close(fig)


def render(m):
    OUT.mkdir(exist_ok=True)
    m.to_csv(OUT / "summary.csv", float_format="%.6f")
    f = list(range(5, 101, 5))
    before, after = [m.loc[[f"part{k}_f{i:02}" for i in f]] for k in (1, 3)]
    chart("batching", "At 100 follows, median server time fell by 95%",
          "Accounts followed", "Server time (ms)",
          [("Original", f, before.server_ms, "o-", NAVY),
           ("Batched", f, after.server_ms, "s-", TEAL)])
    chart("latency", "The first latency jump occurs at 30 follows",
          "Accounts followed", "Median time (ms)",
          [("End to end", f, before.client_ms, "o-", ORANGE),
           ("Server", f, before.server_ms, "--", NAVY)])
    chart("volume", "Population and post volume varied independently",
          "Users or posts per user", "Median server time (ms)",
          [("Users at 20 posts each", [100, 1000, 10000],
            m.loc[["part1_u100", "part1_base", "part1_u10000"]].server_ms, "o-", NAVY),
           ("Posts per user at 100 users", [10, 100, 1000],
            m.loc[["part1_p10", "part1_p100", "part1_p1000"]].server_ms, "s-", TEAL)], 10)
    c = [1, 2, 4, 8, 16, 32, 64]
    rates, little = [], []
    for n, color in zip([1, 2, 4], [NAVY, TEAL, ORANGE]):
        b = m.loc[[f"part2_n{n}_c{k}" for k in c]]
        rates.append((f"N = {n}", c, b.throughput, "o-", color))
        little.extend([(f"N = {n} mean", c, b.mean_ms, "o-", color),
                       (f"N = {n} model", c, 1000*pd.Series(c, index=b.index)/b.attempts, "--", color)])
    chart("capacity", "Four instances peaked at 99.8 successful requests/s",
          "Concurrent clients", "Successful requests/s", rates, 2)
    chart("little", "Mean response time vs. Little’s law estimate",
          "Concurrent clients", "Client time (ms)", little, 2)


if __name__ == "__main__":
    render(summary())
