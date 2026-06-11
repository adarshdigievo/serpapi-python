import asyncio
import json
from urllib.parse import parse_qsl, urlsplit, urlunsplit

import requests

from .exceptions import (
    HTTPConnectionError,
    HTTPError,
    TimeoutError,
)
from .__version__ import __version__


class BaseHTTPClient:
    """Shared request preparation for sync and async HTTP clients."""

    BASE_DOMAIN = "https://serpapi.com"
    USER_AGENT = f"serpapi-python, v{__version__}"

    def __init__(self, *, api_key=None, timeout=None):
        # Used to authenticate requests.
        # TODO: do we want to support the environment variable? Seems like a security risk.
        self.api_key = api_key
        self.timeout = timeout

    def _prepare_request(self, path, params, kwargs):
        # Inject the API Key into the params.
        if "api_key" not in params:
            params["api_key"] = self.api_key

        if not path.startswith("http"):
            url = self.BASE_DOMAIN + path
        else:
            url = path

        parts = urlsplit(url)
        if parts.query:
            query_params = dict(parse_qsl(parts.query, keep_blank_values=True))
            query_params.update(params)
            params.clear()
            params.update(query_params)
            url = urlunsplit((parts.scheme, parts.netloc, parts.path, "", parts.fragment))

        if self.timeout and "timeout" not in kwargs:
            kwargs["timeout"] = self.timeout

        return url, {"User-Agent": self.USER_AGENT}


class HTTPClient(BaseHTTPClient):
    """This class handles outgoing sync HTTP requests to SerpApi.com."""

    def __init__(self, *, api_key=None, timeout=None):
        super().__init__(api_key=api_key, timeout=timeout)
        self.session = requests.Session()

    def request(self, method, path, params, *, assert_200=True, **kwargs):
        url, headers = self._prepare_request(path, params, kwargs)

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                headers=headers,
                **kwargs,
            )
        except requests.exceptions.ConnectionError as e:
            raise HTTPConnectionError(e)
        except requests.exceptions.Timeout as e:
            raise TimeoutError(e)

        if assert_200:
            raise_for_status(response)

        return response


class AsyncHTTPClient(BaseHTTPClient):
    """This class handles outgoing async HTTP requests to SerpApi.com."""

    def __init__(self, *, api_key=None, timeout=None):
        super().__init__(api_key=api_key, timeout=timeout)
        self.session = None

    async def request(self, method, path, params, *, assert_200=True, **kwargs):
        aiohttp = _import_aiohttp()
        url, headers = self._prepare_request(path, params, kwargs)
        _prepare_aiohttp_kwargs(kwargs, aiohttp)

        try:
            session = await self._get_session(aiohttp)
            async with session.request(
                method=method,
                url=url,
                params=params,
                headers=headers,
                **kwargs,
            ) as response:
                wrapped_response = AioHTTPResponse(response, await response.text())
        except asyncio.TimeoutError as e:
            raise TimeoutError(e)
        except aiohttp.ClientConnectionError as e:
            raise HTTPConnectionError(e)

        if assert_200:
            raise_for_status(wrapped_response)

        return wrapped_response

    async def _get_session(self, aiohttp):
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()

        return self.session

    async def aclose(self):
        """Close the underlying async HTTP session."""
        if self.session is not None and not self.session.closed:
            await self.session.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        await self.aclose()


class AioHTTPResponse:
    """Small response adapter with the sync shape used by SerpResults."""

    def __init__(self, response, text):
        self.status = response.status
        self.status_code = response.status
        self.headers = response.headers
        self.url = response.url
        self.request = response.request_info
        self.text = text

    def json(self):
        return json.loads(self.text)

    def raise_for_status(self):
        if 400 <= self.status_code:
            raise AioHTTPStatusError(self)


class AioHTTPStatusError(Exception):
    """Status error adapter for shared SerpApi HTTPError handling."""

    def __init__(self, response):
        self.response = response
        self.request = response.request

        super().__init__(f"{response.status_code} error for url {response.url}")


def _import_aiohttp():
    try:
        import aiohttp
    except ImportError as e:
        raise ImportError(
            "AsyncClient requires aiohttp. Install it with `pip install serpapi[async]`."
        ) from e

    return aiohttp


def _prepare_aiohttp_kwargs(kwargs, aiohttp):
    timeout = kwargs.get("timeout")
    if timeout is not None and not isinstance(timeout, aiohttp.ClientTimeout):
        kwargs["timeout"] = aiohttp.ClientTimeout(total=timeout)

    if "verify" in kwargs:
        kwargs["ssl"] = kwargs.pop("verify")

    if "proxies" in kwargs:
        proxies = kwargs.pop("proxies")
        if isinstance(proxies, dict):
            kwargs["proxy"] = proxies.get("https") or proxies.get("http")
        else:
            kwargs["proxy"] = proxies

    # These requests options do not map cleanly to aiohttp per-call behavior
    # for this parsed-results client, so keep them from leaking to aiohttp.
    kwargs.pop("cert", None)
    kwargs.pop("stream", None)


def raise_for_status(response):
    """Raise an exception if the status code is not 200."""
    # TODO: put custom behavior in here for various status codes.

    try:
        response.raise_for_status()
    except requests.exceptions.HTTPError as e:
        raise HTTPError(e)
    except AioHTTPStatusError as e:
        raise HTTPError(e)
