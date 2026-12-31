from incident_copilot.resilience import CircuitBreaker, State


class FakeClock:
    now = 0.0

    def __call__(self) -> float:
        return self.now


def opened(clock: FakeClock) -> CircuitBreaker:
    breaker = CircuitBreaker(threshold=2, cooldown=10, clock=clock)
    breaker.record_failure()
    breaker.record_failure()
    return breaker


def test_opens_after_consecutive_failures():
    breaker = opened(FakeClock())
    assert breaker.state is State.OPEN
    assert not breaker.allow()


def test_a_success_resets_the_count():
    breaker = CircuitBreaker(threshold=2, cooldown=10)
    breaker.record_failure()
    breaker.record_success()
    breaker.record_failure()
    assert breaker.state is State.CLOSED


def test_only_one_trial_call_after_the_cooldown():
    clock = FakeClock()
    breaker = opened(clock)
    clock.now = 10
    assert breaker.allow()
    assert not breaker.allow()


def test_trial_success_closes_and_trial_failure_reopens():
    clock = FakeClock()
    for outcome, expected in (("record_success", State.CLOSED), ("record_failure", State.OPEN)):
        clock.now = 0
        breaker = opened(clock)
        clock.now = 10
        breaker.allow()
        getattr(breaker, outcome)()
        assert breaker.state is expected


def test_late_failures_do_not_extend_the_cooldown():
    clock = FakeClock()
    breaker = opened(clock)
    clock.now = 9
    breaker.record_failure()  # a slow call that started before the breaker opened
    clock.now = 10
    assert breaker.allow()
