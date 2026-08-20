from fastapi.testclient import TestClient
from fastapi import Response
from app.main import app
from os import environ
import pytest
from app.settings.settings import Settings


def test_configuration() -> None:
    environ["conf_uri"] = "connection fails."
    environ["timeout_s"] = "3"

    with pytest.raises(ConnectionError) as ex:
        with TestClient(app) as client:
            client
    assert str(ex.value) == "Conf mongo server disconnected."

    environ["conf_uri"] = "mongodb://conf:27017"
    with TestClient(app) as client:
        for env, setting in client.app.state.settings.items():
            assert isinstance(env, str)
            assert isinstance(setting, Settings)

        response: Response = client.patch(
            "/api/v1/submissions/unpublish/fail?environment=local"
        )
        response.status_code == 404
        response: Response = client.patch(
            "/api/v1/submissions/unpublish/fail?environment=FSAFAS"
        )
        response.status_code == 404
