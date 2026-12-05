"""Opt-in Chromium rendering for exact institutional records, never an access fallback."""

from __future__ import annotations

import io
from email.message import Message
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError
from urllib.parse import urlsplit

from gardening.research.assessment import AUTHORITY_HOSTS
from gardening.research.client import ResearchClient
from gardening.research.exceptions import ResearchRequestError


def _render_page(url: str, locator: str, timeout: float) -> dict[str, Any]:
    try:
        from playwright.sync_api import Error, TimeoutError, sync_playwright
    except ImportError as error:
        raise RuntimeError(
            "Browser capture requires the browser extra and Chromium: "
            "pip install -e '.[browser]' && python -m playwright install chromium"
        ) from error

    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch()
            try:
                context = browser.new_context(service_workers="block", accept_downloads=False)
                origin = urlsplit(url).netloc

                def route_request(route):
                    request = route.request
                    parsed = urlsplit(request.url)
                    if (
                        parsed.scheme == "https" and parsed.netloc == origin
                        and not parsed.username and not parsed.password
                        and request.method == "GET"
                        and (not request.is_navigation_request() or request.url == url)
                    ):
                        route.continue_()
                    else:
                        route.abort("blockedbyclient")

                context.route("**/*", route_request)
                context.route_web_socket("**/*", lambda websocket: websocket.close())
                page = context.new_page()
                page.set_default_timeout(timeout * 1000)
                response = page.goto(url, wait_until="domcontentloaded", timeout=timeout * 1000)
                if response is None:
                    raise RuntimeError("Browser navigation produced no HTTP response")
                if response.status == 200:
                    page.wait_for_function(
                        "locator => document.body && document.body.innerText.includes(locator)",
                        arg=locator,
                    )
                return {
                    "status": response.status,
                    "final_url": page.url,
                    "body": page.content().encode("utf-8"),
                    "headers": {
                        **{name: value for name, value in response.all_headers().items()
                           if name.lower() != "content-type"},
                        "Content-Type": "text/html; charset=utf-8",
                    },
                    "browser_version": browser.version,
                }
            finally:
                browser.close()
        except TimeoutError as error:
            raise ResearchRequestError("browser", url, "browser_timeout") from error
        except Error as error:
            raise ResearchRequestError("browser", url, "browser_error") from error


class _RenderedResponse:
    capture_method = "browser_dom"

    def __init__(self, result: dict[str, Any]):
        self.result = result
        self.browser_version = result.get("browser_version", "")
        self.headers = Message()
        for name, value in result["headers"].items():
            self.headers[name] = value

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size: int) -> bytes:
        return self.result["body"][:size]

    def getcode(self) -> int:
        return self.result["status"]

    def geturl(self) -> str:
        return self.result["final_url"]


class BrowserResearchClient(ResearchClient):
    """Use the standard cooldown/cache/retry machinery with a separate rendered cache."""

    def __init__(
        self, cache_dir: Path, *, record_locator: str,
        renderer: Callable[[str, str, float], dict[str, Any]] = _render_page,
        **options: Any,
    ):
        def open_page(request, timeout):
            parsed = urlsplit(request.full_url)
            if parsed.hostname not in AUTHORITY_HOSTS:
                raise ValueError("Browser capture requires an allow-listed institutional host")
            result = renderer(request.full_url, record_locator, timeout)
            if result["final_url"] != request.full_url:
                raise ValueError("Browser source redirected; capture the final exact URL separately")
            response = _RenderedResponse(result)
            if result["status"] != 200:
                raise HTTPError(
                    request.full_url, result["status"], "browser navigation failed",
                    response.headers, io.BytesIO(result["body"]),
                )
            return response

        super().__init__(
            cache_dir / "rendered", cooldown_dir=cache_dir, opener=open_page, **options
        )
