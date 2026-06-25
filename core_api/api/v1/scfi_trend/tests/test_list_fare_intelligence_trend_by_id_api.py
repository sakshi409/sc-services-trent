# coding: utf-8

from fastapi.testclient import TestClient


from openapi_server.models.http_authentication_error import HTTPAuthenticationError  # noqa: F401
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError  # noqa: F401
from openapi_server.models.http_validation_error import HTTPValidationError  # noqa: F401
from openapi_server.models.trend_response import TrendResponse  # noqa: F401


def test_get_api_v1_scfi_trend_id(client: TestClient):
    """Test case for get_api_v1_scfi_trend_id

    List Fare Intelligence Trend By Id
    """

    headers = {
        "apikey": "special-key",
    }
    response = client.request(
        "GET",
        "/api/v1/scfi/trend/{id}".format(id='id_example'),
        headers=headers,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200

