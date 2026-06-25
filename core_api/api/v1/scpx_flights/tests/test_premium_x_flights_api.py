# coding: utf-8

from fastapi.testclient import TestClient


from openapi_server.models.flights_response import FlightsResponse  # noqa: F401
from openapi_server.models.http_authentication_error import HTTPAuthenticationError  # noqa: F401
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError  # noqa: F401
from openapi_server.models.http_validation_error import HTTPValidationError  # noqa: F401


def test_premium_x_flights(client: TestClient):
    """Test case for premium_x_flights

    SC PremiumX Flights
    """
    params = [("origin", 'origin_example'),     ("destination", 'destination_example'),     ("departure_date", '2013-10-20'),     ("returned_date", '2013-10-20'),     ("search_class", ["E"]),     ("min_stops", 0),     ("max_stops", 56),     ("locale", 'en-US'),     ("travellers_count", 56)]
    headers = {
        "apikey": "special-key",
    }
    response = client.request(
        "GET",
        "/api/v1/scpx/flights/",
        headers=headers,
        params=params,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200

