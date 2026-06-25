# coding: utf-8

from fastapi.testclient import TestClient


from openapi_server.models.cancellation_request import CancellationRequest  # noqa: F401
from openapi_server.models.cancellation_response import CancellationResponse  # noqa: F401
from openapi_server.models.confirm_request import ConfirmRequest  # noqa: F401
from openapi_server.models.confirm_response import ConfirmResponse  # noqa: F401


def test_post_api_v1_scpx_confirm_order_cancellation(client: TestClient):
    """Test case for post_api_v1_scpx_confirm_order_cancellation

    SC PremiumX Confirm Oder Cancellation
    """
    confirm_request = openapi_server.ConfirmRequest()

    headers = {
    }
    response = client.request(
        "POST",
        "/api/v1/scpx/confirm_order_cancellation/",
        headers=headers,
        json=confirm_request,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200


def test_post_api_v1_scpx_request_order_cancellation(client: TestClient):
    """Test case for post_api_v1_scpx_request_order_cancellation

    SC PremiumX Request Oder Cancellation
    """
    cancellation_request = openapi_server.CancellationRequest()

    headers = {
    }
    response = client.request(
        "POST",
        "/api/v1/scpx/request_order_cancellation/",
        headers=headers,
        json=cancellation_request,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200

