# coding: utf-8

from fastapi.testclient import TestClient


from openapi_server.models.http_authentication_error import HTTPAuthenticationError  # noqa: F401
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError  # noqa: F401
from openapi_server.models.http_validation_error import HTTPValidationError  # noqa: F401
from openapi_server.models.popular_destinations_response import PopularDestinationsResponse  # noqa: F401


def test_list_fare_intelligence_popular_destinations(client: TestClient):
    """Test case for list_fare_intelligence_popular_destinations

    List Fare Intelligence Popular Destinations
    """
    params = [("origin", 'origin_example'),     ("search_class", ["E"])]
    headers = {
        "apikey": "special-key",
    }
    response = client.request(
        "GET",
        "/api/v1/scfi/popular_destinations/",
        headers=headers,
        params=params,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200

