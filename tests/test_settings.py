from copy import deepcopy

import pytest
from pydantic import ValidationError

from app.settings.settings import Settings


LOCAL_SETTINGS = {
    "env_name": "local",
    "description": "Local development",
    "time_zone": "Australia/Perth",
    "curation": {
        "uri": "mongodb://curation:27017",
        "db": "curation",
        "records": "records",
        "submissions": "submissions",
    },
    "deleted": {
        "uri": "mongodb://curation:27017",
        "db": "deleted",
        "records": "records",
        "submissions": "submissions",
    },
    "public": {
        "uri": "mongodb://public:27017",
        "db": "public",
        "records": "records",
        "submissions": "submissions",
    },
    "taxonomy": {
        "uri": "mongodb://curation:27017",
        "db": "curation",
        "records": "taxonomy",
        "submissions": "taxonomy",
    },
    "geospatial": {
        "uri": "mongodb://conf:27017",
        "db": "conf",
        "records": "geospatial",
        "wa_boundary_name": "wa_boundary",
    },
    "auth": {
        "client_id": "local-client",
        "client_secret": "local-secret",
        "domain": "example.test",
        "audience": "example-audience",
    },
    "log": {
        "uri": "mongodb://conf:27017",
        "db": "conf",
        "records": "log",
        "submissions": "log",
    },
}


def test_auth_urn_is_optional_locally():
    settings = Settings(**LOCAL_SETTINGS)

    assert settings.auth.urn is None


def test_auth_urn_is_required_in_production():
    production_settings = deepcopy(LOCAL_SETTINGS)
    production_settings["env_name"] = "production"

    with pytest.raises(ValidationError, match="auth.urn is required in production"):
        Settings(**production_settings)
