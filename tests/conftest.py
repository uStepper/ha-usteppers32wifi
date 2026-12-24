import asyncio
import sys

import pytest
import pytest_socket

# Home Assistant's test harness disables sockets for hermetic tests. This live
# suite talks to a real shield on the LAN and Windows asyncio needs a socketpair
# for its event loop, so keep sockets enabled. aiodns also requires a selector
# loop on Windows.
pytest_socket.disable_socket = lambda *args, **kwargs: None
pytest_socket.socket_allow_hosts = lambda *args, **kwargs: None
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    # Home Assistant's shared connector uses aiodns, which requires a selector
    # loop on Windows; use the threaded resolver for this local live test.
    import aiohttp
    import homeassistant.helpers.aiohttp_client as ha_client
    ha_client.AsyncResolver = aiohttp.ThreadedResolver

pytest_plugins = "pytest_homeassistant_custom_component"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield
