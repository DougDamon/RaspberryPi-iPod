"""Read Witty Pi input voltage without blocking the UI thread."""
import csv
from collections import deque
import os
from datetime import datetime
import math
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import monotonic


class BatteryMonitor:
    # Runtime-based calibration from the 2026-11-29 discharge test.
    CURVE = ((3.46, 0), (3.52, 10), (3.58, 20), (3.64, 40),
             (3.72, 60), (3.80, 80), (3.92, 100))

    def __init__(self, interval=10, directory=None, logging_enabled=False):
        self.interval = interval
        self.logging_enabled = logging_enabled
        self.voltages = deque(maxlen=max(1, round(120 / interval)))
        self.directory = Path(directory) if directory else Path.home() / 'wittypi'
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.future = None
        self.next_read = 0.0
        self.reset_charging_status()
        self.log_file = Path.home() / ".piPod" / "battery_log.csv"

    @classmethod
    def estimate(cls, voltage):
        if not math.isfinite(voltage) or not 2.5 <= voltage <= 5.5:
            raise ValueError('Invalid input voltage')
        if voltage <= cls.CURVE[0][0]:
            return 0
        for (low, a), (high, b) in zip(cls.CURVE, cls.CURVE[1:]):
            if voltage <= high:
                return round(a + (voltage - low) * (b - a) / (high - low))
        return 100

    @staticmethod
    def charging_status(output):
        # Read pinctrl output without configuring or driving either pin.
        pins = dict(re.findall(r'^\s*(5|6):[^\n]*?\|\s*(lo|hi)\b', output, re.MULTILINE))
        if pins == {'5': 'lo', '6': 'hi'}:
            return 'charging'
        if pins == {'5': 'hi', '6': 'lo'}:
            return 'full'
        return 'external_unknown'

    def reset_charging_status(self):
        self.full_count = 0
        self.ambiguous_count = 0
        self.last_charging_status = 'external_unknown'

    def filter_charging_status(self, status):
        # Full requires three consecutive readings; charging is immediate.
        if status == 'charging':
            self.full_count = 0
            self.ambiguous_count = 0
            self.last_charging_status = 'charging'
        elif status == 'full':
            self.ambiguous_count = 0
            self.full_count = min(3, self.full_count + 1)
            if self.full_count == 3:
                self.last_charging_status = 'full'
        else:
            self.full_count = 0
            self.ambiguous_count += 1
            # Retain the last confirmed status for at most two polls.
            if self.ambiguous_count >= 3:
                self.last_charging_status = 'external_unknown'
        return self.last_charging_status

    def log_voltage(self, voltage):
        # Keep logging in the existing worker, off the UI thread.
        try:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)
            with self.log_file.open('a', newline='') as stream:
                writer = csv.writer(stream)
                if stream.tell() == 0:
                    writer.writerow(['timestamp', 'voltage'])
                writer.writerow([datetime.now().astimezone().isoformat(timespec='seconds'), voltage])
                stream.flush()
                os.fsync(stream.fileno())
        except OSError as error:
            print('Could not log Witty Pi voltage:', error)

    def read(self):
        try:
            result = subprocess.run(
                ['bash', '-c', 'source ./utilities.sh && get_power_mode && get_input_voltage'],
                cwd=self.directory, capture_output=True, text=True,
                timeout=5, check=True)
            mode_text, voltage_text = result.stdout.strip().splitlines()
            mode = int(mode_text)
            voltage = float(voltage_text)
            if not math.isfinite(voltage) or not 2.5 <= voltage <= 5.5:
                raise ValueError('Invalid input voltage')
            if self.logging_enabled:
                self.log_voltage(voltage)
            if mode == 2:
                self.reset_charging_status()
                self.voltages.append(voltage)
                level = self.estimate(sum(self.voltages) / len(self.voltages))
                return level, 'battery'
            self.voltages.clear()
            if mode != 0:
                raise ValueError(f'Unknown Witty Pi power mode: {mode}')
            try:
                pins = subprocess.run(
                    ['pinctrl', 'get', '5,6'], capture_output=True, text=True,
                    timeout=3, check=True)
                return None, self.filter_charging_status(self.charging_status(pins.stdout))
            except (OSError, subprocess.SubprocessError) as error:
                print('Could not read Witty Pi charging status:', error)
                return None, self.filter_charging_status('external_unknown')
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            self.voltages.clear()
            self.reset_charging_status()
            print('Could not read Witty Pi battery:', error)
            return None, 'unknown'

    def poll(self):
        """Return a new (percentage, power_status) tuple, or None if pending."""
        if self.future is not None:
            if not self.future.done():
                return None
            result = self.future.result()
            self.future = None
            return result
        now = monotonic()
        if now >= self.next_read:
            self.future = self.executor.submit(self.read)
            self.next_read = now + self.interval
        return None

    def close(self):
        self.executor.shutdown(wait=False, cancel_futures=True)
