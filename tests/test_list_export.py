from fastapi.testclient import TestClient
from app.main import app
from app.models.models import fields_lookup
from pathlib import Path

# iterate over every field to see if it works individually.
# iterate over every


def test_distinct_values():
    prefix: str = "/api/v1/export/distinct/restricted?"
    bad_requests: list[str] = [
        f"{prefix}environment=bs&collection=curation.records&fields=dwc:scientificName",
        f"{prefix}environment=local&collection=bs&fields=dwc:scientificName",
        f"{prefix}environment=local&collection=curation.records&fields=notreal",
    ]

    for br in bad_requests:
        with TestClient(app) as client:
            response = client.get(br)
            assert response.status_code == 400

    for col, fields in fields_lookup.items():
        for f in fields:
            r = f"{prefix}environment=local&collection={col}&fields={f}"
            response = client.get(r)
            assert response.status_code == 200

    for col, fields in fields_lookup.items():
        for f in fields:
            r = f"{prefix}environment=local&collection={col}&fields={f}&result_limit=10"
            response = client.get(r)
            assert response.status_code == 200
