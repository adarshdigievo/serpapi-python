import httpx
from urllib.parse import parse_qsl, urlsplit, urlunsplit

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
        self.session = httpx.Client()

    def request(self, method, path, params, *, assert_200=True, **kwargs):
        url, headers = self._prepare_request(path, params, kwargs)
        client_options = _pop_httpx_client_options(kwargs)

        try:
            if client_options:
                with httpx.Client(**client_options) as session:
                    response = session.request(
                        method=method,
                        url=url,
                        params=params,
                        headers=headers,
                        **kwargs,
                    )
            else:
                response = self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    headers=headers,
                    **kwargs,
                )
        except httpx.TimeoutException as e:
            raise TimeoutError(e)
        except httpx.TransportError as e:
            raise HTTPConnectionError(e)

        if assert_200:
            raise_for_status(response)

        return response

    def close(self):
        """Close the underlying sync HTTP session."""
        self.session.close()


class AsyncHTTPClient(BaseHTTPClient):
    """This class handles outgoing async HTTP requests to SerpApi.com."""

    def __init__(self, *, api_key=None, timeout=None):
        super().__init__(api_key=api_key, timeout=timeout)
        self.session = httpx.AsyncClient()

    async def request(self, method, path, params, *, assert_200=True, **kwargs):
        url, headers = self._prepare_request(path, params, kwargs)
        client_options = _pop_httpx_client_options(kwargs)

        try:
            if client_options:
                async with httpx.AsyncClient(**client_options) as session:
                    response = await session.request(
                        method=method,
                        url=url,
                        params=params,
                        headers=headers,
                        **kwargs,
                    )
            else:
                response = await self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    headers=headers,
                    **kwargs,
                )
        except httpx.TimeoutException as e:
            raise TimeoutError(e)
        except httpx.TransportError as e:
            raise HTTPConnectionError(e)

        if assert_200:
            raise_for_status(response)

        return response

    async def aclose(self):
        """Close the underlying async HTTP session."""
        await self.session.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        await self.aclose()


def _pop_httpx_client_options(kwargs):
    """Translate requests-style per-call options that httpx keeps on clients."""
    client_options = {}

    for key in ["verify", "cert"]:
        if key in kwargs:
            client_options[key] = kwargs.pop(key)

    if "proxies" in kwargs:
        proxies = kwargs.pop("proxies")
        if isinstance(proxies, dict):
            client_options["proxy"] = proxies.get("https") or proxies.get("http")
        else:
            client_options["proxy"] = proxies

    # The public API historically accepted stream, but this client returns parsed
    # results, so the request is always read into memory.
    kwargs.pop("stream", None)

    return client_options


def raise_for_status(response):
    """Raise an exception if the status code is not 200."""
    # TODO: put custom behavior in here for various status codes.

    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as e:
        raise HTTPError(e)
