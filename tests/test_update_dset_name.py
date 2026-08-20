# from pymongo.mongo_client import MongoClient
# from pymongo.collection import Collection
# from fastapi.testclient import TestClient
# from app.main import app
# from fastapi.responses import Response
# from datetime import datetime
# from typing import Union
# from deepdiff import DeepDiff
# from time import sleep


# def test_update_dset_name() -> None:
#     submissions: Collection = MongoClient("curation", 27017).curation.submissions
#     pubrec: Collection = MongoClient("public", 27017).public.records
#     dsets: list[str] = submissions.distinct(key="metadata.dataset")
#     org_subs: list[dict[str, any]] = {}
#     new_subs: list[dict[str, any]] = {}
#     before: datetime = datetime.now()
#     replacement_name: str = "some value"

#     cursubs: dict[str, any] = list(submissions.find({}))

#     for submission in cursubs:
#         submission_id: str = submission["persistent_id"]
#         org_subs[submission_id] = submission

#     sleep(1)

#     for mydset in dsets:
#         with TestClient(app) as client:
#             response: Response = client.patch(
#                 f"api/v1/dataset/dcterms_title/{mydset}?find_dset={mydset}&rplc_dset={replacement_name}&environment=local"
#             )
#             assert response.status_code == 200

#     cursubs: dict[str, any] = list(submissions.find({}))
#     for submission in cursubs:
#         submission_id: str = submission["persistent_id"]
#         new_subs[submission_id] = submission

#     for submission in cursubs:
#         submission_id: str = submission["persistent_id"]
#         a = org_subs[submission_id]
#         b = new_subs[submission_id]
#         difference = DeepDiff(a, b)

#         assert set(difference.keys()) == set(["iterable_item_added", "values_changed"])
#         curation_index: int = len(submission["curations"]) - 1
#         comments_index: int = (
#             len(submission["curations"][curation_index]["comments"]) - 1
#         )

#         iikey_a: str = (
#             f"root['curations'][{curation_index}]['comments'][{comments_index}]"
#         )
#         iikey_b: str = f"root['current_curation']['comments'][{comments_index}]"
#         assert set(difference["iterable_item_added"].keys()) == set([iikey_a, iikey_b])
#         assert (
#             difference["iterable_item_added"][iikey_a]
#             == difference["iterable_item_added"][iikey_b]
#         )
#         assert (
#             difference["iterable_item_added"][iikey_a]["commenter"]
#             == "None None (None)"
#         )
#         assert (
#             difference["iterable_item_added"][iikey_a]["message"]
#             == "Dataset name updated."
#         )
#         # assert difference['iterable_item_added'][iikey_a]['timestamp'] > before

#         vckey_a: str = f"root['curations'][{curation_index}]['last_updated']"
#         vckey_b: str = f"root['curations'][{curation_index}]['metadata']['dataset']"
#         vckey_c: str = f"root['current_curation']['last_updated']"
#         vckey_d: str = f"root['current_curation']['metadata']['dataset']"
#         vckey_e: str = f"root['last_updated']"
#         vckey_f: str = f"root['metadata']['dataset']"

#         try:
#             assert set([vckey_a, vckey_b, vckey_c, vckey_d, vckey_e, vckey_f]) == set(
#                 difference["values_changed"].keys()
#             )
#         except:
#             raise Exception(
#                 str(f"{difference} \n {b}"),
#             )

#         assert (
#             difference["values_changed"][vckey_a]["new_value"]
#             > difference["values_changed"][vckey_a]["old_value"]
#         )
#         assert difference["values_changed"][vckey_b]["new_value"] == replacement_name
#         assert (
#             difference["values_changed"][vckey_c]["new_value"]
#             > difference["values_changed"][vckey_c]["old_value"]
#         )
#         assert difference["values_changed"][vckey_d]["new_value"] == replacement_name
#         assert (
#             difference["values_changed"][vckey_e]["new_value"]
#             > difference["values_changed"][vckey_e]["old_value"]
#         )
#         assert difference["values_changed"][vckey_f]["new_value"] == replacement_name

#     out = pubrec.distinct(key="dcterms_title")
#     assert len(out) == 1
#     assert out[0] == replacement_name
