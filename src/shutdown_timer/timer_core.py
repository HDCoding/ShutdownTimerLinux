"""Countdown logic without any window: easy to test."""

import datetime
import time

# Remaining times (in seconds) that get a notification
NOTIFY_MARKS = (2 * 3600, 3600, 30 * 60, 5 * 60, 30)


class Countdown:
    """A countdown that can be paused, extended, reset or replaced. Uses a monotonic clock, so changing the system
    clock does not change the remaining time."""

    def __init__(self, seconds, clock=time.monotonic):
        if seconds <= 0:
            raise ValueError("The countdown needs at least one second")
        self._clock = clock
        self.initial = int(seconds)
        self._end = clock() + self.initial
        self._paused_left: float | None = None

    @property
    def paused(self):
        return self._paused_left is not None

    def remaining(self) -> float:
        if self._paused_left is not None:
            return self._paused_left
        return max(0.0, self._end - self._clock())

    def remaining_seconds(self):
        """Whole seconds still to go, rounded up (shows 00:00:01 until the very end)."""
        left = self.remaining()
        whole = int(left)
        return whole + 1 if left - whole > 0 else whole

    def finished(self):
        return not self.paused and self.remaining() <= 0

    def pause(self):
        if self._paused_left is None:
            self._paused_left = self.remaining()

    def resume(self):
        if self._paused_left is not None:
            self._end = self._clock() + self._paused_left
            self._paused_left = None

    def add(self, seconds):
        if self._paused_left is not None:
            self._paused_left += seconds
        else:
            self._end = max(self._end, self._clock()) + seconds

    def reset(self):
        """Back to the time it started with."""
        self.replace(self.initial)

    def replace(self, seconds):
        if seconds <= 0:
            raise ValueError("The countdown needs at least one second")
        self.initial = int(seconds)
        if self.paused:
            self._paused_left = float(seconds)
        else:
            self._end = self._clock() + seconds

    def end_time(self, now=None):
        """Wall-clock time when it ends (only meaningful while running)."""
        now = now or datetime.datetime.now()
        return now + datetime.timedelta(seconds=self.remaining())


def seconds_until(hour, minute, now=None):
    """Seconds from now until the next HH:MM (today, or tomorrow if it has already passed)."""
    now = now or datetime.datetime.now()
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += datetime.timedelta(days=1)
    return int((target - now).total_seconds())


def format_hms(seconds):
    seconds = max(0, int(seconds))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def parse_hms(text):
    """'1:30', '01:30:00' or '90' (minutes) → seconds; None when it is not a valid time."""
    text = (text or "").strip()
    if not text:
        return None
    parts = text.split(":")
    if not all(p.strip().isdigit() for p in parts) or len(parts) > 3:
        return None
    numbers = [int(p) for p in parts]
    if len(numbers) == 1:
        seconds = numbers[0] * 60
    elif len(numbers) == 2:
        if numbers[1] > 59:
            return None
        seconds = numbers[0] * 3600 + numbers[1] * 60
    else:
        if numbers[1] > 59 or numbers[2] > 59:
            return None
        seconds = numbers[0] * 3600 + numbers[1] * 60 + numbers[2]
    return seconds if seconds > 0 else None


def stage(seconds):
    """Color of the countdown window for the time left."""
    if seconds > 30 * 60:
        return "green"
    if seconds > 10 * 60:
        return "yellow"
    if seconds > 60:
        return "orange"
    return "red" if int(seconds) % 2 == 0 else "black"


def crossed_marks(before, after):
    """Notification marks passed while the remaining time went from `before` to `after` seconds."""
    return [mark for mark in NOTIFY_MARKS if after <= mark < before]
