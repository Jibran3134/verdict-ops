import pytest

from scripts import smoke


class Clock:
    seconds = 0

    def monotonic(self):
        return self.seconds

    def sleep(self, seconds):
        self.seconds += seconds


class Client:
    def __init__(self, clock, status='running', completes_at=None):
        self.clock, self.status, self.completes_at = clock, status, completes_at

    def get(self, path):
        status = self.status
        if self.completes_at is not None and self.clock.seconds >= self.completes_at:
            status = 'completed'
        self.result = {'status': status, 'stage': 'scoring', 'run_id': 'run-test'}
        return self

    def raise_for_status(self):
        pass

    def json(self):
        return self.result


@pytest.fixture
def clock(monkeypatch):
    clock = Clock()
    monkeypatch.setattr(smoke.time, 'monotonic', clock.monotonic)
    monkeypatch.setattr(smoke.time, 'sleep', clock.sleep)
    return clock


def test_slow_model_can_complete_after_old_ninety_second_limit(clock):
    result = smoke.wait_for_run(Client(clock, completes_at=110), 'run-test', 180)
    assert result['status'] == 'completed' and clock.seconds == 110


def test_pending_model_still_fails_at_finite_deadline(clock):
    with pytest.raises(TimeoutError, match='exceeded 90s'):
        smoke.wait_for_run(Client(clock), 'run-test', 90)
    assert clock.seconds == 90


@pytest.mark.parametrize('status', ['failed', 'waiting_approval', 'waiting_answer', 'cancelled'])
def test_terminal_failure_or_human_pause_is_never_a_success(clock, status):
    with pytest.raises(RuntimeError, match=status):
        smoke.wait_for_run(Client(clock, status=status), 'run-test', 1200)
    assert clock.seconds == 0
