# conftest.py — Shared setup for all Nayax POS tests.
# This file is loaded automatically by pytest before running any test.

import pytest
import uiautomator2 as u2

APP_PACKAGE = "com.nayax.pos"


@pytest.fixture(scope="session")
def device():
    """
    Connect to the Android device once for the whole test session.
    All tests share this connection — much faster than reconnecting each time.
    """
    d = u2.connect()   # auto-detect connected device
    yield d


@pytest.fixture(autouse=True)
def fresh_app(device):
    """
    Before every test: relaunch the app from scratch so each test starts
    from a clean known state, not wherever the last test left off.
    """
    device.app_stop(APP_PACKAGE)
    device.app_start(APP_PACKAGE)
    import time; time.sleep(3)   # wait for splash screen to finish
    yield
    # Nothing to do after the test — next test's fixture will relaunch anyway
