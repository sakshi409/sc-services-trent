# coding: utf-8

from fastapi.testclient import TestClient


from openapi_server.models.all_products_response import AllProductsResponse  # noqa: F401
from openapi_server.models.http_authentication_error import HTTPAuthenticationError  # noqa: F401
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError  # noqa: F401
from openapi_server.models.http_validation_error import HTTPValidationError  # noqa: F401


def test_list_fare_intelligence_all_products(client: TestClient):
    """Test case for list_fare_intelligence_all_products

    List Fare Intelligence AllProducts
    """
    params = [("origin", 'origin_example'),     ("destination", 'destination_example'),     ("departure_date", '2013-10-20'),     ("returned_date", '2013-10-20'),     ("search_class", ["E"]),     ("aggregate", 'market'),     ("airline", ['airline_example']),     ("include_summary", False),     ("min_stops", 56),     ("max_stops", 56),     ("locale", 'en-US'),     ("page", 1),     ("size", 10),     ("model_version", 3.4)]
    headers = {
        "apikey": "special-key",
    }
    response = client.request(
        "GET",
        "/api/v1/scfi/all_products/",
        headers=headers,
        params=params,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200

