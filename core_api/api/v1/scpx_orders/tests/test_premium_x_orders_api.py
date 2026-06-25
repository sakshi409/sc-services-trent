# coding: utf-8

from fastapi.testclient import TestClient




def test_post_api_v1_scpx_orders(client: TestClient):
    """Test case for post_api_v1_scpx_orders

    
    """
    body = 'body_example'

    headers = {
    }
    response = client.request(
        "POST",
        "/api/v1/scpx/orders/",
        headers=headers,
        json=body,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200

