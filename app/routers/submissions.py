from fastapi import APIRouter, Depends
from pymongo.collection import Collection
from pymongo.mongo_client import MongoClient
from pymongo.results import UpdateResult
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern
from pymongo.read_preferences import ReadPreference
from typing import Annotated, Union
from fastapi import FastAPI, HTTPException, Request, UploadFile, Query
from typing import Optional
from datetime import datetime
from enum import Enum
from contextlib import asynccontextmanager
import pandas as pd
from pathlib import Path
from shapely import MultiPolygon
from geopandas import read_file, GeoDataFrame
from ..functions import *
from ..settings.settings import *
from ..models.models import *
from ..errors import *
from ..main import environs, app

router = APIRouter()


# @router.patch(
#     path="/api/v1/submissions/unpublish/{submission_id}",
#     status_code=200,
#     response_model=UpdtResult,
# )
# async def unpublish_full_submission(
#     submission_id: str,
#     request: Request,
#     environment: Annotated[str, Query(enum=environs)],
# ) -> UpdtResult:
#     """Unpublish submission in curation.

#     Args:
#         submission_id (str): submission to be updated.

#     Raises:
#         HTTPException: 422, invalid submission.
#         HTTPException: 404, submission not found.
#         HTTPException: 404, mongo server not found.
#         HTTPException: 422, inconsistent state.

#     Returns:
#         UpdtResult: a json of the form: {curation_submissions_modified: int, curation_records_modified: int, public_records_deleted: int, public_records_modified: int}
#     """
#     check_env(environment, list(app.state.settings.keys()))

#     settings: Settings = app.state.settings[environment]

#     curation_client: MongoClient = MongoClient(host=settings.curation.uri)
#     public_client: MongoClient = MongoClient(host=settings.public.uri)
#     submissions: Collection = curation_client[settings.curation.db][
#         settings.curation.submissions
#     ]
#     records: Collection = curation_client[settings.curation.db][
#         settings.curation.records
#     ]
#     pubrec: Collection = public_client[settings.public.db][settings.public.records]
#     taxonomy: Collection = curation_client[settings.taxonomy.db][
#         settings.taxonomy.records
#     ]

#     first_name: str = request.headers.get("x-first-name")
#     last_name: str = request.headers.get("x-last-name")
#     email: str = request.headers.get("x-email")
#     myuser: str = f"{first_name} {last_name} ({email})"

#     if not submission_id.isalnum():
#         message: str = f"submission_id ({submission_id}) invalid."
#         raise HTTPException(status_code=422, detail=message)
#     else:
#         cur_sub_query: dict[str, str] = {
#             "persistent_id": submission_id,
#             "status": "PUBLISHED",
#         }
#         cur_rec_query: dict[str, str] = {
#             "submission_id": submission_id,
#             "status": "PUBLISHED",
#         }
#         cur_rec_ids: list[str] = list(records.distinct("persistent_id", cur_rec_query))

#         pub_rec_query: dict[str, str] = {"persistent_id": {"$in": cur_rec_ids}}

#         pub_rec_count: int = pubrec.count_documents(pub_rec_query)
#         cur_sub_count: int = submissions.count_documents(cur_sub_query)
#         cur_rec_count: int = len(cur_rec_ids)

#         if 0 == cur_sub_count == cur_rec_count == pub_rec_count:
#             message: str = f"published submission ({submission_id}) not found."
#             raise HTTPException(status_code=404, detail=message)

#         elif not ((cur_sub_count == 1) and (cur_rec_count == pub_rec_count > 0)):
#             message: str = (
#                 f"inconsistent state:"
#                 f" ({cur_sub_count}) curation submissions;"
#                 f" ({cur_rec_count}) curation records;"
#                 f" ({pub_rec_count}) public records."
#             )
#             raise HTTPException(status_code=422, detail=message)

#         else:
#             cur_sub_s_count: int = 0
#             cur_rec_s_count: int = 0
#             pub_rec_d_count: int = 0

#             with curation_client.start_session() as session:
#                 myrecords: Collection = session.client[settings.curation.db][
#                     settings.curation.records
#                 ]
#                 mysubmissions: Collection = session.client[settings.curation.db][
#                     settings.curation.submissions
#                 ]

#                 with session.start_transaction(
#                     read_concern=ReadConcern("snapshot"),
#                     write_concern=WriteConcern(w="majority"),
#                     read_preference=ReadPreference.PRIMARY,
#                 ):
#                     cur_submission: dict[str, any] = mysubmissions.find_one(
#                         cur_sub_query
#                     )
#                     cur_sub_index: int = max(len(cur_submission["curations"]) - 1, 0)
#                     now: datetime = datetime.now().replace(microsecond=0)
#                     comment: str = f"Unpublished via self service by {myuser}."

#                     cur_sub_s_count: int = submission_status(
#                         persistent_id=submission_id,
#                         curation_index=cur_sub_index,
#                         submissions=mysubmissions,
#                         status="IN_PROGRESS",
#                         time=now,
#                         session=session,
#                     )

#                     cur_sub_c_count: int = submission_comment(
#                         persistent_id=submission_id,
#                         curation_index=cur_sub_index,
#                         submissions=mysubmissions,
#                         message=comment,
#                         user=myuser,
#                         time=now,
#                         session=session,
#                     )

#                     cur_rec_s_count: int = records_status(
#                         persistent_ids=cur_rec_ids,
#                         status="IN_PROGRESS",
#                         time=now,
#                         curation=myrecords,
#                         session=session,
#                     )
#                     session.commit_transaction()

#             with public_client.start_session() as session:
#                 mypubrec: Collection = session.client[settings.public.db][
#                     settings.public.records
#                 ]

#                 with session.start_transaction(
#                     read_concern=ReadConcern("snapshot"),
#                     write_concern=WriteConcern(w="majority"),
#                     read_preference=ReadPreference.PRIMARY,
#                 ):
#                     pub_rec_d_count: int = mypubrec.delete_many(
#                         filter={"persistent_id": {"$in": cur_rec_ids}}, session=session
#                     ).deleted_count
#                     session.commit_transaction()

#             return UpdtResult(
#                 curation_submissions_modified=cur_sub_s_count,
#                 curation_records_modified=cur_rec_s_count,
#                 public_records_deleted=pub_rec_d_count,
#                 public_records_modified=0,
#             )


@router.delete(
    path="/api/v1/submissions/purge/{submission_id}",
    status_code=200,
    response_model=PurgeResult,
)
async def purge_submission(
    request: Request,
    submission_id: str,
    environment: Annotated[str, Query(enum=environs)],
) -> PurgeResult:
    """Delete a submission and associated records from curation.

    Args:
        request (Request): used for headers.
        submission_id (str): submission to be deleted.

    Raises:
        HTTPException: 422 Invalid submission.
        HTTPException: 404 Mongo server not found.
        HTTPException: 404 Mongo server not found.
        HTTPException: 422 Unable to delete published submission.
        HTTPException: 422 Contains public records.

    Returns:
        PurgeResult: outcome of operation.
    """

    first_name: str = request.headers.get("x-first-name")
    last_name: str = request.headers.get("x-last-name")
    email: str = request.headers.get("x-email")
    myuser: str = f"{first_name} {last_name} ({email})"

    check_env(environment, list(app.state.settings.keys()))

    settings: Settings = app.state.settings[environment]

    curation_client: MongoClient = MongoClient(host=settings.curation.uri)
    public_client: MongoClient = MongoClient(host=settings.public.uri)
    submissions: Collection = curation_client[settings.curation.db][
        settings.curation.submissions
    ]
    records: Collection = curation_client[settings.curation.db][
        settings.curation.records
    ]
    pubrec: Collection = public_client[settings.public.db][settings.public.records]
    taxonomy: Collection = curation_client[settings.taxonomy.db][
        settings.taxonomy.records
    ]

    if not submission_id.isalnum():
        message: str = f"submission_id ({submission_id}) invalid."
        raise HTTPException(status_code=422, detail=message)

    elif not check_connection(settings.curation.uri):
        message: str = f"curation mongo server not found."
        raise HTTPException(status_code=404, detail=message)

    elif not check_connection(settings.public.uri):
        message: str = f"public mongo server not found."
        raise HTTPException(status_code=404, detail=message)

    else:
        cur_sub_query: dict[str, str] = {"persistent_id": submission_id}
        cur_rec_query: dict[str, str] = {"submission_id": submission_id}
        sub_status: list[str] = submissions.distinct("status", cur_sub_query)
        cur_records: list[dict[str, str]] = list(
            records.find(cur_rec_query, {"status": 1, "persistent_id": 1})
        )
        rec_status: set[str] = set([x["status"] for x in cur_records])
        rec_ids: set[str] = [x["persistent_id"] for x in cur_records]
        public_records: int = pubrec.count_documents(
            {"persistent_id": {"$in": rec_ids}}
        )

        cur_sub_d_count: int = 0
        cur_rec_d_count: int = 0

        if 0 == len(sub_status) == len(cur_records):
            message: str = f"Submission ({submission_id}) not found."
            raise HTTPException(status_code=404, detail=message)

        elif (len(cur_records) == 0) or (len(sub_status) == 0):
            message: str = (
                f"inconsistent state:"
                f" ({len(sub_status)}) curation submissions;"
                f" ({len(cur_records)}) curation records;"
            )
            raise HTTPException(status_code=422, detail=message)

        elif "PUBLISHED" in sub_status:
            message: str = (
                f"Cannot delete submission with published status: ({submission_id})."
            )
            raise HTTPException(status_code=422, detail=message)

        elif "PUBLISHED" in rec_status or public_records > 0:
            message: str = (
                f"Submission: ({submission_id}) contains ({len(rec_ids)}) published records and ({public_records}) public records."
            )
            raise HTTPException(status_code=422, detail=message)

        else:
            # delete from curation, insert into deleted.
            with curation_client.start_session() as session:
                mycurrec: Collection = session.client[settings.curation.db][
                    settings.curation.records
                ]
                mycursub: Collection = session.client[settings.curation.db][
                    settings.curation.submissions
                ]
                mydelrec: Collection = session.client[settings.deleted.db][
                    settings.deleted.records
                ]
                mydelsub: Collection = session.client[settings.deleted.db][
                    settings.deleted.submissions
                ]

                with session.start_transaction(
                    read_concern=ReadConcern("snapshot"),
                    write_concern=WriteConcern(w="majority"),
                    read_preference=ReadPreference.PRIMARY,
                ):
                    now: datetime = datetime.now().replace(microsecond=0)
                    sub = mycursub.find_one(cur_sub_query)
                    sub["deleted"] = now
                    sub["deleted_by"] = myuser

                    rec = list(mycurrec.find(cur_rec_query))
                    for x in rec:
                        x["deleted"] = now
                        x["deleted_by"] = myuser

                    res1 = mydelsub.insert_one(sub, session=session).acknowledged
                    res2 = mydelrec.insert_many(rec, session=session).acknowledged
                    if res1 and res2:
                        cur_sub_d_count: int = mycursub.delete_many(
                            filter=cur_sub_query, session=session
                        ).deleted_count
                        cur_rec_d_count: int = mycurrec.delete_many(
                            filter=cur_rec_query, session=session
                        ).deleted_count
                    session.commit_transaction()

            message = f"Submission ({submission_id}) deleted successfully."
            return PurgeResult(message=message, records_deleted=cur_rec_d_count)


# @router.patch(
#     path="/api/v1/dataset/dcterms_title/{dcterms_title}",
#     status_code=200,
#     response_model=UpdtResult,
# )
# async def replace_dset_name(
#     find_dset: str,
#     rplc_dset: str,
#     environment: Annotated[str, Query(enum=environs)],
#     request: Request,
# ) -> UpdtResult:
#     """Replace one dataset name with another. Will update both curation and public collections.

#     Args:
#         find_dset (str): the dataset name to replace.
#         rplc_dset (str): the replacement dataset name.
#         environment (str): the environment to run on, examples: dev, hotfix, prod or staging.

#     Raises:
#         HTTPException: Bad request 400

#     Returns:
#         UpdtResult: a json of the form: {curation_submissions_modified: int, curation_records_modified: int, public_records_deleted: int, public_records_modified: int}
#     """
#     first_name: str = request.headers.get("x-first-name")
#     last_name: str = request.headers.get("x-last-name")
#     email: str = request.headers.get("x-email")
#     myuser: str = f"{first_name} {last_name} ({email})"

#     check_env(environment, list(app.state.settings.keys()))

#     settings: Settings = app.state.settings[environment]

#     curation_client: MongoClient = MongoClient(host=settings.curation.uri)
#     public_client: MongoClient = MongoClient(host=settings.public.uri)

#     if not find_dset.replace("-", "").replace(" ", "").replace(",", "").isalnum():
#         message: str = f"find_dset ({find_dset}) invalid."
#         raise HTTPException(status_code=400, detail=message)
#     if not rplc_dset.replace("-", "").replace(" ", "").replace(",", "").isalnum():
#         message: str = f"rplc_dset ({rplc_dset}) invalid."
#         raise HTTPException(status_code=400, detail=message)
#     if not check_connection(settings.curation.uri):
#         message: str = f"curation mongo server not found."
#         raise HTTPException(status_code=400, detail=message)
#     if not check_connection(settings.public.uri):
#         message: str = f"public mongo server not found."
#         raise HTTPException(status_code=400, detail=message)

#     # start two transactions
#     with public_client.start_session() as pub_session:
#         with pub_session.start_transaction(
#             read_concern=ReadConcern("snapshot"),
#             write_concern=WriteConcern(w="majority"),
#             read_preference=ReadPreference.PRIMARY,
#         ):
#             with curation_client.start_session() as cur_session:
#                 with cur_session.start_transaction(
#                     read_concern=ReadConcern("snapshot"),
#                     write_concern=WriteConcern(w="majority"),
#                     read_preference=ReadPreference.PRIMARY,
#                 ):
#                     # specify collections
#                     pubrec: Collection = pub_session.client[settings.public.db][
#                         settings.public.records
#                     ]
#                     cursub: Collection = cur_session.client[settings.curation.db][
#                         settings.curation.submissions
#                     ]
#                     cursubs: list[dict[str, any]] = list(
#                         cursub.find(
#                             {"metadata.dataset": find_dset}, session=cur_session
#                         )
#                     )

#                     pub_cur_ids: list[str] = [
#                         x["persistent_id"]
#                         for x in cursubs
#                         if x["status"] == "PUBLISHED"
#                     ]
#                     non_cur_ids: list[str] = [
#                         x["persistent_id"]
#                         for x in cursubs
#                         if x["status"] != "PUBLISHED"
#                     ]
#                     pubrecs: list[dict[str, any]] = list(
#                         pubrec.find(
#                             {"submission_id": {"$in": pub_cur_ids}}, session=pub_session
#                         )
#                     )
#                     pub_pub_ids: list[str] = [x["submission_id"] for x in pubrecs]

#                     # make sure there is consistent state between the collections, raise http error if not.
#                     pub_dfa: set[str] = set(pub_pub_ids).difference(pub_cur_ids)
#                     pub_dfb: set[str] = set(pub_cur_ids).difference(pub_pub_ids)
#                     non_int: set[str] = set(pub_pub_ids).intersection(non_cur_ids)

#                     messages: dict[int, str] = {}
#                     if len(pub_dfa) > 0:
#                         messages[0] = (
#                             f"Dataset:({find_dset}) in inconsistent state, the following PUBLISHED curation submisssions are not in public:({pub_dfa})."
#                         )
#                     if len(pub_dfb) > 0:
#                         messages[1] = (
#                             f"Dataset:({find_dset}) in inconsistent state, the following PUBLISHED public submisssions are not in curation:({pub_dfb})."
#                         )
#                     if len(non_int) > 0:
#                         messages[2] = (
#                             f"Dataset:({find_dset}) in inconsistent state, the following non-published curation submisssions are found in public:({non_int})."
#                         )
#                     if len(cursubs) == 0:
#                         messages[3] = f"No dataset with name:({find_dset}) were found."
#                     if len(messages) > 0:
#                         pub_session.abort_transaction()
#                         cur_session.abort_transaction()
#                         raise HTTPException(status_code=400, detail=messages)

#                     updt_time: datetime = datetime.now().replace(microsecond=0)
#                     # update dcterms + time on public collection
#                     pub_update = pubrec.update_many(
#                         filter={"dcterms_title": find_dset},
#                         update={
#                             "$set": {
#                                 "dcterms_title": rplc_dset,
#                                 "last_updated": datetime.strftime(
#                                     updt_time, r"%Y-%m-%dT%H:%M:%S.%f"
#                                 ),
#                             }
#                         },
#                         session=pub_session,
#                     )
#                     # update curation by replacement.
#                     comment: dict[str, Union[str, datetime]] = {
#                         "timestamp": updt_time,
#                         "commenter": myuser,
#                         "message": "Dataset name updated.",
#                     }

#                     for submission in cursubs:
#                         submission["metadata"]["dataset"] = rplc_dset
#                         submission["current_curation"]["metadata"][
#                             "dataset"
#                         ] = rplc_dset
#                         submission["curations"][-1]["metadata"]["dataset"] = rplc_dset
#                         submission["last_updated"] = updt_time
#                         submission["current_curation"]["last_updated"] = updt_time
#                         submission["curations"][-1]["last_updated"] = updt_time
#                         submission["curations"][-1]["comments"].append(comment)
#                         submission["current_curation"]["comments"].append(comment)

#                     r1 = cursub.delete_many(
#                         {"persistent_id": {"$in": pub_cur_ids + non_cur_ids}},
#                         session=cur_session,
#                     ).deleted_count
#                     r2 = len(
#                         cursub.insert_many(cursubs, session=cur_session).inserted_ids
#                     )

#                     if not r1 == r2:
#                         pub_session.abort_transaction()
#                         cur_session.abort_transaction()
#                         raise HTTPException(
#                             status_code=400,
#                             detail=f"unequal inserts ({r2}) and deletes ({r1}) in curation.",
#                         )

#                     pub_session.commit_transaction()
#                     cur_session.commit_transaction()

#     return UpdtResult(
#         curation_submissions_modified=r1,
#         curation_records_modified=0,
#         public_records_deleted=0,
#         public_records_modified=pub_update.modified_count,
#     )


# @router.get(
#     path="/api/v1/validation/location/{submission_id}",
#     status_code=200,
#     response_model=ValidationResult,
# )
# async def qc_location_check(
#     submission_id: str,
#     environment: Annotated[str, Query(enum=environs)],
# ) -> ValidationResult:
#     """Checks validity of location data of records in submission_id submission.
#     Updates MongoDB submissions collection's error fields appropriately.

#     Args:
#         submission_id (str): ID of submission to check.

#     Raises:
#         HTTPException: 422, invalid submission.
#         HTTPException: 404, submission not found.

#     Returns:
#         ValidationResult: Dictionary flagging results of QC checks.
#     """
#     check_env(environment, list(app.state.settings.keys()))

#     settings: Settings = app.state.settings[environment]
#     curation_client: MongoClient = MongoClient(host=settings.curation.uri)
#     public_client: MongoClient = MongoClient(host=settings.public.uri)
#     submissions: Collection = curation_client[settings.curation.db][
#         settings.curation.submissions
#     ]
#     records: Collection = curation_client[settings.curation.db][
#         settings.curation.records
#     ]
#     pubrec: Collection = public_client[settings.public.db][settings.public.records]
#     taxonomy: Collection = curation_client[settings.taxonomy.db][
#         settings.taxonomy.records
#     ]

#     geospatial_collection: Collection = MongoClient(host=settings.geospatial.uri)[
#         settings.geospatial.db
#     ][settings.geospatial.records]
#     WA_extents = geospatial_collection.find_one(
#         {"geo_name": settings.geospatial.wa_boundary_name}
#     )

#     WA_extents: GeoDataFrame = GeoDataFrame.from_features(
#         WA_extents["content"]["features"]
#     )
#     WA_boundary: MultiPolygon = WA_extents.dissolve()["geometry"].to_list()[0]

#     if not submission_id.isalnum():
#         message: str = f"submission_id ({submission_id}) invalid."
#         raise HTTPException(status_code=422, detail=message)
#     if records.count_documents({"submission_id": submission_id}) == 0:
#         message: str = f"submission ({submission_id}) not found."
#         raise HTTPException(status_code=404, detail=message)
#     submission_current = submissions.find_one({"persistent_id": submission_id})
#     submission_records = records.find(
#         {
#             "submission_id": submission_id,
#             "status": {"$in": ["ARCHIVED", "ERROR", "IN_PROGRESS"]},
#         }
#     )
#     error_type = "location"
#     error_msg = "Incoming lat/long were out of bounds"
#     current_datetime = datetime.now().replace(microsecond=0)
#     invalid_ids = []
#     prev_error = {}
#     # Check for invalid
#     for candidate in submission_records:
#         latitude = candidate["versions"][-1]["fields"]["dwc:decimalLatitude"]
#         longitude = candidate["versions"][-1]["fields"]["dwc:decimalLongitude"]
#         in_domain = location_domain(longitude, latitude, WA_boundary, False)
#         if not in_domain:
#             invalid_ids.append(candidate["persistent_id"])
#             if candidate["errors"] is None:
#                 prev_error[candidate["persistent_id"]] = "none"
#             elif "detail" in candidate["errors"]:
#                 if "location" in candidate["errors"]["detail"]:
#                     if "OTHER" in candidate["errors"]["detail"]["location"]:
#                         if (
#                             error_msg
#                             in candidate["errors"]["detail"]["location"]["OTHER"]
#                         ):
#                             prev_error[candidate["persistent_id"]] = "qc message"
#                         else:
#                             prev_error[candidate["persistent_id"]] = "qc no message"
#                     else:
#                         prev_error[candidate["persistent_id"]] = "no qc"
#                 else:
#                     prev_error[candidate["persistent_id"]] = "no qc"
#             else:
#                 prev_error[candidate["persistent_id"]] = "no qc"
#     if not invalid_ids:  # None found?
#         return ValidationResult(num_invalid=0, invalid_ids=[])
#     # Update submissions
#     errors = submission_current["curations"][-1]["errors"]
#     submission_current["status"] = "IN_PROGRESS"
#     # Add error to submissions collection:
#     if errors is None:
#         submission_current["curations"][-1]["errors"] = {
#             "last_updated": current_datetime,
#             "detail": {error_type: {"QC": invalid_ids}},
#             "count": len(invalid_ids),
#         }
#     elif error_type not in errors["detail"]:
#         # No location errors found yet
#         submission_current["curations"][-1]["errors"]["detail"][error_type] = {
#             "QC": invalid_ids
#         }
#         submission_current["curations"][-1]["errors"]["last_updated"] = current_datetime
#         submission_current["curations"][-1]["errors"]["count"] += len(invalid_ids)
#     else:
#         # These location error not found yet
#         set_in_db = set(
#             submission_current["curations"][-1]["errors"]["detail"][error_type]["QC"]
#         )
#         union = list(set(invalid_ids).union(set_in_db))
#         diff = list(set(invalid_ids).difference(set_in_db))
#         submission_current["curations"][-1]["errors"]["detail"][error_type][
#             "QC"
#         ] = union
#         submission_current["curations"][-1]["errors"]["last_updated"] = current_datetime
#         submission_current["curations"][-1]["errors"]["count"] += len(diff)
#     # Update Mongo
#     with curation_client.start_session() as session:
#         client_records = session.client[settings.curation.db][settings.curation.records]
#         client_submissions = session.client[settings.curation.db][
#             settings.curation.submissions
#         ]
#         with session.start_transaction(
#             read_concern=ReadConcern("snapshot"),
#             write_concern=WriteConcern(w="majority"),
#             read_preference=ReadPreference.PRIMARY,
#         ):
#             # update where no errors
#             client_records.update_many(
#                 {
#                     "persistent_id": {
#                         "$in": [e for e in invalid_ids if prev_error[e] == "none"]
#                     }
#                 },
#                 {
#                     "$set": {
#                         "status": "ERROR",
#                         "errors": {
#                             "last_updated": current_datetime,
#                             "detail": {error_type: {"OTHER": [error_msg]}},
#                             "count": 1,
#                         },
#                     }
#                 },
#             )
#             # update where previous errors
#             client_records.update_many(
#                 {
#                     "persistent_id": {
#                         "$in": [e for e in invalid_ids if prev_error[e] == "no qc"]
#                     }
#                 },
#                 {
#                     "$set": {
#                         "status": "ERROR",
#                         "errors.last_updated": current_datetime,
#                         f"errors.detail.{error_type}": {
#                             "OTHER": ["Incoming lat/long were out of bounds"]
#                         },
#                     },
#                     "$inc": {"errors.count": 1},
#                 },
#             )
#             # update where previous errors location errors (with out of bounds)
#             client_records.update_many(
#                 {
#                     "persistent_id": {
#                         "$in": [e for e in invalid_ids if prev_error[e] == "qc message"]
#                     }
#                 },
#                 {"$set": {"status": "ERROR", "errors.last_updated": current_datetime}},
#             )
#             # update where previous errors location errors (no out of bounds)
#             client_records.update_many(
#                 {
#                     "persistent_id": {
#                         "$in": [
#                             e for e in invalid_ids if prev_error[e] == "qc no message"
#                         ]
#                     }
#                 },
#                 {
#                     "$set": {
#                         "status": "ERROR",
#                         "errors.last_updated": current_datetime,
#                     },
#                     "$push": {f"errors.detail.{error_type}.OTHER": error_msg},
#                     "$inc": {"errors.count": 1},
#                 },
#             )
#             submission_current["curations"][-1]["errors"] = {
#                 "last_updated": current_datetime,
#                 "detail": {error_type: {"QC": invalid_ids}},
#                 "count": 1,
#             }
#             submission_current["status"] = "ERROR"
#             client_submissions.update_one(
#                 {"persistent_id": submission_id},
#                 {
#                     "$set": {"status": "ERROR"},
#                     "$push": {"curations": submission_current["curations"][-1]},
#                 },
#             )
#             session.commit_transaction()
#     return ValidationResult(num_invalid=len(invalid_ids), invalid_ids=invalid_ids)


@router.get(
    path="/api/v1/submissions/get_submission/{submission_id}",
    status_code=200,
    response_model=Submission,
)
async def get_submission(
    submission_id: str,
    environment: Annotated[str, Query(enum=environs)],
    record_counts: bool = False,
) -> Submission:
    """Get pertinent information about a submission.

    Args:
        submission_id (str): id of desired submission.
        environment (str): the environment to run on, examples: dev, hotfix, prod or staging..
        record_counts (bool): whether to return record counts for each submission.

    Raises:
        HTTPException: 400

    Returns:
        Submission: json with fields: persistent_id; status; dataset; submitter; bundles; assigned_to; comments
    """
    check_env(environment, list(app.state.settings.keys()))

    settings: Settings = app.state.settings[environment]
    curation_client: MongoClient = MongoClient(host=settings.curation.uri)
    submissions: Collection = curation_client[settings.curation.db][
        settings.curation.submissions
    ]
    records: Collection = curation_client[settings.curation.db][
        settings.curation.records
    ]

    if not submission_id.isalnum():
        message: str = f"submission_id ({submission_id}) invalid."
        raise HTTPException(status_code=400, detail=message)
    if not check_connection(settings.curation.uri):
        message: str = f"curation mongo server not found."
        raise HTTPException(status_code=400, detail=message)
    if not check_connection(settings.public.uri):
        message: str = f"public mongo server not found."
        raise HTTPException(status_code=400, detail=message)
    # query curation submissions
    query: dict[str, str] = {"persistent_id": submission_id}
    project: dict[str, int] = {
        "persistent_id": 1,
        "status": 1,
        "metadata.dataset": 1,
        "metadata.submitter": 1,
        "bundles": 1,
        "current_curation.assigned_to": 1,
        "current_curation.comments": 1,
    }
    submission = submissions.find_one(query, project)

    # return formatted submissions or raise exception on invalid submission.
    if not submission:
        message: str = f"submission ({submission_id}) not found."
        raise HTTPException(status_code=400, detail=message)
    if record_counts:
        submission["record_count"] = records.count_documents(
            {"submission_id": submission_id}
        )
    try:
        return format_submission(submission)
    except:
        message: str = f"Invalid submission(s) found."
        raise HTTPException(status_code=400, detail=message)


@router.get(
    path="/api/v1/submissions/get_submissions",
    status_code=200,
    response_model=list[Submission],
)
async def get_submissions(
    environment: Annotated[str, Query(enum=environs)],
    record_counts: bool = False,
) -> list[Submission]:
    """Get pertinent information for all submissions in curation.

    Args:
        environment (str): the environment to run on, examples: dev, hotfix, prod or staging.
        record_counts (bool): whether to return record counts for each submission.

    Raises:
        HTTPException: 400

    Returns:
        list[Submission]: json array with fields: persistent_id; status; dataset; submitter; bundles; assigned_to; comments
    """
    check_env(environment, list(app.state.settings.keys()))

    settings: Settings = app.state.settings[environment]
    curation_client: MongoClient = MongoClient(host=settings.curation.uri)
    submissions: Collection = curation_client[settings.curation.db][
        settings.curation.submissions
    ]
    records: Collection = curation_client[settings.curation.db][
        settings.curation.records
    ]
    if not check_connection(settings.curation.uri):
        message: str = f"curation mongo server not found."
        raise HTTPException(status_code=400, detail=message)
    if not check_connection(settings.public.uri):
        message: str = f"public mongo server not found."
        raise HTTPException(status_code=400, detail=message)

    # query curation submissions.
    query: dict[str, str] = {}
    project: dict[str, int] = {
        "persistent_id": 1,
        "status": 1,
        "metadata.dataset": 1,
        "metadata.submitter": 1,
        "bundles": 1,
        "current_curation.assigned_to": 1,
        "current_curation.comments": 1,
    }
    submissions = list(submissions.find(query, project))

    # return formatted submissions or raise exception on invalid submission.
    if not submissions:
        message: str = f"No submissions found."
        raise HTTPException(status_code=400, detail=message)
        # if record counts required, query curation records.
    if record_counts:
        pipeline = [
            {
                "$group": {
                    "_id": "$submission_id",
                    "record_count": {"$sum": 1},
                }
            }
        ]
        record_count = list(records.aggregate(pipeline=pipeline))
        record_count: pd.DataFrame = pd.DataFrame(record_count).rename(
            columns={"_id": "persistent_id"}
        )
        submissions: pd.DataFrame = pd.DataFrame(submissions)
        join: pd.DataFrame = submissions.merge(
            record_count, how="left", on="persistent_id"
        )
        join["record_count"] = join["record_count"].fillna(int(0))
        submissions = join.to_dict(orient="records")
    try:
        submissions = [format_submission(x) for x in submissions]
        return submissions
    except:
        message: str = f"Invalid submission(s) found."
        raise HTTPException(status_code=400, detail=message)
