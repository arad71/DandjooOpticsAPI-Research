from fastapi.testclient import TestClient
from app.main import app
from app.models.models import fields_lookup
from pathlib import Path
from pymongo.collection import Collection
from pymongo.mongo_client import MongoClient


def test_get_submissions():
    prefix: str = "/api/v1/submissions/get_submissions?"
    br = f"{prefix}environment=bs&record_counts=true"
    with TestClient(app) as client:
        response = client.get(br)
        assert response.status_code == 400

    r1 = f"{prefix}environment=local&record_counts=false"
    r2 = f"{prefix}environment=local&record_counts=true"
    with TestClient(app) as client:
        response = client.get(r1)
        assert response.status_code == 200
        response = client.get(r2)
        assert response.status_code == 200


def test_get_submission():
    prefix: str = "/api/v1/submissions/get_submission"
    bad_requests: list[str] = [
        f"{prefix}/bogus?environment=bs&record_counts=false",
        f"{prefix}/bogus?environment=local&record_counts=true",
    ]
    for br in bad_requests:
        with TestClient(app) as client:
            response = client.get(br)
            assert response.status_code == 400

    submissions: Collection = MongoClient("curation", 27017).curation.submissions
    with TestClient(app) as client:
        for submission_id in submissions.distinct("persistent_id"):
            r1 = f"{prefix}/{submission_id}?environment=local&record_counts=false"
            response = client.get(r1)
            r2 = f"{prefix}/{submission_id}?environment=local&record_counts=true"
            response = client.get(r2)
            assert response.status_code == 200
