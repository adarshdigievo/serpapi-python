import asyncio

import pytest

import serpapi
from tests.test_live_search_contract import SEARCH_CASES, assert_successful_search


def run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@pytest.mark.parametrize("params,results_key", SEARCH_CASES)
def test_async_search_contract_for_multiple_engines(api_key, params, results_key):
    async def run_search():
        async with serpapi.AsyncClient(api_key=api_key) as client:
            return await client.search(params.copy())

    result = run_async(run_search())

    assert isinstance(result, serpapi.AsyncSerpResults)
    assert_successful_search(result, params, results_key)


def test_async_google_search_pagination_returns_distinct_pages(api_key):
    async def run_search():
        async with serpapi.AsyncClient(api_key=api_key) as client:
            first_page = await client.search({"engine": "google", "q": "coffee", "num": 10})

            pages = []
            async for page in first_page.yield_pages(max_pages=2):
                pages.append(page)

            return first_page, pages

    first_page, pages = run_async(run_search())

    assert first_page.next_page_url
    assert len(pages) == 2
    assert pages[0]["search_metadata"]["id"] != pages[1]["search_metadata"]["id"]

    for page in pages:
        assert isinstance(page, serpapi.AsyncSerpResults)
        assert_successful_search(
            page,
            {"engine": "google"},
            "organic_results",
        )
