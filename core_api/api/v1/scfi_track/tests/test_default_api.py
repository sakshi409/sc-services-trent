# coding: utf-8

from fastapi.testclient import TestClient


from openapi_server.models.http_authentication_error import HTTPAuthenticationError  # noqa: F401
from openapi_server.models.http_too_many_requests_error import HTTPTooManyRequestsError  # noqa: F401
from openapi_server.models.http_validation_error import HTTPValidationError  # noqa: F401
from openapi_server.models.track_request import TrackRequest  # noqa: F401
from openapi_server.models.track_response import TrackResponse  # noqa: F401


def test_delete_api_v1_scfi_track_id(client: TestClient):
    """Test case for delete_api_v1_scfi_track_id

    
    """

    headers = {
    }
    response = client.request(
        "DELETE",
        "/api/v1/scfi/track/{id}".format(id='id_example'),
        headers=headers,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200


def test_post_api_v1_scfi_track(client: TestClient):
    """Test case for post_api_v1_scfi_track

    
    """
    track_request = {"model_version":5.637377,"origin":"origin","max_stops":6,"destination":"destination","include_summary":0,"locale":"locale","returned_date":"2000-01-23","min_stops":0,"size":5,"departure_date":"2000-01-23","page":1,"airline":["airline","airline"],"search_class":[null,null]}

    headers = {
        "apikey": "special-key",
    }
    response = client.request(
        "POST",
        "/api/v1/scfi/track/",
        headers=headers,
        json=track_request,
    )

    # uncomment below to assert the status code of the HTTP response
    #assert response.status_code == 200

