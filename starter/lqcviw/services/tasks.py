"""Cooperative cancellation for local file reading and scene preparation."""
from concurrent.futures import CancelledError
from threading import Event


class Cancellation:
    def __init__(self):
        self._requested = Event()

    def cancel(self):
        self._requested.set()

    def check(self):
        if self._requested.is_set():
            raise CancelledError()
