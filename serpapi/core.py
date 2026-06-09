from .http import AsyncHTTPClient, HTTPClient
from .exceptions import SearchIDNotProvided
from .models import AsyncSerpResults, SerpResults


REQUEST_KWARGS = ["timeout", "proxies", "verify", "stream", "cert"]


def _split_params_and_request_kwargs(params, kwargs):
    if params is None:
        params = {}

    request_kwargs = {}
    for key in REQUEST_KWARGS:
        if key in kwargs:
            request_kwargs[key] = kwargs.pop(key)

    if kwargs:
        params.update(kwargs)

    return params, request_kwargs


class Client(HTTPClient):
    """A class that handles API requests to SerpApi in a user-friendly manner.

    :param api_key: The API Key to use for SerpApi.com.

    Please provide ``api_key`` when instantiating this class. We recommend storing this in an environment variable, like so:

        .. code-block:: bash

            $ export SERPAPI_KEY=YOUR_API_KEY

        .. code-block:: python

            import os
            import serpapi

            serpapi = serpapi.Client(api_key=os.environ["SERPAPI_KEY"])

    """

    DASHBOARD_URL = "https://serpapi.com/dashboard"

    def __init__(self, *, api_key=None, timeout=None):
        super().__init__(api_key=api_key, timeout=timeout)

    def __repr__(self):
        return "<SerpApi Client>"

    def search(self, params: dict = None, **kwargs):
        """Fetch a page of results from SerpApi."""
        params, request_kwargs = _split_params_and_request_kwargs(params, kwargs)

        response = self.request("GET", "/search", params=params, **request_kwargs)

        return SerpResults.from_http_response(response, client=self)

    def search_archive(self, params: dict = None, **kwargs):
        """Get a result from the SerpApi Search Archive API."""
        params, request_kwargs = _split_params_and_request_kwargs(params, kwargs)

        try:
            search_id = params["search_id"]
        except KeyError:
            raise SearchIDNotProvided(
                f"Please provide 'search_id', found here: { self.DASHBOARD_URL }"
            )

        response = self.request("GET", f"/searches/{ search_id }", params=params, **request_kwargs)
        return SerpResults.from_http_response(response, client=self)

    def locations(self, params: dict = None, **kwargs):
        """Get a list of supported Google locations."""
        params, request_kwargs = _split_params_and_request_kwargs(params, kwargs)

        response = self.request(
            "GET",
            "/locations.json",
            params=params,
            assert_200=True,
            **request_kwargs,
        )
        return response.json()

    def account(self, params: dict = None, **kwargs):
        """Get SerpApi account information."""
        params, request_kwargs = _split_params_and_request_kwargs(params, kwargs)

        response = self.request(
            "GET",
            "/account.json",
            params=params,
            assert_200=True,
            **request_kwargs,
        )
        return response.json()


class AsyncClient(AsyncHTTPClient):
    """A class that handles async API requests to SerpApi."""

    DASHBOARD_URL = Client.DASHBOARD_URL

    def __init__(self, *, api_key=None, timeout=None):
        super().__init__(api_key=api_key, timeout=timeout)

    def __repr__(self):
        return "<SerpApi AsyncClient>"

    async def search(self, params: dict = None, **kwargs):
        """Fetch a page of results from SerpApi asynchronously."""
        params, request_kwargs = _split_params_and_request_kwargs(params, kwargs)

        response = await self.request("GET", "/search", params=params, **request_kwargs)

        return AsyncSerpResults.from_http_response(response, client=self)

    async def search_archive(self, params: dict = None, **kwargs):
        """Get a result from the SerpApi Search Archive API asynchronously."""
        params, request_kwargs = _split_params_and_request_kwargs(params, kwargs)

        try:
            search_id = params["search_id"]
        except KeyError:
            raise SearchIDNotProvided(
                f"Please provide 'search_id', found here: { self.DASHBOARD_URL }"
            )

        response = await self.request("GET", f"/searches/{ search_id }", params=params, **request_kwargs)
        return AsyncSerpResults.from_http_response(response, client=self)

    async def locations(self, params: dict = None, **kwargs):
        """Get a list of supported Google locations asynchronously."""
        params, request_kwargs = _split_params_and_request_kwargs(params, kwargs)

        response = await self.request(
            "GET",
            "/locations.json",
            params=params,
            assert_200=True,
            **request_kwargs,
        )
        return response.json()

    async def account(self, params: dict = None, **kwargs):
        """Get SerpApi account information asynchronously."""
        params, request_kwargs = _split_params_and_request_kwargs(params, kwargs)

        response = await self.request(
            "GET",
            "/account.json",
            params=params,
            assert_200=True,
            **request_kwargs,
        )
        return response.json()


# An un-authenticated client instance.
_client = Client()
search = _client.search
search_archive = _client.search_archive
locations = _client.locations
account = _client.account
