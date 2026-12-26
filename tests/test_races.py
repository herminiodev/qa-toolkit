from __future__ import annotations

import time
from threading import Event, Lock

import pytest

from qa_toolkit import run_together


class Seats:
    """One seat, sold with the classic mistake: check first, write later."""

    def __init__(self, lock: Lock | None = None) -> None:
        self.left = 1
        self.lock = lock

    def buy(self, _person: int) -> bool:
        if self.lock:
            with self.lock:
                return self._buy()
        return self._buy()

    def _buy(self) -> bool:
        if self.left < 1:
            return False
        time.sleep(0.05)  # the time a real database takes
        self.left -= 1
        return True


def test_finds_a_seat_sold_twice() -> None:
    sales = [outcome.unwrap() for outcome in run_together(Seats().buy, range(5))]
    assert sales.count(True) > 1


def test_confirms_the_fix() -> None:
    sales = [outcome.unwrap() for outcome in run_together(Seats(Lock()).buy, range(5))]
    assert sales.count(True) == 1


def test_keeps_the_order_and_every_error() -> None:
    def divide(number: int) -> float:
        return 10 / number

    first, second, third = run_together(divide, [1, 0, 2])
    assert (first.value, third.value) == (10, 5)
    assert isinstance(second.error, ZeroDivisionError)
    with pytest.raises(ZeroDivisionError):
        second.unwrap()


def test_a_call_that_never_ends_fails_the_test() -> None:
    never = Event()
    with pytest.raises(TimeoutError, match="1 of 2"):
        run_together(lambda wait: never.wait() if wait else None, [True, False], timeout=0.2)


def test_no_inputs() -> None:
    assert run_together(print, []) == []
