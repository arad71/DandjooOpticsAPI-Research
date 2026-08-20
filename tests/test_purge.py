from pymongo.mongo_client import MongoClient
from pymongo.collection import Collection
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern
from pymongo.read_preferences import ReadPreference
from fastapi.testclient import TestClient
from fastapi.responses import Response
from app.main import app

from datetime import datetime


def test_purge_submission() -> None:
    curation_client: MongoClient = MongoClient("curation", 27017)
    submissions: Collection = curation_client.curation.submissions
    delsubmissions: Collection = curation_client.deleted.submissions
    records: Collection = curation_client.curation.records
    delrecords: Collection = curation_client.deleted.records

    mysubmissionid: str = "purge01"
    cur_sub_query: dict[str, any] = {"persistent_id": mysubmissionid}
    cur_rec_query: dict[str, any] = {"submission_id": mysubmissionid}

    before_sub_count: int = submissions.count_documents(cur_sub_query)
    before_rec_count: int = records.count_documents(cur_rec_query)

    with TestClient(app) as client:
        myheaders: dict[str, str] = {
            "x-first-name": "fname",
            "x-last-name": "lname",
            "x-email": "email",
        }
        response: Response = client.delete(
            "/api/v1/submissions/purge/fdagd?environment=local"
        )
        assert response.status_code == 404
        response: Response = client.delete(
            "/api/v1/submissions/purge/{fsafgads..=}?environment=local"
        )
        assert response.status_code == 422
        response: Response = client.delete(
            f"/api/v1/submissions/purge/{mysubmissionid}?environment=local",
            headers=myheaders,
        )
        assert response.status_code == 200

    after_sub_count: int = delsubmissions.count_documents(cur_sub_query)
    after_rec_count: int = delrecords.count_documents(cur_rec_query)

    assert before_rec_count == after_rec_count
    assert before_sub_count == after_sub_count
