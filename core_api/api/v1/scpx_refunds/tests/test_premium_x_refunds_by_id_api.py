# coding: utf-8

from fastapi.testclient import TestClient


from openapi_server.models.confirm_request import ConfirmRequest  # noqa: F401
from openapi_server.models.confirm_response import ConfirmResponse  # noqa: F401


def test_post_api_v1_scpx_refunds_id(client: TestClient):
    """Test case for post_api_v1_scpx_refunds_id

    SC PremiumX Confirm Oder Cancellation
    """
    confirm_request = openapi_server.ConfirmRequest()

    headers = {
    }
    response = client.request(
        "POST",
        "/api/v1/scpx/refunds/{id}".format(id='id_example'),
        headers=headers,
        json=confirm_request,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200

