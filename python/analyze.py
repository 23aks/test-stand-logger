import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

g = 9.81            # m/s^2
k = 3100             # calibration constant, counts per newton
baseline_t = 5      # seconds, time of baseline measurement
burn_thresh = 0.05  # burn = thrust above 5% of peak
mp = 0.024          # kg, propellant mass

cert = {"F_peak": 32.9, "t_b": 1.6, "I_t": 20.0, "F_avg": 12.5, "Isp": 84.0}
units = {"F_peak": "N", "t_b": "s", "I_t": "N*s", "F_avg": "N", "Isp": "s"}

def load(path):
    df = pd.read_csv(path)
    t = (np.array(df['t_us']) - df['t_us'][0]) * 1e-6
    raw = np.array(df['raw'])
    return t, raw


def tare(t, raw):
    base = t < baseline_t
    baseline_mean = np.mean(raw[base])
    raw = raw - baseline_mean
    rawstd = np.std(raw[base])
    return raw, rawstd


def to_newtons(raw):
    thrust = raw / k
    return thrust


def detect_burn(t, thrust):
    peak = np.max(thrust)
    above = np.where(thrust > burn_thresh * peak)[0]
    i_start = above[0]
    i_end = above[-1]
    return i_start, i_end


def correct_mass_loss(t, thrust, i_start, i_end, m_prop, iterations=3):
    F = thrust.copy()
    t_burn = t[i_start:i_end+1]         

    for _ in range(iterations):
        # Thrust during the burn
        F_burn = np.clip(F[i_start:i_end+1], 0, None)
        # Impulse I(t) with the trapezoid rule
        dI = 0.5 * (F_burn[1:] + F_burn[:-1]) * np.diff(t_burn)
        I = np.concatenate(([0.0], np.cumsum(dI)))

        # Fraction of propellant burned at every sample
        frac = np.zeros_like(thrust, dtype=float)    # 0 before ignition
        frac[i_start:i_end+1] = I / I[-1]            # 0 -> 1 during burn
        frac[i_end+1:] = 1.0                         # all gone after

        # Corrected thrust = measured + weight lost so far
        F = thrust + m_prop * g * frac

    return F


def metrics(t, thrust_corr, i_start, i_end, mp):
    t_burn = t[i_start:i_end + 1]
    F_burn = thrust_corr[i_start:i_end + 1]

    i_peak = i_start + np.argmax(F_burn)
    t_b = t[i_end] - t[i_start]
    I_t = np.trapezoid(F_burn, t_burn)

    return {
        "F_peak": thrust_corr[i_peak],
        "t_b": t_b,
        "I_t": I_t,
        "F_avg": I_t / t_b,
        "Isp": I_t / (mp * g),
        "t_peak": t[i_peak] - t[i_start],   # time of peak after ignition
    }


def report(res, noise_N, path):
    print(f"\n=== {path.name} ===")
    print(f"{'metric':<8}{'measured':>10}{'certified':>11}{'error':>9}")
    for name, c in cert.items():
        meas = res[name]
        err = 100 * (meas - c) / c
        print(f"{name:<8}{meas:>10.2f}{c:>11.2f}{err:>+8.1f}%  {units[name]}")
    print(f"\ntime to peak:  {res['t_peak']:.3f} s after ignition")
    print(f"noise floor:   {noise_N:.4f} N (1 std of baseline)")\


def plot(t, thrust, thrust_corr, i_start, i_end, res, out_path):
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(t, thrust, lw=1, alpha=0.6, label="measured")
    ax.plot(t, thrust_corr, lw=1.5, label="mass-loss corrected")
    ax.axvspan(t[i_start], t[i_end], alpha=0.15, color="tab:orange", label=f"burn ({res['t_b']:.2f} s)")
    ax.axhline(0, color="k", lw=0.5)
    ax.set_xlabel("time (s)")
    ax.set_ylabel("thrust (N)")
    ax.set_title(f"Estes D12 static fire: {out_path.stem}")
    ax.text(0.98, 0.95,
        f"$I_t$ = {res['I_t']:.2f} N·s\n"
        f"$F_{{peak}}$ = {res['F_peak']:.1f} N\n"
        f"$I_{{sp}}$ = {res['Isp']:.0f} s",
        transform=ax.transAxes, ha="right", va="top",
        bbox=dict(boxstyle="round", fc="white", alpha=0.8))
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    print(f"plot saved:    {out_path}")
    plt.show()

if __name__ == "__main__":
    path = Path(sys.argv[1])

    t, raw = load(path)
    raw, rawstd = tare(t, raw)
    thrust = to_newtons(raw)
    i_start, i_end = detect_burn(t, thrust)
    thrust_corr = correct_mass_loss(t, thrust, i_start, i_end, mp)
    res = metrics(t, thrust_corr, i_start, i_end, mp)

    report(res, rawstd / k, path)
    plot(t, thrust, thrust_corr, i_start, i_end, res, path.with_suffix(".png"))
