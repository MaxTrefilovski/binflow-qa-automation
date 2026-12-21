import os
from threading import Thread

import pytest
import requests
from playwright.sync_api import sync_playwright

from app import make_server


@pytest.fixture
def url():
    with make_server() as server:
        thread = Thread(target=server.serve_forever, args=(0.03,), daemon=True)
        thread.start()
        yield f"http://127.0.0.1:{server.server_port}"
        server.shutdown()
        thread.join()


@pytest.fixture
def api(url):
    login = requests.post(url + "/login", json={"user": "demo", "password": "demo"}, timeout=5)
    headers = {"X-Session": login.json()["token"]}

    def post(route, **data):
        return requests.post(url + "/" + route, json=data, headers=headers, timeout=5)

    return post


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL") or None)
        yield browser
        browser.close()


@pytest.fixture
def page(browser, url):
    page = browser.new_page(viewport={"width": 1280, "height": 830})
    page.set_default_timeout(4000)
    page.goto(url)
    yield page
    page.context.close()
