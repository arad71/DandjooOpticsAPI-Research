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
from ..functions import *
from ..settings.settings import *
from ..models.models import *
from ..errors import *
from ..main import environs, app

router = APIRouter()

# @router.post(
#     path="/api/v1/records/replace", status_code=200, response_model=ReplacementResult
# )
# async def bulk_replacement(
#     filter: dict,
#     changes: dict,
#     environment: Annotated[str, Query(enum=environs)],
#     submission_id: Optional[str] = None,
# ) -> ReplacementResult:
#     """Replaces changes in the fields of the latests version for all records matching filter in same version.

#     Args:

#         filter (dict): mapping to filter down current curation db for replacing.
#             keys: name of field in verions[-1]["fields"] mapping of record.
#             value: value in field.

#         changes (dict): mapping of changes to be made for fields in new version.
#             keys: name of field in verions[-1]["fields"] mapping of record.
#             value: new value for key in new version to be added.

#         submission_id (Optional[str]): if supplied, only replace on records in
#             specified submission.

#     Raises:
#         HTTPException: 422, Unprocessable Content.

#     Returns:
#         list: List of persistent_ids for affected records.
#     """
#     if not (environment in app.state.settings.keys()):
#         message: str = f"Environment: ({environment}) not available, please choose from: {environs}"
#         raise HTTPException(status_code=404, detail=message)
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

#     if len(filter) <= 0:
#         raise HTTPException(status_code=422, detail="Cannot process with empty filter.")
#     with curation_client.start_session() as session:
#         records_session: Collection = session.client.curation.records
#         with session.start_transaction(
#             read_concern=ReadConcern("snapshot"),
#             write_concern=WriteConcern(w="majority"),
#             read_preference=ReadPreference.PRIMARY,
#         ):
#             # Filter
#             match_filter = {f"current_version.fields.{k}": v for k, v in filter.items()}
#             if submission_id:
#                 match_filter["submission_id"] = submission_id
#             current_records = records_session.aggregate(
#                 [
#                     {
#                         "$project": {
#                             "persistent_id": 1,
#                             "submission_id": 1,
#                             "current_version": {"$arrayElemAt": ["$versions", -1]},
#                         }
#                     },
#                     {"$match": match_filter},
#                 ]
#             )
#             current_records = list(current_records)
#             # Make Changes
#             for rec in current_records:
#                 version = rec["current_version"]
#                 # Check data type
#                 changes = verify_data_types(version["fields"], changes)
#                 # if no changes made, don't add another version
#                 if any(
#                     [
#                         changes[k] != v
#                         for k, v in version["fields"].items()
#                         if k in changes
#                     ]
#                 ):
#                     new_fields = {
#                         k: changes[k] if k in changes else v
#                         for k, v in version["fields"].items()
#                     }
#                     version["fields"] = new_fields
#                     version["last_updated"] = datetime.now()
#                     version["created"] = datetime.now()
#                     # Update records collection
#                     records_session.update_one(
#                         {"persistent_id": rec["persistent_id"]},
#                         {"$push": {"versions": version}},
#                     )
#             session.commit_transaction()
#     modified = [r["persistent_id"] for r in current_records]
#     return ReplacementResult(
#         num_records_modified=len(modified), records_modified=modified
#     )


# @router.get(
#     path="/api/v1/export/distinct/", status_code=200, response_model=QueryResult
# )
# async def find_distinct_values(
#     environment: Annotated[str, Query(enum=environs)],
#     collection: Annotated[
#         str,
#         Query(
#             enum=[
#                 "curation.records",
#                 "curation.submissions",
#                 "curation.taxonomy",
#                 "public.records",
#             ]
#         ),
#     ],
#     fields: list[str] = Query([]),
# ) -> QueryResult:
#     """Retrieve distinct values from curation submissions.

#     Args:
#         collection (Collection): collection to query.
#             - "records": curation records
#             - "submissions": curation submissions
#             - "public": public records
#         field (str): field to query.

#     Raises:
#         HTTPException: 422, Unprocessable Entity

#     Returns:
#         list[str]: distinct values in field.
#     """
#     if not (environment in app.state.settings.keys()):
#         message: str = f"Environment: ({environment}) not available, please choose from: {environs}"
#         raise HTTPException(status_code=404, detail=message)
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
#     collection_lookup: dict[str, Collection] = {
#         "curation.records": records,
#         "curation.submissions": submissions,
#         "public.records": pubrec,
#         "curation.taxonomy": taxonomy,
#     }
#     if not (collection in collection_lookup.keys()):
#         message: str = f"Collection: ({environment}) not available, please choose from: {list(collection_lookup.keys())}"
#         raise HTTPException(status_code=404, detail=message)
#     settings: Settings = app.state.settings[environment]

#     return find_distinct(fields, collection_lookup[collection])


@router.get(
    path="/api/v1/export/distinct/restricted",
    status_code=200,
    response_model=QueryResult,
)
async def simple_distinct_values(
    environment: Annotated[str, Query(enum=environs)],
    collection: Annotated[
        str,
        Query(enum=list(fields_lookup.keys())),
    ],
    fields: list[str] = Query([]),
    result_limit: Union[int, None] = None,
) -> QueryResult:
    """Returns the unique values for the given field(s) in json format.

    Args:
        environment (str): The environment to run on, examples: dev, hotfix, prod or staging.
        collection (str): The collection to query, examples: curation submissions, curation records, curation taxonomy or public records.
        fields (list[str]): The fields to query. examples: dwc:eventDate (on curation records collection) or event_date (on public records collection).
        result_limit (int): Limit the number of results returned. Leave unspecified for no limit. This doesn't alter the size of the query.

    Raises:
        HTTPException: Bad request 400.

    Returns:
        QueryResult: a json of the form: {result: [{field1: unique value 1}...{field1: unique value n}]}
    """
    check_env(environment, list(app.state.settings.keys()))

    settings: Settings = app.state.settings[environment]
    curation_client: MongoClient = MongoClient(host=settings.curation.uri)
    public_client: MongoClient = MongoClient(host=settings.public.uri)

    records: Collection = curation_client[settings.curation.db][
        settings.curation.records
    ]
    pubrec: Collection = public_client[settings.public.db][settings.public.records]
    taxonomy: Collection = curation_client[settings.taxonomy.db][
        settings.taxonomy.records
    ]

    if not collection in list(fields_lookup.keys()):
        message: str = (
            f"Collection: ({collection}) not available, please choose from: {list(fields_lookup.keys())}"
        )
        raise HTTPException(status_code=400, detail=message)

    if len(fields) == 0:
        raise HTTPException(
            status_code=400, detail=f"No fields provided, please provide fields."
        )

    af: list[str] = fields_lookup[collection]
    ivf: list[str] = sorted(set(fields).difference(af))

    if len(ivf) > 0:
        message: str = f"Fields: ({ivf}) not available on Collection: ({collection})"
        raise HTTPException(status_code=400, detail=message)

    query: dict[str, str] = {}

    if collection == "curation.records":
        result = distinct_curation_records(
            query=query, fields=fields, collection=records, result_limit=result_limit
        )
        return QueryResult(result=result)

    elif collection == "curation.taxonomy":
        result = get_distinct(
            query=query, fields=fields, collection=taxonomy, result_limit=result_limit
        )
        return QueryResult(result=result)

    elif collection == "public.records":
        result = get_distinct(
            query=query, fields=fields, collection=pubrec, result_limit=result_limit
        )
        return QueryResult(result=result)
    else:
        message: str = (
            f"Collection: ({collection}) not available, please choose from: {list(fields_lookup.keys())}"
        )
        raise HTTPException(status_code=400, detail=message)
