"""Start several calls at the same moment, to find races that one call never shows."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from threading import Barrier, Thread
from time import monotonic


@dataclass(frozen=True)
class Outcome[R]:
    """What one call did: it returned `value`, or it raised `error`."""

    value: R | None = None
    error: BaseException | None = None

    def unwrap(self) -> R:
        if self.error is not None:
            raise self.error
        return self.value  # type: ignore[return-value]


def run_together[T, R](
    function: Callable[[T], R], inputs: Iterable[T], *, timeout: float = 30
) -> list[Outcome[R]]:
    """Call `function` once per input, each in its own thread, all released together.

    Outcomes come back in the order of the inputs. An error in one call does not hide the others.
    TimeoutError means that some call did not finish, which usually is a deadlock.
    """
    values = list(inputs)
    if not values:
        return []
    barrier = Barrier(len(values))
    outcomes: list[Outcome[R] | None] = [None] * len(values)

    def call(index: int, value: T) -> None:
        try:
            barrier.wait(timeout)
            outcomes[index] = Outcome(value=function(value))
        except BaseException as error:
            outcomes[index] = Outcome(error=error)

    # Daemon threads: a deadlocked call must not keep the test run alive.
    threads = [Thread(target=call, args=item, daemon=True) for item in enumerate(values)]
    deadline = monotonic() + timeout
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(max(0, deadline - monotonic()))
    finished = [outcome for outcome in outcomes if outcome is not None]
    if len(finished) < len(values):
        missing = len(values) - len(finished)
        raise TimeoutError(f"{missing} of {len(values)} calls did not finish in {timeout} s")
    return finished
