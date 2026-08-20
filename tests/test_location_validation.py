# from pymongo.mongo_client import MongoClient
# from pymongo.collection import Collection
# from fastapi.testclient import TestClient
# from app.main import app


# def test_qc_location_check() -> None:
#     mongoclient: MongoClient = MongoClient("curation", 27017)
#     submissions: Collection = mongoclient.curation.submissions
#     records: Collection = mongoclient.curation.records
#     public: Collection = mongoclient.public.records

#     error_type = "location"
#     error_msg = "Incoming lat/long were out of bounds"

#     with TestClient(app) as client:
#         response = client.get("/api/v1/validation/location/fail?environment=local")
#         assert response.status_code == 404

#     test_cases = [
#         {
#             "submission_id": "qcLocationTestData",
#             "invalid_ids": [
#                 "qcLocationTestData0",
#                 "qcLocationTestData1",
#                 "qcLocationTestData2",
#             ],
#         }
#     ]
#     for tc in test_cases:
#         with TestClient(app) as client:
#             response = client.get(
#                 f'/api/v1/validation/location/{tc["submission_id"]}?environment=local'
#             )
#             assert response.status_code == 200
#             response = response.json()
#             assert response["num_invalid"] == len(tc["invalid_ids"])
#             assert len(response["invalid_ids"]) == len(tc["invalid_ids"])
#             for invalid_id in tc["invalid_ids"]:
#                 assert invalid_id in response["invalid_ids"]
#             qc_records = records.find({"submission_id": tc["submission_id"]})
#             qc_submissions = submissions.find_one(
#                 {"persistent_id": tc["submission_id"]}
#             )
#             assert all(
#                 [
#                     r["status"] == "ERROR"
#                     for r in qc_records
#                     if r["persistent_id"] in tc["invalid_ids"]
#                 ]
#             )
#             assert all(
#                 [
#                     r["errors"] is not None
#                     for r in qc_records
#                     if r["persistent_id"] in tc["invalid_ids"]
#                 ]
#             )
#             assert all(
#                 [
#                     error_msg in r["errors"]["detail"][error_type]["OTHER"]
#                     for r in qc_records
#                     if r["persistent_id"] in tc["invalid_ids"]
#                 ]
#             )
#             assert all(
#                 [  # unnecessary list comprehension to allow more test cases to be added
#                     r["status"] == "IN_PROGRESS"
#                     for r in qc_records
#                     if r["persistent_id"] not in tc["invalid_ids"]
#                 ]
#             )
#             # assert all([
#             #     r["errors"] is None for r in qc_records if
#             #     r["persistent_id"] not in tc["invalid_ids"]
#             # ])
#             if len(tc["invalid_ids"]) > 0:
#                 assert qc_submissions["status"] == "ERROR"
#             # TEST: non-duplicating errors
#             response = client.get(
#                 f'/api/v1/validation/location/{tc["submission_id"]}?environment=local'
#             )
#             assert response.status_code == 200
#             response = response.json()
#             qc_records_2 = records.find({"submission_id": tc["submission_id"]})
#             qc_submissions_2 = submissions.find_one(
#                 {"persistent_id": tc["submission_id"]}
#             )
#             assert (
#                 qc_submissions["curations"][-1]["errors"]["detail"]
#                 == qc_submissions_2["curations"][-1]["errors"]["detail"]
#             )
#             assert (
#                 qc_submissions["curations"][-1]["errors"]["count"]
#                 == qc_submissions_2["curations"][-1]["errors"]["count"]
#             )
#             assert all(
#                 qcr[0]["errors"]["detail"][error_type]
#                 == qcr[1]["errors"]["detail"][error_type]
#                 for qcr in zip(qc_records, qc_records_2)
#             )
