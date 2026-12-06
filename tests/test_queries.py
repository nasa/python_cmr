from typing import Dict, List
from urllib.parse import parse_qs, urlparse

from cmr import Query


def _query_string(query: Query) -> Dict[str, List[str]]:
    return parse_qs(urlparse(query._build_url()).query)


def test_plural_unknown_parameter_tuple_expands_in_url():
    query = MockQuery().parameters(unknown_parameter=["foo", "bar"])

    assert query.params["unknown_parameter[]"] == ("foo", "bar")
    assert _query_string(query)["unknown_parameter[]"] == ["foo", "bar"]


def test_plural_unknown_parameter_singleton_tuple_expands_in_url():
    query = MockQuery().parameters(unknown_parameter=["foo"])

    assert _query_string(query)["unknown_parameter[]"] == ["foo"]


def test_plural_unknown_parameter_empty_tuple_adds_no_param():
    query = MockQuery().parameters(unknown_parameter=[])

    assert "unknown_parameter[]" not in _query_string(query)


def test_tuple_parameter_without_suffix_gets_suffix_in_url():
    query = MockQuery()
    query.params["instance_format"] = ("json", "umm_json")

    assert _query_string(query)["instance_format[]"] == ["json", "umm_json"]


def test_list_parameter_without_suffix_is_unchanged():
    query = MockQuery()
    query.params["concept_id"] = ["C123", "C456"]

    assert _query_string(query)["concept_id[]"] == ["C123", "C456"]


def test_scalar_and_bool_parameters_are_unchanged():
    query = MockQuery()
    query.params["short_name"] = "AST_L1T"
    query.params["online_only"] = True

    assert _query_string(query) == {
        "short_name": ["AST_L1T"],
        "online_only": ["true"],
    }


class MockQuery(Query):

    def __init__(self) -> None:
        super().__init__("/foo")

    def _valid_state(self) -> bool:
        return True


def test_query_headers_initially_empty():
    query = MockQuery()
    assert query.headers == {}


def test_bearer_token_adds_header():
    query = MockQuery()
    query.headers["foo"] = "bar"
    query.bearer_token("bearertoken")

    assert query.headers["foo"] == "bar"


def test_bearer_token_does_not_clobber_other_headers():
    query = MockQuery()
    query.bearer_token("bearertoken")

    assert query.headers["Authorization"] == "Bearer bearertoken"


def test_bearer_token_replaces_existing_auth_header():
    query = MockQuery()
    query.token("token")
    query.bearer_token("bearertoken")

    assert query.headers["Authorization"] == "Bearer bearertoken"


def test_token_adds_header():
    query = MockQuery()
    query.token("token")

    assert query.headers["Authorization"] == "token"


def test_token_does_not_clobber_other_headers():
    query = MockQuery()
    query.headers["foo"] = "bar"
    query.token("token")

    assert query.headers["foo"] == "bar"


def test_token_replaces_existing_auth_header():
    query = MockQuery()
    query.bearer_token("bearertoken")
    query.token("token")

    assert query.headers["Authorization"] == "token"


def test_singular_unknown_parameter():
    query = MockQuery().parameters(unknown_parameter="foo")

    assert query.params["unknown_parameter"] == "foo"


def test_plural_unknown_parameter():
    query = MockQuery().parameters(unknown_parameter=["foo", "bar"])

    assert query.params["unknown_parameter[]"] == ("foo", "bar")
