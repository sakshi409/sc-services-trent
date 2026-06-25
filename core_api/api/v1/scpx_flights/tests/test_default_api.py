# coding: utf-8

from fastapi.testclient import TestClient


from openapi_server.models.flights_response import FlightsResponse  # noqa: F401
from openapi_server.models.post_api_v1_scpx_flights_request import PostApiV1ScpxFlightsRequest  # noqa: F401


def test_post_api_v1_scpx_flights(client: TestClient):
    """Test case for post_api_v1_scpx_flights

    
    """
    post_api_v1_scpx_flights_request = openapi_server.PostApiV1ScpxFlightsRequest()

    headers = {
    }
    response = client.request(
        "POST",
        "/api/v1/scpx/flights/",
        headers=headers,
        json=post_api_v1_scpx_flights_request,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200

