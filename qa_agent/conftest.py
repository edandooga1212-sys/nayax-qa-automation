"""
Root pytest fixtures — device connection and app lifecycle.
Every test receives `app` which is a live uiautomator2 device with the
ECR app already running and ready.
"""
import pytest
import uiautomator2 as u2

APP_PACKAGE  = "com.nayax.pos"
APP_ACTIVITY = "com.nayax.pos.view.main.MainActivity"


@pytest.fixture(scope="session")
def device():
    """Connect to the ADB device once for the whole test session."""
    d = u2.connect()
    d.implicitly_wait(10)
    yield d


@pytest.fixture(scope="function")
def app(device):
    """
    Launch the app fresh before each test.
    Stops and restarts so every test starts from a clean state.
    """
    device.app_start(APP_PACKAGE, APP_ACTIVITY, stop=True)
    device.wait_activity(APP_ACTIVITY, timeout=15)
    yield device
    device.app_stop(APP_PACKAGE)
