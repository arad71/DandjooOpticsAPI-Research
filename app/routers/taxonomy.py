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
from io import StringIO, BytesIO
from pprint import pprint

# from shapely import MultiPolygon
# from geopandas import read_file, GeoDataFrame
from ..functions import *
from ..settings.settings import *
from ..models.models import *
from ..errors import *
from fastapi.responses import StreamingResponse
from ..main import environs, app

router = APIRouter()

# @router.post(
#     "/api/v1/taxonomy/conservation_codes", status_code=200, response_model=TaxonResult
# )
# async def update_conservation_code(
#     request: Request,
#     file: UploadFile,
#     stabs_taxon_column: str,
#     stabs_code_column: str,
#     environment: Annotated[str, Query(enum=environs)],
# ) -> TaxonResult:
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

#     file_type: str = Path(file.filename).suffix
#     stabs_columns: list[str] = [stabs_taxon_column, stabs_code_column]
#     stabs: pd.DataFrame = pd.DataFrame()

#     if not file_type == ".xlsx":
#         message: str = f"file type: ({file_type}) not supported."
#         raise HTTPException(status_code=422, detail=message)

#     stabs: bytes = file.file.read()
#     message, stabs = safe_read_excel(stabs)
#     unmatched_columns: list[str] = sorted(set(stabs_columns) - set(stabs.columns))
#     duplicate_columns: list[str] = sorted(
#         set([x for x in stabs.columns if stabs.columns.to_list().count(x) > 1])
#     )

#     if stabs.empty:
#         raise HTTPException(status_code=422, detail=message)
#     elif len(duplicate_columns) > 0:
#         message: str = (
#             f"duplicate columns: ({duplicate_columns}) in document: ({file.filename})."
#         )
#         raise HTTPException(status_code=422, detail=message)
#     elif len(unmatched_columns) > 0:
#         message: str = (
#             f"column(s): ({unmatched_columns}) not found in: "
#             f"({stabs.columns.to_list()})."
#         )
#         raise HTTPException(status_code=422, detail=message)

#     else:
#         stabs = stabs.loc[:, [stabs_taxon_column, stabs_code_column]]
#         remapping: dict[str, str] = {
#             stabs_code_column: "conservation_code",
#             stabs_taxon_column: "scientific_name",
#         }
#         stabs.rename(columns=remapping, inplace=True)
#         stabs["row"] = stabs.index
#         stabs["row"] = stabs["row"].apply(lambda x: str(x) if isinstance(x, int) else x)
#         stabs.replace({float("nan"): None}, inplace=True)

#         # raise error on duplicate taxons.
#         duplicate_records: pd.DataFrame = stabs.copy(deep=True).loc[
#             stabs.duplicated(subset="scientific_name", keep=False)
#         ]
#         duplicate_records.sort_values(
#             by=[stabs_taxon_column, "row"], inplace=True, ascending=True
#         )
#         if len(duplicate_records) > 0:
#             resp: dict[str, any] = {
#                 "message": f"duplicate taxons found in file: ({file.filename}).",
#                 "duplicates": duplicate_records.to_dict(orient="records"),
#             }
#             raise HTTPException(status_code=422, detail=resp)

#         stabs_taxo_list: list[str] = stabs["scientific_name"].to_list()
#         query: dict[str, any] = {"scientific_name": {"$in": stabs_taxo_list}}
#         project: dict[str, int] = {"conservation_code": 0}
#         taxonomy_selection: list[dict[str, any]] = list(taxonomy.find(query, project))
#         taxonomy_selection: pd.DataFrame = pd.DataFrame(taxonomy_selection)

#         # no matching results.
#         if len(taxonomy_selection) == 0:
#             message: str = "no matching records found."
#             raise HTTPException(status_code=404, detail=message)

#         join: pd.DataFrame = taxonomy_selection.merge(
#             stabs, how="inner", on="scientific_name"
#         )
#         join.replace(to_replace={pd.NaT: None, float("nan"): None}, inplace=True)

#         # replace records in collection with updated records.
#         taxon_d_count: int = 0
#         taxon_i_count: int = 0

#         with curation_client.start_session() as session:
#             taxonomy_collection: Collection = session.client[settings.taxonomy.db][
#                 settings.taxonomy.records
#             ]
#             with session.start_transaction(
#                 read_concern=ReadConcern("snapshot"),
#                 write_concern=WriteConcern(w="majority"),
#                 read_preference=ReadPreference.PRIMARY,
#             ):
#                 taxon_d_count: int = taxonomy_collection.delete_many(
#                     filter=query, session=session
#                 ).deleted_count

#                 ack: bool = taxonomy_collection.insert_many(
#                     documents=join.drop(columns="row").to_dict(orient="records"),
#                     session=session,
#                 ).acknowledged

#                 if ack:
#                     taxon_i_count = len(join)
#                 session.commit_transaction()

#             matched = join.loc[:, ["scientific_name", "conservation_code", "row"]]
#             unmatched = ~stabs["scientific_name"].isin(matched["scientific_name"])
#             unmatched = stabs.loc[unmatched]

#             return TaxonResult(
#                 records_updated=taxon_i_count,
#                 matched=matched.to_dict(orient="records"),
#                 unmatched=unmatched.to_dict(orient="records"),
#             )


# @router.patch(
#     path="/api/v1/taxonomy/public/recurate/push",
#     status_code=200,
#     response_model=Union[list[ConditionalUpdateResult], dict[str, str]],
# )
# async def public_taxonomy_push(
#     environment: Annotated[str, Query(enum=environs)],
# ) -> Union[list[ConditionalUpdateResult], dict[str, str]]:
#     """
#     Get updated taxon from the taxonomy collection for each scientific_name in the public collection.
#     Applies the updates to both curation and public collections.
#     Will update the following fields in public and curation simultaneously:

#     scientific_name, dwc:scientificName
#     scientific_name_authorship, dwc:scientificNameAuthorship
#     taxon_rank, dwc:taxonRank
#     accepted_name_usage, dwc:acceptedNameUsage
#     conservation_code, dwc:threatStatus
#     kingdom, dwc:kingdom
#     phylum, dwc:phylum
#     class_, dwc:class
#     order, dwc:order
#     family, dwc:family
#     vernacular_names, dwc:vernacularName
#     informal_groups, informalGroup

#     Args:
#         environment (str): the environment to run on, examples: dev, hotfix, prod or staging.

#     Raises:
#         HTTPException: Bad request 400

#     Returns:
#         dict[str, int]: updated record counts.
#     """

#     check_env(environment, list(app.state.settings.keys()))
#     settings: Settings = app.state.settings[environment]

#     if not check_connection(settings.taxonomy.uri):
#         message: str = f"curation mongo server not found."
#         raise HTTPException(status_code=400, detail=message)
#     if not check_connection(settings.public.uri):
#         message: str = f"public mongo server not found."
#         raise HTTPException(status_code=400, detail=message)

#     settings: dict[str, any] = settings.model_dump()
#     inputs: pd.DataFrame = public_taxa(settings=settings)
#     query_inputs: pd.DataFrame = push_taxonomy_to_public_curation(
#         inputs, settings=settings
#     )
#     if query_inputs.empty:
#         return {"message": "No updates required."}
#     else:
#         # iterate over the dataframes and make changes.
#         tasks: list[ConditionalUpdateResult] = []
#         limit: int = 100
#         iterations: int = ceil(len(query_inputs) / limit)
#         for i in range(0, iterations):
#             start: int = i * limit
#             end: int = min(start + limit, len(query_inputs))
#             df: pd.DataFrame = query_inputs.iloc[start:end]

#             this_filter: dict[str, any] = {
#                 "persistent_id": {"$in": df["persistent_id"].explode().to_list()}
#             }
#             public_update: dict[str, any] = get_update(df["public_branch"].to_list())
#             curation_update: dict[str, any] = get_update(
#                 df["curation_branch"].to_list()
#             )
#             # start a transaction, and apply the update
#             task = push_update(
#                 settings=settings,
#                 this_filter=this_filter,
#                 public_update=public_update,
#                 curation_update=curation_update,
#             )
#             tasks.append(ConditionalUpdateResult(**task))
#         return tasks
