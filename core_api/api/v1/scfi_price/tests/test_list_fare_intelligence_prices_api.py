# coding: utf-8

from fastapi.testclient import TestClient


from openapi_server.models.http_validation_error import HTTPValidationError  # noqa: F401
from openapi_server.models.price_response import PriceResponse  # noqa: F401


def test_list_fare_intelligence_prices(client: TestClient):
    """Test case for list_fare_intelligence_prices

    List Fare Intelligence Prices
    """
    params = [("origin", 'origin_example'),     ("destination", 'destination_example'),     ("departure_date", 'departure_date_example'),     ("return_date", 'return_date_example'),     ("search_class", 'E'),     ("aggregate", 'market'),     ("airline", ['airline_example']),     ("include_summary", False),     ("min_stops", 0),     ("max_stops", 4),     ("locale", 'en-US'),     ("page", 1),     ("size", 10),     ("model_version", 3.4)]
    headers = {
    }
    response = client.request(
        "GET",
        "/api/v1/scfi/price",
        headers=headers,
        params=params,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200

