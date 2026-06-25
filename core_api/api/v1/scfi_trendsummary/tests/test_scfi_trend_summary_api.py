# coding: utf-8

from fastapi.testclient import TestClient


from openapi_server.models.aggregate_level_enum import AggregateLevelEnum  # noqa: F401
from openapi_server.models.search_class_enum import SearchClassEnum  # noqa: F401
from openapi_server.models.trend_summary_response import TrendSummaryResponse  # noqa: F401


def test_infare_trend_summary_api_v1_scfi_summary_get(client: TestClient):
    """Test case for infare_trend_summary_api_v1_scfi_summary_get

    Infare Trend Summary
    """
    params = [("origin", 'use JFK for John F. Kennedy International Airport'),     ("destination", 'use JFK for John F. Kennedy International Airport'),     ("departure_date", '1990-12-31'),     ("return_date", '1990-12-31'),     ("search_class", ["E"]),     ("agg_level", 'market'),     ("airline", ['[\"UA\"]']),     ("include_summary", False),     ("min_stops", 56),     ("max_stops", 56),     ("locale", 'en-US'),     ("page", 1),     ("size", 50)]
    headers = {
    }
    response = client.request(
        "GET",
        "/api/v1/scfi/summary/",
        headers=headers,
        params=params,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200

