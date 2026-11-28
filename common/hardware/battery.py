"""Read Witty Pi input voltage without blocking the UI thread."""
import math
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import monotonic


class BatteryMonitor:
    CURVE = ((3.30, 0), (3.60, 20), (3.75, 40), (3.85, 60),
             (4.00, 80), (4.20, 100))

    def __init__(self, interval=30, directory=None):
        self.interval = interval
        self.directory = Path(directory) if directory else Path.home() / 'wittypi'
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.future = None
        self.next_read = 0.0

    @classmethod
    def estimate(cls, voltage):
        if not math.isfinite(voltage) or not 2.5 <= voltage <= 5.5:
            raise ValueError('Invalid input voltage')
        if voltage > 4.3:
            return None, True
        if voltage <= cls.CURVE[0][0]:
            return 0, False
        for (low, a), (high, b) in zip(cls.CURVE, cls.CURVE[1:]):
            if voltage <= high:
                return round(a + (voltage - low) * (b - a) / (high - low)), False
        return 100, False

    @staticmethod
    def charging_status(output):
        # Read pinctrl output without configuring or driving either pin.
        pins = dict(re.findall(r'^\s*(5|6):[^\n]*?\|\s*(lo|hi)\b', output, re.MULTILINE))
        if pins == {'5': 'lo', '6': 'hi'}:
            return 'charging'
        if pins == {'5': 'hi', '6': 'lo'}:
            return 'full'
        return 'external_unknown'

    def read(self):
        try:
            result = subprocess.run(
                ['bash', '-c', 'source ./utilities.sh && get_input_voltage'],
                cwd=self.directory, capture_output=True, text=True,
                timeout=5, check=True)
            voltage = float(result.stdout.strip())
            level, external = self.estimate(voltage)
            if not external:
                return level, 'battery'
            try:
                pins = subprocess.run(
                    ['pinctrl', 'get', '5,6'], capture_output=True, text=True,
                    timeout=3, check=True)
                return None, self.charging_status(pins.stdout)
            except (OSError, subprocess.SubprocessError) as error:
                print('Could not read Witty Pi charging status:', error)
                return None, 'external_unknown'
        except (OSError, ValueError, subprocess.SubprocessError) as error:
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
