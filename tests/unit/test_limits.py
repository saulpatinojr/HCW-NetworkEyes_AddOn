import asyncio
from types import SimpleNamespace

import pytest
from starlette.requests import ClientDisconnect

from network_assessment.errors import ApiError
from network_assessment.security.limits import READ_DEADLINE_SECONDS, check_declared_length, client_address, read_body


class FakeRequest:
    def __init__(self, chunks, headers=None, delay=0.0):
        self.headers = headers or {}
        self._chunks, self._delay = chunks, delay

    async def stream(self):
        for chunk in self._chunks:
            if self._delay:
                await asyncio.sleep(self._delay)
            yield chunk


def test_the_declared_length_is_checked_before_anything_is_read():
    check_declared_length(FakeRequest([], {"content-length": "10"}), 10)
    check_declared_length(FakeRequest([], {}), 10)
    check_declared_length(FakeRequest([], {"content-length": "not a number"}), 10)
    check_declared_length(FakeRequest([], {"content-length": "²"}), 10)  # a superscript two: `isdigit`, but not int()
    with pytest.raises(ApiError) as caught:
        check_declared_length(FakeRequest([], {"content-length": "11"}), 10)
    assert caught.value.status == 413 and caught.value.details == {"maxUploadBytes": 10}


@pytest.mark.anyio
async def test_a_body_that_trickles_in_is_cut_off_at_the_deadline():
    slow = FakeRequest([b"a"] * 50, delay=0.05)
    with pytest.raises(ApiError) as caught:
        await read_body(slow, 1000, deadline_seconds=0.1)
    assert (caught.value.status, caught.value.code) == (408, "request_timeout")


@pytest.mark.anyio
async def test_a_body_inside_the_deadline_and_the_limit_is_returned_whole():
    assert await read_body(FakeRequest([b"ab", b"cd"]), 10, deadline_seconds=5) == b"abcd"
    assert await read_body(FakeRequest([b"ab", b"cd"]), 10) == b"abcd", "no deadline given: none applied"


@pytest.mark.anyio
async def test_the_size_limit_still_applies_inside_the_deadline():
    with pytest.raises(ApiError) as caught:
        await read_body(FakeRequest([b"x" * 6, b"y" * 6]), 10, deadline_seconds=5)
    assert caught.value.status == 413


def test_the_deadline_is_long_enough_for_a_slow_link_and_short_enough_to_matter():
    assert 10 <= READ_DEADLINE_SECONDS <= 120


@pytest.mark.anyio
async def test_a_disconnect_while_the_body_arrives_is_a_handled_refusal():
    class Gone:
        headers = {}

        async def stream(self):
            yield b"abc"
            raise ClientDisconnect

    with pytest.raises(ApiError) as caught:
        await read_body(Gone(), 100, deadline_seconds=5)
    assert (caught.value.status, caught.value.code) == (400, "client_disconnected")


def fake_request(forwarded: str | None, peer: str = "198.51.100.9"):
    headers = {"x-forwarded-for": forwarded} if forwarded is not None else {}
    return SimpleNamespace(headers=headers, client=SimpleNamespace(host=peer))


def test_the_forwarded_address_is_used_only_when_it_is_an_address():
    assert client_address(fake_request("203.0.113.5, 10.0.0.1"), True) == "203.0.113.5"
    for garbage in ("", "not an address", "1.2.3", "203.0.113.5.7", "<script>", "unknown", "x" * 500):
        assert client_address(fake_request(garbage), True) == "198.51.100.9", garbage
    assert client_address(fake_request(None), True) == "198.51.100.9"
    assert client_address(fake_request("203.0.113.5"), False) == "198.51.100.9", "ignored unless the proxy is trusted"


def test_an_ipv6_client_is_one_client_per_64():
    a = client_address(fake_request("2001:db8:1:2:aaaa:bbbb:cccc:1"), True)
    b = client_address(fake_request("2001:db8:1:2:ffff:eeee:dddd:2"), True)
    other = client_address(fake_request("2001:db8:1:3::1"), True)
    assert a == b == "2001:db8:1:2::/64" and other != a
    assert client_address(fake_request(None, peer="2001:db8::1"), False) == "2001:db8::/64"


def test_an_ipv4_client_seen_as_a_mapped_ipv6_address_keeps_its_own_key():
    mapped = client_address(fake_request("::ffff:203.0.113.5"), True)
    assert mapped == client_address(fake_request("203.0.113.5"), True) == "203.0.113.5"
    assert client_address(fake_request("::ffff:203.0.113.6"), True) != mapped
    assert client_address(fake_request(None, peer="::ffff:198.51.100.2"), False) == "198.51.100.2"
    assert client_address(fake_request("::1"), True) == "::/64"
