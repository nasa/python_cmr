from datetime import datetime, timezone
from typing import Dict, Optional
from unittest.mock import patch

import pytest
import requests

from cmr import CollectionQuery, ToolQuery


def response(status: int = 200, headers: Optional[Dict[str, str]] = None) -> requests.Response:
    result = requests.Response()
    result.status_code = status
    result.headers.update(headers or {})
    return result


def test_retry_continues_from_the_same_page():
    first = response(headers={"CMR-Search-After": "cursor"})
    first._content = b'{"feed":{"entry":[1]}}'
    limited = response(429, {"Retry-After": "2"})
    last = response()
    last._content = b'{"feed":{"entry":[2]}}'
    query = CollectionQuery()
    query.headers["Client-Id"] = "test"

    with patch("cmr.queries.requests.get", side_effect=[first, limited, last]) as get, \
            patch("time.sleep") as sleep:
        assert list(query.results(page_size=1)) == [1, 2]

    sleep.assert_called_once_with(2)
    assert get.call_count == 3
    assert get.call_args_list[1] == get.call_args_list[2]
    assert get.call_args.kwargs["headers"] == {"Client-Id": "test", "cmr-search-after": "cursor"}
    assert get.call_args.kwargs["params"] == {"page_size": 1}


def test_retry_after_http_date():
    limited = response(429, {"Retry-After": "Wed, 21 Oct 2015 07:28:00 GMT"})
    success = response(headers={"CMR-Hits": "3"})
    with patch("cmr.queries.requests.get", side_effect=[limited, success]), \
            patch("cmr.queries.datetime") as clock, patch("time.sleep") as sleep:
        clock.now.return_value = datetime(2015, 10, 21, 7, 27, 55, tzinfo=timezone.utc)
        assert CollectionQuery().hits() == 3

    sleep.assert_called_once_with(5)


@pytest.mark.parametrize("status,headers", [
    (429, {}),
    (429, {"Retry-After": "3601"}),
    (429, {"Retry-After": "-1"}),
    (429, {"Retry-After": "invalid"}),
    (503, {"Retry-After": "1"}),
])
def test_no_retry_without_a_valid_moderation_delay(status, headers):
    with patch("cmr.queries.requests.get", return_value=response(status, headers)) as get, \
            patch("time.sleep") as sleep, pytest.raises(requests.HTTPError):
        CollectionQuery().hits()

    get.assert_called_once()
    sleep.assert_not_called()


def test_repeated_moderation_propagates_the_last_error():
    limited = response(429, {"Retry-After": "2"})
    with patch("cmr.queries.requests.get", return_value=limited) as get, \
            patch("time.sleep") as sleep, pytest.raises(requests.HTTPError) as exc:
        ToolQuery().get()

    assert exc.value.response is limited
    assert get.call_count == 2
    sleep.assert_called_once_with(2)
