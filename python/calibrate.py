"""Find calibration constant, k (counts per newton) from known weights.

Usage:
    python python/calibrate.py data/calibration.csv

edit calibration.csv, lists logger file and mass placed on the stand:
    file,mass_kg
    test002.csv,0.512
    test003.csv,1.034

Procedure: stand empty ~5 s, place the weight, hold ~5 s, then stop
logging BEFORE taking the weight off.
"""

import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

g = 9.81            # m/s^2
window = 3          # seconds averaged at each end of a recording
max_drift = 0.01    # a window is steady if it moves less than 1% of the step
max_miss = 0.3      # N, warn if a point is further than this from the line


def load(path):
    df = pd.read_csv(path)
    t = (np.array(df["t_us"]) - df["t_us"][0]) * 1e-6
    raw = np.array(df["raw"])
    return t, raw


def drift(x):
    """How far the signal wanders: spread of the averages of 6 equal chunks."""
    means = [np.mean(chunk) for chunk in np.array_split(x, 6)]
    return max(means) - min(means)


def added_counts(t, raw, name):
    """Loaded average minus empty average for one recording."""
    if t[-1] < 2 * window + 1:
        sys.exit(f"{name}: only {t[-1]:.1f} s long, need at least {2 * window + 1} s")

    empty = raw[t < window]               # first 3 s
    loaded = raw[t > t[-1] - window]      # last 3 s
    step = np.mean(loaded) - np.mean(empty)

    for label, part in [("empty", empty), ("loaded", loaded)]:
        if drift(part) > max_drift * abs(step):
            print(f"WARNING {name}: the {label} part isn't steady, redo this recording")
    return step


def fit(F, counts):
    """Fit counts = k*F + offset. Also return each point's miss, in newtons."""
    k, offset = np.polyfit(F, counts, 1)
    miss = (counts - (k * F + offset)) / k
    return k, offset, miss


def report(names, mass, F, counts, k, offset, miss):
    print(f"\n{'file':<14}{'mass (kg)':>10}{'force (N)':>11}{'counts':>12}{'miss (N)':>10}")
    for row in zip(names, mass, F, counts, miss):
        print("{:<14}{:>10.3f}{:>11.2f}{:>12.0f}{:>+10.3f}".format(*row))
    print(f"\nk      = {k:.1f} counts/N   <- put this in analyze.py if there are no warnings")
    print(f"offset = {offset / k:+.3f} N   (should be close to 0)")

    if np.max(np.abs(miss)) > max_miss or abs(offset / k) > max_miss:
        print(f"WARNING: a point or the offset is more than {max_miss} N off. Check the "
              "masses and file names, then look for something rubbing or loose.")
    if k < 0:
        print("k is negative because the load cell reads down under load. "
              "Keep the minus sign: raw / k then gives positive thrust.")


def plot(F, counts, k, offset, miss, out_path):
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 7), sharex=True,
                                   height_ratios=[3, 1])
    line_F = np.array([0, np.max(F) * 1.05])
    ax1.plot(line_F, k * line_F + offset, lw=1.5, label=f"fit: k = {k:.0f} counts/N")
    ax1.plot(F, counts, "o", color="tab:orange", label="measured")
    ax1.set_ylabel("added counts")
    ax1.set_title("Load cell calibration")
    ax1.legend()
    ax1.grid(alpha=0.3)

    ax2.axhline(0, color="k", lw=0.5)
    ax2.plot(F, miss, "o", color="tab:orange")
    ax2.set_xlabel("force (N)")
    ax2.set_ylabel("miss (N)")
    ax2.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    print(f"plot saved: {out_path}")
    plt.show()


if __name__ == "__main__":
    path = Path(sys.argv[1])
    table = pd.read_csv(path, skipinitialspace=True)
    if table["mass_kg"].nunique() < 3:
        sys.exit("Need at least 3 different masses to check for a straight line")

    counts = []
    for name in table["file"]:
        t, raw = load(path.parent / name)     # recordings sit next to the table
        counts.append(added_counts(t, raw, name))
    counts = np.array(counts)

    mass = np.array(table["mass_kg"])
    F = mass * g

    k, offset, miss = fit(F, counts)
    report(table["file"], mass, F, counts, k, offset, miss)
    plot(F, counts, k, offset, miss, path.with_suffix(".png"))