# coding: utf-8

from fastapi.testclient import TestClient


from openapi_server.models.price_response import PriceResponse  # noqa: F401


def test_get_api_v1_scfi_price_search_id(client: TestClient):
    """Test case for get_api_v1_scfi_price_search_id

    List Fare Intelligence Prices by Id
    """

    headers = {
        "apikey": "special-key",
    }
    response = client.request(
        "GET",
        "/api/v1/scfi/price/{id}".format(id='id_example'),
        headers=headers,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200

