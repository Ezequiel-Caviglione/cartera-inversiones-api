from cartera_api.auth.rate_limit import LoginRateLimiter


def test_login_limit_blocks_sixth_attempt_per_ip_and_expires_window():
    now = [0.0]
    limiter = LoginRateLimiter(clock=lambda: now[0])

    for _ in range(5):
        assert limiter.begin_attempt("198.51.100.10") is None

    retry_after = limiter.begin_attempt("198.51.100.10")
    assert retry_after is not None
    assert 0 < retry_after <= 900
    assert limiter.begin_attempt("198.51.100.11") is None

    now[0] = 901.0
    assert limiter.begin_attempt("198.51.100.10") is None


def test_successful_login_resets_attempts_for_ip():
    limiter = LoginRateLimiter(clock=lambda: 100.0)
    for _ in range(5):
        assert limiter.begin_attempt("198.51.100.10") is None
    assert limiter.begin_attempt("198.51.100.10") is not None

    limiter.reset("198.51.100.10")

    assert limiter.begin_attempt("198.51.100.10") is None
