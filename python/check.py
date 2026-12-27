import sys
import pandas as pd

df = pd.read_csv(sys.argv[1])
dt = df["t_us"].diff().dropna()
print(f"samples:     {len(df)}")
print(f"duration:    {(df.t_us.iloc[-1] - df.t_us.iloc[0]) / 1e6:.2f} s")
print(f"mean rate:   {1e6 / dt.mean():.1f} Hz")
print(f"max gap:     {dt.max():.0f} us")
print(f"gaps > 5 ms: {(dt > 5000).sum()}")