# coding: utf-8

from fastapi.testclient import TestClient


from openapi_server.models.http_authentication_error import HTTPAuthenticationError  # noqa: F401
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError  # noqa: F401
from openapi_server.models.http_validation_error import HTTPValidationError  # noqa: F401
from openapi_server.models.trend_availability_response import TrendAvailabilityResponse  # noqa: F401


def test_list_fare_intelligence_trend_availability(client: TestClient):
    """Test case for list_fare_intelligence_trend_availability

    List Fare Intelligence Trend Availability
    """
    params = [("origin", 'origin_example'),     ("destination", 'destination_example'),     ("departure_date", '2013-10-20'),     ("returned_date", '2013-10-20'),     ("search_class", ["E"]),     ("aggregate", 'market'),     ("airline", ['airline_example']),     ("include_summary", False),     ("min_stops", 56),     ("max_stops", 56),     ("locale", 'en-US'),     ("page", 1),     ("size", 50),     ("model_version", 3.4),     ("re_calculate", False)]
    headers = {
        "apikey": "special-key",
    }
    response = client.request(
        "GET",
        "/api/v1/scfi/trend/availability/",
        headers=headers,
        params=params,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200

