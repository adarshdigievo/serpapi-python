import requests


class SerpApiError(Exception):
    """Base class for exceptions in this module."""

    pass


class APIKeyNotProvided(ValueError, SerpApiError):
    """API key is not provided."""

    pass


class SearchIDNotProvided(ValueError, SerpApiError):
    """Search ID is not provided."""

    pass


class HTTPError(requests.exceptions.HTTPError, SerpApiError):
    """HTTP Error."""

    def __init__(self, original_exception):
        self.original_exception = original_exception
        self.response = getattr(original_exception, "response", None)
        self.request = getattr(original_exception, "request", None)
        self.status_code = self._status_code(self.response)
        self.error = self._extract_error(self.response)

        super().__init__(
            *getattr(original_exception, "args", ()),
            response=self.response,
            request=self.request,
        )

    @staticmethod
    def _status_code(response):
        if response is None:
            return -1

        return getattr(response, "status_code", getattr(response, "status", -1))

    @staticmethod
    def _extract_error(response):
        if response is None:
            return None

        try:
            body = response.json()
        except ValueError:
            return None

        if isinstance(body, dict):
            return body.get("error")

        return None


class HTTPConnectionError(HTTPError, requests.exceptions.ConnectionError, SerpApiError):
    """Connection Error."""

    pass


class TimeoutError(requests.exceptions.Timeout, SerpApiError):
    """Timeout Error."""

    def __init__(self, original_exception):
        self.original_exception = original_exception

        super().__init__(*getattr(original_exception, "args", ()))
