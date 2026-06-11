import pytest

import serpapi


SEARCH_CASES = [
    pytest.param(
        {"engine": "google", "q": "coffee", "location": "Austin, Texas, United States", "num": 10},
        "organic_results",
        id="google-location",
    ),
    pytest.param(
        {"engine": "bing", "q": "coffee", "cc": "US", "count": 10},
        "organic_results",
        id="bing-country",
    ),
    pytest.param(
        {"engine": "google_images", "q": "coffee", "ijn": 0},
        "images_results",
        id="google-images-page",
    ),
]


def assert_successful_search(result, params, results_key):
    assert isinstance(result, serpapi.SerpResults)
    assert result.get("error") is None
    assert result["search_metadata"]["id"]
    assert result["search_parameters"]["engine"] == params["engine"]

    results = result.get(results_key)
    assert isinstance(results, list)
    assert results
    assert all(isinstance(item, dict) for item in results[:3])


@pytest.mark.parametrize("params,results_key", SEARCH_CASES)
def test_search_contract_for_multiple_engines(client, params, results_key):
    result = client.search(params.copy())

    assert_successful_search(result, params, results_key)


def test_google_search_pagination_returns_distinct_pages(client):
    first_page = client.search({"engine": "google", "q": "coffee", "num": 10})

    assert first_page.next_page_url

    pages = list(first_page.yield_pages(max_pages=2))

    assert len(pages) == 2
    assert pages[0]["search_metadata"]["id"] != pages[1]["search_metadata"]["id"]

    for page in pages:
        assert_successful_search(
            page,
            {"engine": "google"},
            "organic_results",
        )
