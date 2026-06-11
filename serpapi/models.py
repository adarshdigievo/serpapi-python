import json

from collections import UserDict

from .textui import prettify_json


class BaseSerpResults(UserDict):
    """Common dictionary behavior for sync and async SerpApi results."""

    def __init__(self, data, *, client):
        super().__init__(data)
        self.client = client

    def __getstate__(self):
        return self.data

    def __setstate__(self, state):
        self.data = state

    def __repr__(self):
        """The visual representation of the data, pretty printed for ease of use."""

        return prettify_json(json.dumps(self.data, indent=4))

    def as_dict(self):
        """Returns the data as a standard Python dictionary."""

        return self.data.copy()

    @property
    def next_page_url(self):
        """The URL of the next page of results, if any."""

        serpapi_pagination = self.data.get("serpapi_pagination")

        if serpapi_pagination:
            return serpapi_pagination.get("next")

    @classmethod
    def from_http_response(cls, response, *, client=None):
        """Construct a results object from an HTTP response.

        An instance of this class is returned if the response is a valid JSON object.
        Otherwise, the raw text is returned.
        """

        try:
            return cls(response.json(), client=client)
        except ValueError:
            return response.text


class SerpResults(BaseSerpResults):
    """A dictionary-like object that represents sync SerpApi results."""

    def next_page(self):
        """Return the next page of results, if any."""

        if self.next_page_url:
            # Include support for the API key, as it is not included in the next page URL.
            params = {"api_key": self.client.api_key}

            response = self.client.request("GET", path=self.next_page_url, params=params)
            return SerpResults.from_http_response(response, client=self.client)

    def yield_pages(self, max_pages=1_000):
        """Yield the next ``n`` pages of search results, if any."""

        current_page_count = 0
        current_page = self

        while current_page and current_page_count < max_pages:
            yield current_page
            current_page_count += 1
            if current_page.next_page_url:
                current_page = current_page.next_page()
            else:
                break


class AsyncSerpResults(SerpResults):
    """A dictionary-like object that represents async SerpApi results."""

    async def next_page(self):
        """Return the next page of results, if any."""

        if self.next_page_url:
            # Include support for the API key, as it is not included in the next page URL.
            params = {"api_key": self.client.api_key}

            response = await self.client.request("GET", path=self.next_page_url, params=params)
            return AsyncSerpResults.from_http_response(response, client=self.client)

    async def yield_pages(self, max_pages=1_000):
        """Yield the next ``n`` pages of search results, if any."""

        current_page_count = 0
        current_page = self

        while current_page and current_page_count < max_pages:
            yield current_page
            current_page_count += 1
            if current_page.next_page_url:
                current_page = await current_page.next_page()
            else:
                break
