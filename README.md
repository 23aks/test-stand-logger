# Solid Rocket Motor Test Stand

Measures the thrust curve of 24mm solid rocket motor, then calculates total impulse, average thrust and specific impulse.

**Status:** Software bench-tested with a potentiometer in place of the load cell (320 Hz, no gaps over 5 ms). Hardware build in progress.

## How it works

Load cell (10 kg) → Qwiic Scale (NAU7802) → level shifter → Arduino Uno → USB → laptop

![Wiring diagram](docs/wiring-diagram.png)

The ignition circuit is separate from the DAQ.

## Files

| File | Purpose |
|---|---|
| `src/main.cpp` | Microcontroller firmware (Arduino UNO): timestamps each reading and streams it over USB |
| `python/logger.py` | Records readings to `data/test###.csv` |
| `python/check.py` | Reports sample rate and gaps |
| `python/analyze.py` | Calculates burn metrics, corrects for propellant mass loss, plots the results |

## Usage

1. Upload the firmware with PlatformIO. In `main.cpp`, set `SIMULATE` to 0 for the load cell or 1 for a potentiometer on A0.
2. Requires Python 3 with pyserial, numpy (2.0+), pandas and matplotlib.
3. Set `PORT` in `logger.py` to the Uno's COM port.
4. Run from the main folder:
   ```
   python python/logger.py
   python python/check.py data/test001.csv
   python python/analyze.py data/test001.csv
   ```

Press Ctrl+C to stop logging. Record at least 5 seconds before ignition, because the analysis uses that time to zero the reading.

## Results

Coming after the first static fire.
