import socket

import pytest

from browserproxy import Browser


def test_connect_timeout_stops_server():
    browser = Browser(port=0)

    try:
        with pytest.raises(TimeoutError, match="等待 Chrome 扩展连接超时"):
            browser.connect(timeout=0.05)

        assert not browser.connected
        assert not browser._ws_server._thread.is_alive()
    finally:
        browser.disconnect()


def test_connect_reports_port_already_in_use():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        browser = Browser(port=listener.getsockname()[1])

        try:
            with pytest.raises(OSError):
                browser.connect(timeout=0.05)

            assert not browser.connected
            assert not browser._ws_server._thread.is_alive()
        finally:
            browser.disconnect()

    with pytest.raises(TimeoutError, match="等待 Chrome 扩展连接超时"):
        browser.connect(timeout=0.05)

    assert not browser._ws_server._thread.is_alive()
