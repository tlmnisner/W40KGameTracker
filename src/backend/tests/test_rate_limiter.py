"""Unit tests for the rate limiter dependency."""
import asyncio
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from services import rate_limiter
from services.rate_limiter import rate_limit


def make_request(client_host: str = "1.2.3.4"):
    request = MagicMock()
    request.client.host = client_host
    return request


@pytest.fixture(autouse=True)
def reset_rate_limiter_state():
    """Clear the module-level request tracking between tests."""
    rate_limiter._requests.clear()
    yield
    rate_limiter._requests.clear()


class TestRateLimit:
    @pytest.mark.anyio
    async def test_allows_requests_under_limit(self):
        dep = rate_limit(max_requests=3, window_seconds=60)
        req = make_request()
        await dep(req)
        await dep(req)
        # Third request is still within limit
        await dep(req)

    @pytest.mark.anyio
    async def test_blocks_requests_over_limit(self):
        dep = rate_limit(max_requests=2, window_seconds=60)
        req = make_request()
        await dep(req)
        await dep(req)
        with pytest.raises(HTTPException) as exc_info:
            await dep(req)
        assert exc_info.value.status_code == 429
        assert "Retry-After" in exc_info.value.headers

    @pytest.mark.anyio
    async def test_different_clients_tracked_independently(self):
        dep = rate_limit(max_requests=1, window_seconds=60)
        req_a = make_request("10.0.0.1")
        req_b = make_request("10.0.0.2")
        await dep(req_a)
        await dep(req_b)  # different client, should not be blocked
        with pytest.raises(HTTPException):
            await dep(req_a)  # same client, now blocked

    @pytest.mark.anyio
    async def test_retry_after_header_present(self):
        dep = rate_limit(max_requests=1, window_seconds=60)
        req = make_request()
        await dep(req)
        with pytest.raises(HTTPException) as exc_info:
            await dep(req)
        retry_after = exc_info.value.headers["Retry-After"]
        assert int(retry_after) > 0
        assert int(retry_after) <= 60

    @pytest.mark.anyio
    async def test_window_expiry_allows_requests_again(self):
        """After the window passes, old timestamps are evicted."""
        dep = rate_limit(max_requests=1, window_seconds=0.05)  # 50ms window
        req = make_request()
        await dep(req)
        with pytest.raises(HTTPException):
            await dep(req)
        # Wait for window to expire
        await asyncio.sleep(0.06)
        await dep(req)  # should succeed now

    @pytest.mark.anyio
    async def test_no_client_host_uses_unknown(self):
        dep = rate_limit(max_requests=1, window_seconds=60)
        req = MagicMock()
        req.client = None
        await dep(req)
        with pytest.raises(HTTPException):
            await dep(req)
