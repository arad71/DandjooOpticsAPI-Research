# from pymongo.mongo_client import MongoClient
# from pymongo.collection import Collection
# from pymongo.collection import Collection
# from fastapi.testclient import TestClient
# from fastapi.responses import Response
# from app.main import app
# from pydantic import BaseModel
# from bson.objectid import ObjectId
# from datetime import datetime
# from typing import Union


# class Taxonomy(BaseModel):
#     _id: ObjectId
#     scientific_name_id: int
#     accepted_name_author: Union[None, str]
#     accepted_name_created: Union[None, datetime]
#     accepted_name_current: Union[None, bool]
#     accepted_name_updated: Union[None, datetime]
#     accepted_name_usage: Union[str, None]
#     accepted_name_usage_id: Union[None, int]
#     accepted_name_validated: Union[None, bool]
#     canonical_name: Union[str, None]
#     canonical_name_without_rank: str
#     created: datetime
#     cross_reference_active: None
#     cross_reference_created: Union[None, datetime]
#     cross_reference_id: Union[None, int]
#     cross_reference_type: Union[None, str]
#     cross_reference_updated: Union[None, datetime]
#     is_current: bool
#     nomenclatural_code: str
#     related_names_count: Union[None, int]
#     scientific_name: str
#     scientific_name_authorship: Union[str, None]
#     taxon_rank: str
#     updated: datetime
#     validated: bool
#     conservation_code: Union[None, str]
#     class_: Union[str, None]
#     family: Union[None, str]
#     informal_groups: Union[None, list]
#     kingdom: str
#     order: Union[None, str]
#     phylum: Union[str, None]
#     vernacular_names: Union[None, list]
#     establishment_means: Union[None, str]


# def test_conservation_code_update():
#     mongo_client: MongoClient = MongoClient("curation", 27017)
#     taxonomy: Collection = mongo_client.curation.taxonomy

#     stabs_ex_01: str = "./tests/test-data/stabs_document_examples/stabs_example.xlsx"
#     stabs_ex_02: str = (
#         "./tests/test-data/stabs_document_examples/stabs_example_error.xlsx"
#     )

#     url: str = (
#         "/api/v1/taxonomy/conservation_codes?stabs_taxon_column=scient"
#         "ific_name&stabs_code_column=conservation_code&environment=local"
#     )
#     query: dict[str, str] = {"scientific_name_id": {"$in": [1, 2, 3, 4, 5, 6, 7, 8, 9]}}

#     taxo_count_before: int = taxonomy.count_documents({})
#     [Taxonomy(**x) for x in list(taxonomy.find({}))]

#     with TestClient(app) as test_client:
#         with open(stabs_ex_02, "rb") as f:
#             files: dict[str, any] = {"file": (stabs_ex_02, f)}
#             response: Response = test_client.post(url, files=files)
#             assert response.status_code == 422
#             response = response.json()
#             assert set(response["detail"].keys()) == set(["duplicates", "message"])

#         with open(stabs_ex_01, "rb") as f:
#             files: dict[str, any] = {"file": (stabs_ex_01, f)}
#             response: Response = test_client.post(url, files=files)
#             assert response.status_code == 200
#             response = response.json()
#             assert response["records_updated"] == len(response["matched"]) == 9
#             assert len(response["unmatched"]) == 1

#     taxo_count_after: int = taxonomy.count_documents({})
#     [Taxonomy(**x) for x in list(taxonomy.find({}))]
#     assert taxo_count_before == taxo_count_after
