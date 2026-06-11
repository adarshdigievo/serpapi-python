class SerpApiError(Exception):
    """Base class for exceptions in this module."""

    pass


class APIKeyNotProvided(ValueError, SerpApiError):
    """API key is not provided."""

    pass


class SearchIDNotProvided(ValueError, SerpApiError):
    """Search ID is not provided."""

    pass


class HTTPError(SerpApiError):
    """HTTP Error."""

    def __init__(self, original_exception):
        self.original_exception = original_exception
        self.response = getattr(original_exception, "response", None)
        self.request = getattr(original_exception, "request", None)
        self.status_code = getattr(self.response, "status_code", -1)
        self.error = self._extract_error(self.response)

        super().__init__(*getattr(original_exception, "args", ()))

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


class HTTPConnectionError(HTTPError):
    """Connection Error."""

    pass


class TimeoutError(SerpApiError):
    """Timeout Error."""

    def __init__(self, original_exception):
        self.original_exception = original_exception

        super().__init__(*getattr(original_exception, "args", ()))
