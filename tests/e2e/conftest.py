"""Playwright fixtures that record a HAR file for every test.

The HAR files are the evidence the Proof agent replays later
(delta debugging on recorded network traffic).
"""
import os
import re
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

BASE_URL = os.environ.get("DEMO_APP_URL", "http://localhost:8080")
ARTIFACTS = Path(os.environ.get("ARTIFACTS_DIR", "artifacts")) / os.environ.get("RUN_ID", "local")


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        yield browser
        browser.close()


@pytest.fixture
def page(browser, request):
    name = re.sub(r"[^A-Za-z0-9_.-]", "_", request.node.name)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    har_path = ARTIFACTS / f"{name}.har"
    context = browser.new_context(base_url=BASE_URL, record_har_path=str(har_path))
    context.tracing.start(screenshots=True, snapshots=True)
    page = context.new_page()
    yield page
    context.tracing.stop(path=str(ARTIFACTS / f"{name}.trace.zip"))
    context.close()  # the HAR is written on close
