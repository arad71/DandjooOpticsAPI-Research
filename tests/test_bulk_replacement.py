# from pymongo.mongo_client import MongoClient
# from pymongo.collection import Collection
# from fastapi.testclient import TestClient
# from app.main import app

# from datetime import datetime


# def test_bulk_replacement() -> None:
#     curation_client: MongoClient = MongoClient("curation", 27017)
#     records: Collection = curation_client.curation.records

#     # Test empty filter
#     data = {"filter": {}, "changes": {"dwc:scientificName": "TEST"}}
#     with TestClient(app) as test_client:
#         response = test_client.post(
#             "/api/v1/records/replace?environment=local", json=data
#         )
#     assert response.status_code == 422

#     # Test string update
#     data = {
#         "filter": {"dcterms:title": "TOREPLACE"},
#         "changes": {"dwc:scientificName": 1.0},
#     }
#     with TestClient(app) as test_client:
#         response = test_client.post(
#             "/api/v1/records/replace?environment=local", json=data
#         )
#     assert response.status_code == 422
#     results = records.find({"submission_id": "bulkReplacementTest"})
#     assert all(
#         [
#             r["versions"][-1]["fields"]["dwc:scientificName"] == "scientificNameTest"
#             for r in results
#         ]
#     )

#     data = {
#         "filter": {"dcterms:title": "TOREPLACE"},
#         "changes": {"dwc:scientificName": "TEST"},
#     }
#     with TestClient(app) as test_client:
#         response = test_client.post(
#             "/api/v1/records/replace?environment=local",
#             json=data,
#             params={"submission_id": "FAKESUBMISSIONID"},
#         )
#     assert response.status_code == 200
#     results = records.find({"submission_id": "bulkReplacementTest"})
#     assert all(
#         [
#             r["versions"][-1]["fields"]["dwc:scientificName"] == "scientificNameTest"
#             for r in results
#         ]
#     )

#     data = {
#         "filter": {"dcterms:title": "TOREPLACE"},
#         "changes": {"dwc:scientificName": "TEST"},
#     }
#     with TestClient(app) as test_client:
#         response = test_client.post(
#             "/api/v1/records/replace?environment=local",
#             json=data,
#             params={"submission_id": "bulkReplacementTest"},
#         )
#     assert response.status_code == 200
#     results = records.find({"submission_id": "bulkReplacementTest"})
#     assert all(
#         [
#             r["versions"][-1]["fields"]["dwc:scientificName"] == "TEST"
#             for r in results
#             if r["versions"][-1]["fields"]["dcterms:title"] == "TOREPLACE"
#         ]
#     )
#     assert all(
#         [
#             r["versions"][-1]["fields"]["dwc:scientificName"] == "scientificNameTest"
#             for r in results
#             if r["versions"][-1]["fields"]["dcterms:title"] != "TOREPLACE"
#         ]
#     )

#     # Test float update
#     data = {
#         "filter": {"dcterms:title": "TOREPLACE"},
#         "changes": {"dwc:decimalLatitude": "1.0"},
#     }
#     with TestClient(app) as test_client:
#         response = test_client.post(
#             "/api/v1/records/replace?environment=local", json=data
#         )
#     assert response.status_code == 422
#     results = records.find({"submission_id": "bulkReplacementTest"})
#     assert all(
#         [
#             r["versions"][-1]["fields"]["dwc:decimalLatitude"] == -29.60978
#             for r in results
#         ]
#     )

#     data = {
#         "filter": {"dcterms:title": "TOREPLACE"},
#         "changes": {"dwc:decimalLatitude": 1.0},
#     }
#     with TestClient(app) as test_client:
#         response = test_client.post(
#             "/api/v1/records/replace?environment=local", json=data
#         )
#     assert response.status_code == 200
#     results = records.find({"submission_id": "bulkReplacementTest"})
#     assert all(
#         [
#             r["versions"][-1]["fields"]["dwc:decimalLatitude"] == 1.0
#             for r in results
#             if r["versions"][-1]["fields"]["dcterms:title"] == "TOREPLACE"
#         ]
#     )
#     assert all(
#         [
#             r["versions"][-1]["fields"]["dwc:decimalLatitude"] == -29.60978
#             for r in results
#             if r["versions"][-1]["fields"]["dcterms:title"] != "TOREPLACE"
#         ]
#     )

#     # Test datetime update
#     data = {
#         "filter": {"dcterms:title": "TOREPLACE"},
#         "changes": {"dwc:eventDate": "TEST"},
#     }
#     with TestClient(app) as test_client:
#         response = test_client.post(
#             "/api/v1/records/replace?environment=local", json=data
#         )
#     assert response.status_code == 422
#     results = records.find({"submission_id": "bulkReplacementTest"})
#     assert all(
#         [
#             r["versions"][-1]["fields"]["dwc:eventDate"]
#             == datetime.strptime("2000-01-01", "%Y-%m-%d")
#             for r in results
#         ]
#     )

#     data = {
#         "filter": {"dcterms:title": "TOREPLACE"},
#         "changes": {"dwc:eventDate": "2023-01-01"},
#     }
#     with TestClient(app) as test_client:
#         response = test_client.post(
#             "/api/v1/records/replace?environment=local", json=data
#         )
#     assert response.status_code == 200
#     results = records.find({"submission_id": "bulkReplacementTest"})
#     assert all(
#         [
#             r["versions"][-1]["fields"]["dwc:eventDate"]
#             == datetime.strptime("2023-01-01", "%Y-%m-%d")
#             for r in results
#             if r["versions"][-1]["fields"]["dcterms:title"] == "TOREPLACE"
#         ]
#     )
#     assert all(
#         [
#             r["versions"][-1]["fields"]["dwc:eventDate"]
#             == datetime.strptime("2000-01-01", "%Y-%m-%d")
#             for r in results
#             if r["versions"][-1]["fields"]["dcterms:title"] != "TOREPLACE"
#         ]
#     )
