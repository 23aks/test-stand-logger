import time
from pathlib import Path
import serial

PORT = "COM3"     # check Device Manager > Ports for the Uno's COM number
BAUD = 115200

def next_path():
    Path("data").mkdir(exist_ok=True)
    n = 1
    while Path(f"data/test{n:03d}.csv").exists():
        n += 1
    return Path(f"data/test{n:03d}.csv")

with serial.Serial(PORT, BAUD, timeout=1) as ser:
    time.sleep(2)              # the Uno resets when the port opens
    ser.reset_input_buffer()
    input("Press Enter to START logging...")
    ser.write(b"s")
    path, n = next_path(), 0
    print(f"Logging to {path}. Press Ctrl+C to stop.")
    with open(path, "w") as f:
        f.write("t_us,raw\n")
        try:
            while True:
                line = ser.readline().decode(errors="ignore").strip()
                if line.startswith("#"):
                    print(line)            # status message
                    continue
                if line.count(",") != 1:
                    continue               # skip empty or garbled lines
                f.write(line + "\n")
                n += 1
                if n % 320 == 0:           # about once per second
                    print(f"{n} samples, raw = {line.split(',')[1]}")
        except KeyboardInterrupt:
            ser.write(b"x")
    print(f"Saved {n} samples to {path}")