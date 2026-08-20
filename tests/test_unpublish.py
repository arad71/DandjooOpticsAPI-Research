# from pymongo.mongo_client import MongoClient
# from pymongo.collection import Collection
# from pymongo.read_concern import ReadConcern
# from pymongo.write_concern import WriteConcern
# from pymongo.read_preferences import ReadPreference
# from fastapi.testclient import TestClient
# from fastapi.responses import Response
# from app.main import app

# from datetime import datetime
# from socket import gethostname


# def test_unpublish_submission() -> None:
#     curation_client: MongoClient = MongoClient("curation", 27017)
#     public_client: MongoClient = MongoClient("public", 27017)

#     submissions: Collection = curation_client.curation.submissions
#     records: Collection = curation_client.curation.records
#     public: Collection = public_client.public.records

#     mysubmissionid: str = "2022GQHZG4fa29c8"
#     cur_sub_query: dict[str, any] = {"persistent_id": mysubmissionid}
#     persistent_ids: list[dict[str, any]] = records.distinct(
#         "persistent_id", {"submission_id": mysubmissionid, "status": "PUBLISHED"}
#     )
#     record_query: dict[str, any] = {"persistent_id": {"$in": persistent_ids}}

#     with TestClient(app) as client:
#         response: Response = client.patch(
#             "/api/v1/submissions/unpublish/fail?environment=local"
#         )
#         assert response.status_code == 404
#         response: Response = client.patch(
#             "/api/v1/submissions/unpublish/{&%}?environment=local"
#         )
#         assert response.status_code == 422

#     before: datetime = datetime.now().replace(microsecond=0)
#     myheaders: dict[str, str] = {
#         "x-first-name": "fname",
#         "x-last-name": "lname",
#         "x-email": "email",
#     }
#     myuser: str = (
#         f"{myheaders['x-first-name']} {myheaders['x-last-name']} ({myheaders['x-email']})"
#     )
#     mycomment: str = f"Unpublished via self service by {myuser}."

#     with TestClient(app) as client:
#         response: Response = client.patch(
#             url=f"/api/v1/submissions/unpublish/{mysubmissionid}?environment=local",
#             headers=myheaders,
#         )

#     assert response.status_code == 200
#     cur_submission: list[dict[str, any]] = list(submissions.find(cur_sub_query))
#     cur_record: list[dict[str, any]] = list(records.find(record_query))
#     pub_record: list[dict[str, any]] = list(public.find(record_query))

#     assert len(cur_submission) == 1
#     assert len(cur_record) == 390
#     assert len(pub_record) == 0

#     # curation records: last_updated, versions.last_updated, status
#     assert cur_record[0]["last_updated"] >= before
#     assert cur_record[0]["versions"][-1]["last_updated"] >= before
#     assert cur_record[0]["status"] == "IN_PROGRESS"

#     # check curation submissions.
#     assert cur_submission[0]["curations"][-1]["status"] == "IN_PROGRESS"
#     assert cur_submission[0]["current_curation"]["status"] == "IN_PROGRESS"
#     assert cur_submission[0]["status"] == "IN_PROGRESS"
#     assert cur_submission[0]["curations"][-1]["last_updated"] >= before
#     assert cur_submission[0]["current_curation"]["last_updated"] >= before
#     assert cur_submission[0]["last_updated"] >= before

#     # check curations submissions comments.
#     assert len(cur_submission[0]["current_curation"]["comments"]) == 7
#     assert cur_submission[0]["current_curation"]["comments"][-1]["timestamp"] >= before
#     assert cur_submission[0]["current_curation"]["comments"][-1]["commenter"] == myuser
#     assert cur_submission[0]["current_curation"]["comments"][-1]["message"] == mycomment

#     assert len(cur_submission[0]["curations"][-1]["comments"]) == 7
#     assert cur_submission[0]["curations"][-1]["comments"][-1]["timestamp"] >= before
#     assert cur_submission[0]["curations"][-1]["comments"][-1]["commenter"] == myuser
#     assert cur_submission[0]["curations"][-1]["comments"][-1]["message"] == mycomment
#     return None
