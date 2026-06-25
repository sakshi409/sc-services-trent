# coding: utf-8

from fastapi.testclient import TestClient


from openapi_server.models.filter_response import FilterResponse  # noqa: F401
from openapi_server.models.http_authentication_error import HTTPAuthenticationError  # noqa: F401
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError  # noqa: F401
from openapi_server.models.http_validation_error import HTTPValidationError  # noqa: F401


def test_list_fare_intelligence_trend_summary(client: TestClient):
    """Test case for list_fare_intelligence_trend_summary

    List Fare Intelligence Filter
    """
    params = [("origin", 'origin_example'),     ("destination", 'destination_example'),     ("departure_date", '2013-10-20'),     ("returned_date", '2013-10-20'),     ("search_class", ["E"])]
    headers = {
        "apikey": "special-key",
    }
    response = client.request(
        "GET",
        "/api/v1/scfi/filter",
        headers=headers,
        params=params,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200

