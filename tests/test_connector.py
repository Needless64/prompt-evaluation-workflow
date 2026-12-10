"""TC-04: mock connector failure, bounded retries (<=3), then failure logged."""
from connector import call


def test_success_single_attempt():
    res = call("prompt", "hello world", max_retries=3, latency_ms=0)
    assert res.output is not None
    assert res.error_code is None
    assert res.attempts == 1


def test_failure_bounded_retries():
    res = call("prompt", "trigger simulated connector failure", max_retries=3, latency_ms=0)
    assert res.output is None
    assert res.error_code == "SIMULATED_CONNECTOR_FAILURE"
    assert res.attempts == 4  # 1 initial + 3 retries
