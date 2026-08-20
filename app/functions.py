from pymongo.mongo_client import MongoClient
from pymongo.collection import Collection
from pymongo.results import UpdateResult
from pymongo.client_session import ClientSession
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern
from pymongo.read_preferences import ReadPreference
from datetime import datetime, timedelta
from fastapi import HTTPException
from pydantic import BaseModel
import pandas as pd
from io import BytesIO
from typing import Union, Optional
from pathlib import Path
from math import ceil
from ast import literal_eval
from shapely import MultiPolygon, Point
from fastapi import HTTPException
from .models.models import QueryResult, Submission, CeleryTask
from flatten_json import flatten
import re

REGEX_WHITESPACE = re.compile(r"\s+")
REGEX_SP = re.compile(" sp.$", re.IGNORECASE)
REGEX_SUBSP = re.compile(" subsp.$", re.IGNORECASE)
TAXONOMY_UID_FIELD: str = "scientific_name_id"
PUBLIC_NOMOS_ID_FIELD: str = "nomos_id"
PUBLIC_NOMOS_ID_REPORT_FIELD: str = "NomosID"
PUBLIC_NOMOS_ID_COLUMN: str = f"P.{PUBLIC_NOMOS_ID_REPORT_FIELD}"
INPUT_NOMOS_ID_COLUMN: str = f"I.{PUBLIC_NOMOS_ID_REPORT_FIELD}"
UPDATED_NOMOS_ID_COLUMN: str = f"U.{PUBLIC_NOMOS_ID_REPORT_FIELD}"

TAXA_FIELDS: list[str] = [
    "scientific_name_id",
    "scientific_name",
    "canonical_name",
    "canonical_name_without_rank",
    "scientific_name_authorship",
    "taxon_rank",
    "accepted_name_usage",
    "conservation_code",
    "kingdom",
    "phylum",
    "class_",
    "order",
    "family",
    "vernacular_names",
    "informal_groups",
]

UPDATED_TAXA_TO_PUBLIC: dict[str, str] = {
    "P.scientific_name": "P.scientific_name",
    UPDATED_NOMOS_ID_COLUMN: PUBLIC_NOMOS_ID_FIELD,
    "U.scientific_name": "scientific_name",
    "U.scientific_name_authorship": "scientific_name_authorship",
    "U.taxon_rank": "taxon_rank",
    "accepted_name_usage": "accepted_name_usage",
    "U.conservation_code": "threat_status",
    "U.kingdom": "kingdom",
    "U.phylum": "phylum",
    "U.class_": "class_",
    "U.order": "order",
    "U.family": "family",
    "U.vernacular_names": "vernacular_names",
    "U.informal_groups": "informal_groups",
}

PUBLIC_TO_PUBLIC: dict[str, str] = {
    "P.NomosID": PUBLIC_NOMOS_ID_FIELD,
    "P.scientific_name": "scientific_name",
    "P.scientific_name_authorship": "scientific_name_authorship",
    "P.taxon_rank": "taxon_rank",
    "P.accepted_name_usage": "accepted_name_usage",
    "P.threat_status": "threat_status",
    "P.kingdom": "kingdom",
    "P.phylum": "phylum",
    "P.class_": "class_",
    "P.order": "order",
    "P.family": "family",
    "P.vernacular_names": "vernacular_names",
    "P.informal_groups": "informal_groups",
}

UPDATED_TAXA_TO_CURATION: dict[str, str] = {
    "P.scientific_name": "P.scientific_name",
    UPDATED_NOMOS_ID_COLUMN: "NomosID",
    "U.scientific_name": "dwc:scientificName",
    "U.scientific_name_authorship": "dwc:scientificNameAuthorship",
    "U.taxon_rank": "dwc:taxonRank",
    "accepted_name_usage": "dwc:acceptedNameUsage",
    "U.conservation_code": "dwc:threatStatus",
    "U.kingdom": "dwc:kingdom",
    "U.phylum": "dwc:phylum",
    "U.class_": "dwc:class",
    "U.order": "dwc:order",
    "U.family": "dwc:family",
    "U.vernacular_names": "dwc:vernacularName",
    "U.informal_groups": "informalGroup",
}


def submission_status(
    persistent_id: str,
    curation_index: int,
    submissions: Collection,
    status: str,
    time: datetime,
    session: ClientSession,
) -> str:
    """update the status and last_updated fields of submission.

    Args:
            persistent_id (str): id of curation submission to update.
            curation_index (int): current curation index.
            submissions (Collection): collection containing the index.
            status (str): target status.
            time: (datetime): time of update.
            session: (ClientSession): session of the transaction.

    Returns:
            int: updated submissions.
    """
    query: dict[str, str] = {"persistent_id": persistent_id}
    update: dict[str, any] = {
        "$set": {
            f"curations.{curation_index}.status": status,
            f"current_curation.status": status,
            f"status": status,
            f"curations.{curation_index}.last_updated": time,
            f"current_curation.last_updated": time,
            f"last_updated": time,
        }
    }
    result: UpdateResult = submissions.update_one(
        filter=query, update=update, session=session
    )
    return result.modified_count


def records_status(
    persistent_ids: list[str],
    status: str,
    time: datetime,
    curation: Collection,
    session: ClientSession,
) -> int:
    """update the status and last_updated fields of list of records.

    Args:
            persistent_ids (list[str]): records to update.
            status (str): target status.
            time (datetime): time of update.
            curation (Collection): record collection.
            session: (ClientSession): session of the transaction.

    Returns:
            int: number of modified records.
    """
    filter: dict[str, any] = {"persistent_id": {"$in": persistent_ids}}

    curation.update_many(
        filter=filter,
        update={"$push": {"versions": {"$each": [], "$sort": -1}}},
        upsert=False,
        session=session,
    )

    result: UpdateResult = curation.update_many(
        filter=filter,
        update={
            "$set": {
                "last_updated": time,
                "versions.0.last_updated": time,
                "status": status,
            }
        },
        upsert=False,
        session=session,
    )

    curation.update_many(
        filter=filter,
        update={"$push": {"versions": {"$each": [], "$sort": 1}}},
        upsert=False,
        session=session,
    )

    return result.modified_count


def record_status(
    persistent_id: str,
    status: str,
    time: datetime,
    curation: Collection,
    session: ClientSession,
) -> int:
    """update the status and last_updated fields of a record.

    Args:
            persistent_id (str): record identifier.
            status (str): target status.
            time (datetime): time of update.
            curation (Collection): curation records collection.
            session: (ClientSession): session of the transaction.

    Returns:
            int: updated records.
    """
    query: dict[str, any] = {"persistent_id": persistent_id}

    result: dict[str, any] = curation.find_one(filter=query, session=session)

    version_index: int = len(result["versions"]) - 1
    update: dict[str, any] = {
        "$set": {
            "status": status,
            "last_updated": time,
            f"versions.{version_index}.last_updated": time,
        }
    }
    result: UpdateResult = curation.update_one(
        filter=query, update=update, session=session
    )
    return result.modified_count


def submission_comment(
    persistent_id: str,
    curation_index: int,
    submissions: Collection,
    message: str,
    user: str,
    time: datetime,
    session: ClientSession,
) -> int:
    """add comment to submission.

    Args:
            persistent_id (str): id of curation submission to update.
            curation_index (int): current curation index.
            submissions (Collection): collection containing the submission.
            message (str): message to add to comments.
            user (str): user adding comments.
            time (datetime): time the comments were added.
            session: (ClientSession): session of the transaction.

    Returns:
            int: updated submissions.
    """
    query: dict[str, str] = {"persistent_id": persistent_id}
    update: dict[str, any] = {
        "$push": {
            "current_curation.comments": {
                "timestamp": time,
                "commenter": user,
                "message": message,
            },
            f"curations.{curation_index}.comments": {
                "timestamp": time,
                "commenter": user,
                "message": message,
            },
        }
    }
    result: UpdateResult = submissions.update_one(
        filter=query, update=update, session=session
    )
    return result.modified_count


def check_connection(connection_string: str, ms: int = 200, mxs: int = 5) -> bool:
    """check mongo server connection."""

    if isinstance(connection_string, str):
        client: MongoClient = MongoClient(
            host=connection_string, serverSelectionTimeoutMS=ms
        )
    else:
        return False

    mxtime: datetime = timedelta(seconds=mxs, microseconds=0) + datetime.now()

    while datetime.now() < mxtime:
        try:
            client.server_info()
            return True
        except:
            None

    return False


def retry_query(
    query: dict[str, str], project: dict[str, int], col: Collection, mxtime: int
) -> dict[str, str]:
    mxtime: datetime = timedelta(seconds=mxtime, microseconds=0) + datetime.now()
    result = []
    while (datetime.now() < mxtime) and (result == []):
        result = list(col.find(query, project))
    return result


def safe_read_excel(infile: Union[Path, bytes]) -> tuple[str, pd.DataFrame]:
    """function for safely reading excel as pandas dataframe.

    Args:
            infile (Union[Path, bytes]): Path to data, or data as bytes.

    Returns:
            tuple[str, pd.DataFrame]: on failure, error message and empty dataframe.
                                                              on success, 'N/A' and populated dataframe.
    """

    try:
        if isinstance(infile, bytes):
            df: pd.DataFrame = pd.read_excel(BytesIO(infile), sheet_name=0, dtype=str)
        else:
            df: pd.DataFrame = pd.read_excel(infile, sheet_name=0, dtype=str)

        if len(df) == 0:
            return "file has no rows", df
        else:
            return "N/A", df

    except Exception as e:
        message = str(e).replace("\n", "")
        return message, pd.DataFrame()


def location_domain(
    longitude: float, latitude: float, check_shape: MultiPolygon, basic: bool
) -> bool:
    """
    Check if data point is within multipolygon.
    Args:
        longitude (float): longitude (x value) of the point to be checked.
        latitude (float): latitude (y value) of the point to be checked.
        check_shape (MultiPolygon): search boundary.
    Returns:
        bool: True if point inside, false otherwise.
    """
    if isinstance(longitude, float) and isinstance(latitude, float):
        lat_valid = -90 <= latitude <= 90
        lon_valid = -180 <= longitude <= 180
        if basic:
            return lat_valid and lon_valid
        if not (lat_valid and lon_valid):
            return False
        return Point((longitude, latitude)).within(check_shape)
    else:
        return False


# def verify_data_types(fields: dict, changes: dict) -> dict:
# 	 """Ensures that changes match data types in fields.

# 	 Args:
# 		 fields (dict): mapping of some fields.
# 		 changes (dict): subset of fields in keys, with changed values.

# 	 Raises:
# 		 HTTPException: 422, Unmatchable data types.

# 	 Returns:
# 		 dict: changes with the data types edited to match fields.
# 	 """
# 	 for key, value in changes.items():
# 		 if key in fields:
# 			 if type(fields[key]) is float:
# 				 if type(value) is not float:
# 					 raise HTTPException(
# 						 status_code=422,
# 						 detail=f"{key} in current version is type float. {value} is type {type(value)}.",
# 					 )
# 			 elif type(fields[key]) is str:
# 				 if type(value) is not str:
# 					 raise HTTPException(
# 						 status_code=422,
# 						 detail=f"{key} in current version is type str. {value} is type {type(value)}.",
# 					 )
# 			 elif type(fields[key]) is datetime:
# 				 if type(value) is str:
# 					 try:
# 						 changes[key] = datetime.strptime(value, "%Y-%m-%d")
# 					 except:
# 						 raise HTTPException(
# 							 status_code=422,
# 							 detail=f'{value} could not be read as format "%Y-%m-%d".',
# 						 )
# 				 elif type(value) is not datetime:
# 					 raise HTTPException(
# 						 status_code=422,
# 						 detail=f'{key} in current version is type datetime. {value} is type {type(value)} instead of str of format "%Y-%m-%d".',
# 					 )
# 			 else:
# 				 raise HTTPException(
# 					 status_code=422,
# 					 detail=f"Could not process data of type: " + str(type(fields[key])),
# 				 )
# 	 return changes


# def find_distinct(fields: list[str], collection: Collection) -> QueryResult:
# 	 """
# 	 retrieve distinct values for a specified field.

# 	 Args:
# 		 field (str): field to query.
# 		 collection (Collection): collection to query.

# 	 Returns:
# 		 list[str]: distinct values in field.
# 	 """
# 	 if len(fields) <= 0:
# 		 raise HTTPException(
# 			 status_code=422, detail="Fields list must have size greater than 0."
# 		 )
# 	 for field in fields:
# 		 if not field.replace(".", "").replace("_", "").replace(":", "").isalnum():
# 			 message: str = f"field: ({field}) contains invalid characters."
# 			 raise HTTPException(status_code=422, detail=message)
# 		 if (field[0] == ".") or (field[-1] == "."):
# 			 message: str = f"field: ({field}) cannot start or end with period."
# 			 raise HTTPException(status_code=422, detail=message)

# 	 if len(fields) == 1:
# 		 query_results: list[str | datetime | float | int] = collection.distinct(
# 			 field, {}
# 		 )
# 	 else:
# 		 query_results = collection.aggregate(
# 			 [{"$group": {"_id": {f: f"${f}" for f in fields}}}]
# 		 )
# 		 query_results = [v["_id"] for v in query_results]

# 	 mytypes: list[str] = [str(type(x)) for x in query_results]

# 	 if set(mytypes) == set("<class 'str'>"):
# 		 query_results = sorted(query_results, key=lambda x: x.lower())
# 		 return QueryResult(fields=fields, values=query_results)
# 	 else:
# 		 return QueryResult(fields=fields, values=query_results)


def distinct_curation_records(
    query, fields: list[str], collection: Collection, result_limit: Union[int, None]
) -> list[dict[str, Union[str, float, datetime]]]:
    prefix: str = "version.fields."
    pipeline = [
        {"$match": query},
        {"$project": {"version": {"$arrayElemAt": ["$versions", -1]}}},
        {"$project": {f"{prefix}{f}": 1 for f in fields}},
        {"$group": {"_id": {f: f"${prefix}{f}" for f in fields}}},
    ]
    if isinstance(result_limit, int):
        pipeline.append({"$limit": result_limit})
    result = collection.aggregate(pipeline=pipeline)
    return [x["_id"] for x in list(result)]


def get_distinct(
    query, fields: list[str], collection: Collection, result_limit: Union[int, None]
) -> list[dict[str, Union[str, float, datetime]]]:
    pipeline = [
        {"$match": query},
        {"$project": {f: 1 for f in fields}},
        {"$group": {"_id": {f: f"${f}" for f in fields}}},
    ]
    if isinstance(result_limit, int):
        pipeline.append({"$limit": result_limit})
    result = collection.aggregate(pipeline=pipeline)
    return [x["_id"] for x in list(result)]


def find_taxonomy(taxonomy: Collection) -> pd.DataFrame:
    """Create a mapping from scientific_names to up-to-date taxons.

    Args:
        taxonomy (Collection): the taxonomy collection.

    Returns:
        pd.DataFrame: table containing updates for each scientific_name.
    """
    # get the taxonomy collection.
    taxonomy_fields: dict[str, int] = {k: 1 for k in TAXA_FIELDS}
    all_taxonomy = list(taxonomy.find({}, taxonomy_fields))
    all_taxonomy: pd.DataFrame = pd.DataFrame(all_taxonomy)
    if not all_taxonomy[TAXONOMY_UID_FIELD].is_unique:
        raise AttributeError(f'"{TAXONOMY_UID_FIELD}" is not unique.')
    all_taxonomy[TAXONOMY_UID_FIELD] = all_taxonomy[TAXONOMY_UID_FIELD].astype(float)
    all_taxonomy.drop(columns="_id", inplace=True)

    # make sure there are no additional spaces.
    mykeys: list[str] = [
        "scientific_name",
        "accepted_name_usage",
        "canonical_name",
        "canonical_name_without_rank",
    ]
    for key in mykeys:
        all_taxonomy[key] = all_taxonomy[key].apply(
            lambda x: prep_name_string(x, sp=False) if x else x
        )
    # TODO: keep null accepted_name_usage in the join.
    # TODO: add modify error on nll_taxonomy to show a null accepted_name_usage.
    # remove taxons where accepted_name_usage is null.
    m: pd.Series = all_taxonomy["accepted_name_usage"].notna()
    nll_taxonomy = all_taxonomy.loc[~m]
    all_taxonomy = all_taxonomy.loc[m]
    all_taxonomy["current"] = (
        all_taxonomy["accepted_name_usage"] == all_taxonomy["scientific_name"]
    )

    n1: pd.Series = (
        nll_taxonomy["scientific_name"].isin(all_taxonomy["scientific_name"])
    ) & (nll_taxonomy["scientific_name"].notna())
    n2: pd.Series = nll_taxonomy["canonical_name"].isin(
        all_taxonomy["canonical_name"]
    ) & (nll_taxonomy["canonical_name"].notna())
    n3: pd.Series = nll_taxonomy["canonical_name_without_rank"].isin(
        all_taxonomy["canonical_name_without_rank"]
    ) & (nll_taxonomy["canonical_name_without_rank"].notna())
    nll_taxonomy = nll_taxonomy.loc[~(n1 | n2 | n3)]
    all_count: int = len(all_taxonomy) + len(nll_taxonomy)
    # count current and non-current names for each accepted name.

    one_hot: pd.DataFrame = pd.get_dummies(all_taxonomy, columns=["current"], dtype=int)
    if not ("current_False" in one_hot.columns):
        one_hot["current_False"] = 0
    if not ("current_True" in one_hot.columns):
        one_hot["current_True"] = 0
    accpt: pd.DataFrame = one_hot.groupby(
        by=["accepted_name_usage"], as_index=False, dropna=False
    )[["current_False", "current_True"]].sum()
    accpt.rename(
        columns={"current_False": "non_current_names", "current_True": "current_names"},
        inplace=True,
    )

    # Case 1,  0 current,  0 non-current (not possible)
    # Case 2,  0 current,  1 non-current (clear)
    # Case 3,  0 current, >1 non-current (ambiguous)
    # Case 4,  1 current,  0 non-current (clear)
    # Case 5,  1 current,  1 non-current (clear)
    # Case 6,  1 current, >1 non-current (clear)
    # Case 7, >1 current,  0 non-current (ambiguous)
    # Case 8, >1 current,  1 non-current (ambiguous)
    # Case 9, >1 current, >1 non-current (ambiguous)

    a: pd.Series = accpt["current_names"] == 0
    b: pd.Series = accpt["current_names"] == 1
    e: pd.Series = accpt["non_current_names"] == 1

    # get the updates for non-ambigouous cases only, add errors.
    clear1: pd.DataFrame = accpt.loc[b]
    clear2: pd.DataFrame = accpt.loc[(a & e)]
    ambgus: pd.DataFrame = accpt.loc[~(b | (a & e))]
    clear1["accepted_name_usage_error"] = float("nan")
    clear2["accepted_name_usage_error"] = "No current name"
    ambgus["accepted_name_usage_error"] = "Ambiguous"

    # get updated taxon for each accepted_name usage.
    updates: pd.DataFrame = all_taxonomy.copy(deep=True)
    update_columns: list[str] = [
        (
            UPDATED_NOMOS_ID_COLUMN
            if x == TAXONOMY_UID_FIELD
            else f"U.{x}" if x != "accepted_name_usage" else x
        )
        for x in updates.columns
    ]
    updates.columns = update_columns
    current: pd.DataFrame = updates.loc[updates["U.current"]]
    notcurr: pd.DataFrame = updates.loc[~updates["U.current"]]
    clear1 = clear1.merge(right=current, how="inner", on=["accepted_name_usage"])
    clear2 = clear2.merge(right=notcurr, how="inner", on=["accepted_name_usage"])
    out: pd.DataFrame = pd.concat([clear1, clear2, ambgus], axis=0)
    assert len(out) == len(accpt)

    # join input names to the updates table on accepted_name_usage.
    # for completeness union with names where accepted_name_usage is null.
    inputs: pd.DataFrame = all_taxonomy.loc[:, [TAXONOMY_UID_FIELD] + mykeys].copy(
        deep=True
    )
    inputs_columns = [
        (
            INPUT_NOMOS_ID_COLUMN
            if x == TAXONOMY_UID_FIELD
            else f"I.{x}" if x != "accepted_name_usage" else x
        )
        for x in inputs.columns
    ]
    inputs.columns = inputs_columns
    nll_taxonomy = nll_taxonomy.loc[:, [TAXONOMY_UID_FIELD] + mykeys]
    nll_taxonomy.columns = inputs_columns
    nll_taxonomy["accepted_name_usage_error"] = (
        "Null accepted name usage"  # updates not provided.
    )
    out = inputs.merge(right=out, how="inner", on="accepted_name_usage")
    out = pd.concat([out, nll_taxonomy], axis=0)
    assert len(out) == all_count

    c1: list[str] = [x for x in out.columns if x[0] == "I"]
    c2: list[str] = [x for x in out.columns if (x[0] != "U" and x[0] != "I")]
    c3: list[str] = [x for x in out.columns if x[0] == "U"]
    out = out.loc[:, c1 + c2 + c3]
    return out


def prep_name_string(name: str, sp: bool) -> str:
    """
    Preprocesses a scientific name string by removing unnecessary white spaces,
    trailing 'sp.', and trailing 'subsp.'.

    Parameters:
    - name (str): The input scientific name string to be processed.
    - sp (bool): Whether or not to remove sp. and subsp.

    Returns:
    - str: The processed scientific name string after removing unnecessary
        white spaces, 'sp.', and 'subsp.'.
    """
    scientific_name = name.strip()
    scientific_name = REGEX_WHITESPACE.sub(" ", scientific_name)
    if sp:
        scientific_name = REGEX_SP.sub("", scientific_name)
        scientific_name = REGEX_SUBSP.sub("", scientific_name)
    return scientific_name


def public_taxa(settings: dict[str, any]) -> pd.DataFrame:
    """Search taxonomy to find updates for each name in public.

    Args:
        taxonomy (Collection): Mongo Collection containing the taxa.
        public (Collection): Mongo Collection containing the public records.

    Returns:
        pd.DataFrame: dataframe containing the updates for each name.
    """

    public_client: MongoClient = MongoClient(host=settings["public"]["uri"])
    curation_client: MongoClient = MongoClient(host=settings["curation"]["uri"])
    public: Collection = public_client[settings["public"]["db"]][
        settings["public"]["records"]
    ]
    taxonomy: Collection = curation_client[settings["taxonomy"]["db"]][
        settings["taxonomy"]["records"]
    ]

    # Step 1) get taxa update table.
    try:
        taxa_df: pd.DataFrame = find_taxonomy(taxonomy)
    except Exception as e:
        return str(e), pd.DataFrame([])

    taxa_df["U.informal_groups"] = taxa_df["U.informal_groups"].apply(
        lambda x: str(x) if isinstance(x, list) else x
    )
    taxa_df["U.vernacular_names"] = taxa_df["U.vernacular_names"].apply(
        lambda x: str(x) if isinstance(x, list) else x
    )

    # Step 2) get public names.
    all_public = get_distinct(
        query={},
        fields=list(PUBLIC_TO_PUBLIC.values()),
        collection=public,
        result_limit=None,
    )
    all_public: pd.DataFrame = pd.DataFrame(all_public)

    # add columns that aren't present.
    for k in list(PUBLIC_TO_PUBLIC.values()):
        if not (k in all_public.columns):
            all_public[k] = float("nan")
            all_public[k] = all_public[k].astype(object)

    # remove the duplicates.
    all_public["informal_groups"] = all_public["informal_groups"].apply(
        lambda x: str(x) if isinstance(x, list) else x
    )
    all_public["vernacular_names"] = all_public["vernacular_names"].apply(
        lambda x: str(x) if isinstance(x, list) else x
    )
    all_public.drop_duplicates(
        keep="first", subset=list(PUBLIC_TO_PUBLIC.values()), inplace=True
    )
    all_public.reset_index(inplace=True, drop=True)
    all_public["id"] = all_public.index
    all_public.columns = [f"P.{x}" for x in all_public.columns]
    all_public.rename(
        columns={f"P.{PUBLIC_NOMOS_ID_FIELD}": PUBLIC_NOMOS_ID_COLUMN},
        inplace=True,
    )
    all_public[PUBLIC_NOMOS_ID_COLUMN] = pd.to_numeric(
        all_public[PUBLIC_NOMOS_ID_COLUMN], errors="coerce"
    )

    # Step 3) create attributes for join.
    all_public["P.sci"] = all_public["P.scientific_name"].apply(
        lambda x: prep_name_string(x, sp=True) if isinstance(x, str) else x
    )

    # Step 4) join by stable NomosID first, then fall back to
    # canonical_name, canonical_name_without_rank, and scientific_name.
    j1: pd.DataFrame = taxa_df.merge(
        all_public,
        left_on=INPUT_NOMOS_ID_COLUMN,
        right_on=PUBLIC_NOMOS_ID_COLUMN,
        how="inner",
    )
    j1["matched_on"] = "NomosID"
    name_match_public: pd.DataFrame = all_public.loc[
        ~all_public["P.id"].isin(j1["P.id"])
    ].copy(deep=True)
    j2: pd.DataFrame = taxa_df.merge(
        name_match_public,
        left_on="I.canonical_name",
        right_on="P.sci",
        how="inner",
    )
    j3: pd.DataFrame = taxa_df.merge(
        name_match_public,
        left_on="I.canonical_name_without_rank",
        right_on="P.sci",
        how="inner",
    )
    j4: pd.DataFrame = taxa_df.merge(
        name_match_public,
        left_on="I.scientific_name",
        right_on="P.sci",
        how="inner",
    )
    j2["matched_on"] = "canonical name"
    j3["matched_on"] = "canonical name without rank"
    j4["matched_on"] = "scientific name"

    # drop instances where public name resolves to the same update.
    union: pd.DataFrame = pd.concat([j1, j2, j3, j4], axis=0)
    union.drop_duplicates(
        subset=["P.id", UPDATED_NOMOS_ID_COLUMN], keep="first", inplace=True
    )

    # Cases where a fallback name match resolved to multiple taxa with
    # different accepted_name_usage. NomosID matches are already exact and
    # should not be made ambiguous by duplicate public scientific names.
    name_union: pd.DataFrame = union.loc[union["matched_on"] != "NomosID"]
    ambiguous_taxa: pd.DataFrame = name_union[["P.id", "accepted_name_usage"]].copy(
        deep=True
    )
    z: pd.Series = name_union["P.id"].duplicated(keep=False)
    ambiguous_taxa = ambiguous_taxa.loc[z]
    if ambiguous_taxa.empty:
        ambiguous_ids = []
    else:
        ambiguous_taxa = ambiguous_taxa.groupby(
            by="P.id", as_index=False, dropna=False
        )["accepted_name_usage"].agg(lambda x: len(x.unique()))
        z: pd.Series = ambiguous_taxa["accepted_name_usage"] > 1
        ambiguous_ids = ambiguous_taxa.loc[z, "P.id"]

    m: pd.Series = union["P.id"].isin(ambiguous_ids)
    union["matching_error"] = None
    if m.any():
        union.loc[m, "matching_error"] = "Ambiguous"

    # Make sure there is no update displayed when there is an ambiguous match.
    update_cols: list[str] = [x for x in union.columns if x[0] == "U"]
    if m.any():
        for column in update_cols:
            union.loc[m, column] = float("nan")

    # Step 5) find un-matched records.
    m: pd.Series = ~all_public["P.id"].isin(union["P.id"])
    no_match: pd.Series = all_public.loc[m]
    no_match["matched_on"] = float("nan")
    no_match["matching_error"] = "No match"
    union = pd.concat([union, no_match], axis=0)

    # order columns.
    p_cols: list[str] = ["P.id"] + [
        x for x in all_public.columns if not (x in ("P.sci", "P.id"))
    ]
    m_cols: list[str] = ["matched_on", "matching_error"]
    i_cols: list[str] = [x for x in union.columns if x[0] == "I"]
    a_cols: list[str] = [
        "accepted_name_usage",
        "non_current_names",
        "current_names",
        "accepted_name_usage_error",
    ]
    u_cols: list[str] = update_cols
    union = union.loc[:, p_cols + m_cols + i_cols + a_cols + u_cols]
    union.sort_values(
        by=["P.scientific_name", "accepted_name_usage"], ascending=True, inplace=True
    )
    union.replace(to_replace={float("nan"): None}, inplace=True)

    # flag updates.
    taxonomy_to_public: dict[str, str] = {
        k: f"P.{v}"
        for k, v in UPDATED_TAXA_TO_PUBLIC.items()
        if k != "P.scientific_name"
    }
    taxonomy_to_public[UPDATED_NOMOS_ID_COLUMN] = PUBLIC_NOMOS_ID_COLUMN
    updates: pd.DataFrame = pd.DataFrame([])
    no_errors: pd.Series = (
        ~union[["accepted_name_usage_error", "matching_error"]].notna().any(axis=1)
    )

    for k, v in taxonomy_to_public.items():
        any_values: pd.Series = union[[k, v]].notna().any(axis=1)
        is_different: pd.Series = union[k] != union[v]
        updates[f"update_{v}"] = no_errors & any_values & is_different

    union["update_required"] = updates.any(axis=1)
    return None, union


def row_limit(size: int, limit: int) -> pd.Series:
    """
    bin items into bins of limit size.

    Args:
        size (int): total number of items to bin.
        limit (int): the target size of the bin.

    Returns:
        list[str]: part numbers.
    """
    iterations: int = ceil(size / limit)
    out: list[str] = []
    for i in range(iterations):
        segment: list[str] = [f"part_{i:03}"] * limit
        out.extend(segment)
    return out[0:size]


def combine_str(x: pd.Series) -> str:
    """
    Combine column values into string.

    Args:
        x (pd.Series): values to combine into string.

    Returns:
        str: the combined string.
    """
    words: list[str] = []
    for y in x.to_list():
        word: str = str(y)
        word = "".join([char for char in word if char.isalnum() or char == " "])
        word = "_".join(word.split())
        words.append(word)
    return "_".join(words)


def partition_df(
    recordlimit: int, partcolumns: list[str], hf: pd.DataFrame, filename: str
) -> pd.DataFrame:
    """_summary_

    Args:
        recordlimit (int): _description_
        partcolumns (list[str]): _description_
        hf (pd.DataFrame): _description_
        filename (str): _description_

    Returns:
        pd.DataFrame: _description_
    """
    if len(hf) > 0:
        hf["part(bio)"] = float("nan")
        if len(partcolumns) > 0:
            hf["filename(bio)"] = hf.apply(
                lambda x: f"{filename}_{combine_str(x[partcolumns]).lower()}_", axis=1
            )
        else:
            hf["filename(bio)"] = hf.apply(lambda x: f"{filename}_", axis=1)
        hf.sort_values(by="filename(bio)", inplace=True)
        # limit the rows in each segment.
        for filename1 in hf["filename(bio)"].unique():
            m: pd.Series = hf["filename(bio)"] == filename1
            hf.loc[m, "part(bio)"] = row_limit(len(hf.loc[m]), recordlimit)
        hf["filename(bio)"] = hf.apply(
            lambda x: f"{x['filename(bio)']}{x['part(bio)']}", axis=1
        )
        hf.drop(columns="part(bio)", inplace=True)

    out: dict[str, pd.DataFrame] = {}
    if len(hf) > 0:
        for mypath in hf["filename(bio)"].unique():
            m: pd.Series = hf["filename(bio)"] == mypath
            segment: pd.DataFrame = hf.loc[m].drop(columns="filename(bio)")
            out[mypath] = segment
    else:
        out[filename] = hf
    return out


def format_submission(submission: dict[str, any]) -> Submission:
    """Validate and format submission fields.

    Args:
        submission (dict[str,any]): the submission to validate.

    Returns:
        Submission: json with fields: persistent_id; status; dataset; submitter; bundles; assigned_to; comments
    """
    comments = None
    assignee = None
    bundles = None
    if "current_curation" in submission.keys():
        comments = submission["current_curation"]["comments"]
        assignee = submission["current_curation"]["assigned_to"]
        submission.pop("current_curation")
    if "bundles" in submission.keys():
        bundles = submission["bundles"]
        submission.pop("bundles")
    submission = flatten(submission, separator=".")
    submission["comments"] = comments
    submission["assigned_to"] = assignee
    submission["bundles"] = bundles
    submission.pop("_id")
    submission = {k.split(".")[-1]: v for k, v in submission.items()}
    return Submission(**submission)


def public_then(x: dict[str, any]) -> dict[str, any]:
    x["last_updated"] = {
        "$dateToString": {"date": "$$NOW", "format": "%Y-%m-%dT%H:%M:%S.%L"}
    }
    then = {"$mergeObjects": ["$$ROOT", x]}
    return then


def curation_then(updates: dict[str, any]) -> dict[str, any]:
    a = {"$getField": {"field": "fields", "input": {"$arrayElemAt": ["$versions", -1]}}}
    new_fields = {
        "created": "$$NOW",
        "last_updated": "$$NOW",
        "fields": {"$mergeObjects": [a, updates]},
    }
    versions = {
        "$concatArrays": [
            "$versions",
            [{"$mergeObjects": [{"$arrayElemAt": ["$versions", -1]}, new_fields]}],
        ]
    }
    cvi = {"$size": "$versions"}
    # add a merge objects here to update last updated on main record.
    then = {
        "$mergeObjects": [
            "$$ROOT",
            {
                "last_updated": "$$NOW",
                "versions": versions,
                "current_version_index": cvi,
            },
        ]
    }
    return then


def get_update(branches: list[dict[str, any]]) -> list[dict[str, any]]:
    """Used to create replace root updates for curation and public.

    Args:
        branches (list[dict[str,any]]): list of if then statements for public or curation.

    Returns:
        list[dict[str,any]]: the update to be applied to public or curation.
    """
    my_update = [{"$replaceRoot": {"newRoot": {"$switch": {"branches": branches}}}}]
    return my_update


def check_columns(cols: list[str]) -> Union[str, None]:
    utc: list[str] = [
        "P.id",
        "P.NomosID",
        "P.scientific_name",
        "P.scientific_name_authorship",
        "P.taxon_rank",
        "P.accepted_name_usage",
        "P.threat_status",
        "P.kingdom",
        "P.phylum",
        "P.class_",
        "P.order",
        "P.family",
        "P.vernacular_names",
        "P.informal_groups",
        "matched_on",
        "matching_error",
        INPUT_NOMOS_ID_COLUMN,
        "I.scientific_name",
        "I.canonical_name",
        "I.canonical_name_without_rank",
        "accepted_name_usage",
        "non_current_names",
        "current_names",
        "accepted_name_usage_error",
        UPDATED_NOMOS_ID_COLUMN,
        "U.canonical_name",
        "U.canonical_name_without_rank",
        "U.scientific_name",
        "U.scientific_name_authorship",
        "U.taxon_rank",
        "U.conservation_code",
        "U.class_",
        "U.family",
        "U.informal_groups",
        "U.kingdom",
        "U.order",
        "U.phylum",
        "U.vernacular_names",
        "U.current",
        "update_required",
    ]
    ics: set = set(cols)
    d1: set = set(utc).difference(ics)
    d2: set = ics.difference(utc)
    seen = set()
    d3 = [x for x in cols if x in seen or seen.add(x)]
    m1: str = f"inputs has missing columns: {d1}; "
    m2: str = f"inputs has additional columns: {d2}; "
    m3: str = f"inputs contains duplicate columns: {d3}; "
    message = ""
    if d1:
        message += m1
    if d2:
        message += m2
    if d3:
        message += m3
    return message


def generate_updates(
    inputs: pd.DataFrame, settings: dict[str, any]
) -> tuple[Union[str, None], pd.DataFrame]:
    """Get conditional update queries to synchronise curation records and public records with the taxonomy collection.

    Step 0) validate columns.
    Step 1) deselect errored records.
    Step 2) deselect up-to-date records.
    Step 3) separate filter and updates.
    Step 4) query public for persistent_ids.
    Step 5) create update queries.


    Args:
        inputs (pd.DataFrame): the update table.
        settings (dict[str, any]): connection strings.

    Returns:
        tuple[Union[str,None], pd.DataFrame]: error message, table containing conditional updates.
    """

    public_client: MongoClient = MongoClient(host=settings["public"]["uri"])
    curation_client: MongoClient = MongoClient(host=settings["curation"]["uri"])
    public_records: Collection = public_client[settings["public"]["db"]][
        settings["public"]["records"]
    ]
    taxonomy_to_public: dict[str, str] = {
        k: f"P.{v}"
        for k, v in UPDATED_TAXA_TO_PUBLIC.items()
        if k != "P.scientific_name"
    }
    curation_fields: list[str] = [
        x for x in UPDATED_TAXA_TO_CURATION.values() if x != "P.scientific_name"
    ]
    public_fields: list[str] = [
        x for x in UPDATED_TAXA_TO_PUBLIC.values() if x != "P.scientific_name"
    ]

    # Step 0) validate columns.
    message: str = check_columns(list(inputs.columns))
    if message:
        return message, pd.DataFrame([])

    # Step 1) deselect the errored records.
    m: pd.Series = inputs["matching_error"].isna()
    n: pd.Series = inputs["accepted_name_usage_error"].isna()
    no_errors: pd.DataFrame = inputs.loc[(m & n)]
    error_count: int = len(inputs.loc[~(m & n)])

    if no_errors.empty:
        message = f"No valid updates found, ({error_count}) update errors found."
        return message, pd.DataFrame([])
    if not no_errors["P.id"].is_unique:
        message = "P.id is not unique"
        return message, pd.DataFrame([])
    no_errors.set_index(keys="P.id", inplace=True)

    # Step 2) deselect up-to-date records.
    update_table: pd.DataFrame = no_errors.loc[no_errors["update_required"]].copy(
        deep=True
    )

    if update_table.empty:
        message = "No updates are required."
        return message, pd.DataFrame([])

    # Step 3) separate filter and updates.
    # public filter
    pub_flt = update_table.loc[:, PUBLIC_TO_PUBLIC.keys()]
    pub_flt: pd.DataFrame = pub_flt.rename(columns=PUBLIC_TO_PUBLIC)
    # public update
    pub_upt = update_table.loc[:, UPDATED_TAXA_TO_PUBLIC.keys()]
    pub_upt: pd.DataFrame = pub_upt.rename(columns=UPDATED_TAXA_TO_PUBLIC)
    pub_upt.drop(columns=["P.scientific_name"], inplace=True)
    # curation update
    cur_upt = update_table.loc[:, UPDATED_TAXA_TO_CURATION.keys()]
    cur_upt: pd.DataFrame = cur_upt.rename(columns=UPDATED_TAXA_TO_CURATION)
    cur_upt.drop(columns=["P.scientific_name"], inplace=True)

    # Step 4) query public for persistent_ids.
    f1: dict[str, dict[str, list[str]]] = {
        "scientific_name": {"$in": pub_flt["scientific_name"].to_list()}
    }
    p1: dict[str, int] = {"persistent_id": 1}
    p1.update({k: 1 for k in PUBLIC_TO_PUBLIC.values()})

    pids: list[dict[str, str]] = list(public_records.find(f1, p1))
    pids: pd.DataFrame = pd.DataFrame(pids).drop(columns="_id")
    pids.replace(to_replace={float("nan"): None}, inplace=True)

    for k in PUBLIC_TO_PUBLIC.values():
        if not k in pids.columns:
            pids[k] = None

    pids["informal_groups"] = pids["informal_groups"].apply(
        lambda x: str(x) if isinstance(x, list) else x
    )
    pids["vernacular_names"] = pids["vernacular_names"].apply(
        lambda x: str(x) if isinstance(x, list) else x
    )
    pids = pids.groupby(
        by=list(PUBLIC_TO_PUBLIC.values()), as_index=False, dropna=False
    )["persistent_id"].agg(lambda x: list(x))
    pids.replace(to_replace={float("nan"): None}, inplace=True)

    # Step 5) create update queries.
    pub_flt.reset_index(inplace=True, drop=False)
    join: pd.DataFrame = pub_flt.merge(
        pids, how="inner", on=list(PUBLIC_TO_PUBLIC.values())
    )

    if not len(join) == len(pub_flt):
        message: str = (
            f"Inconsistent state, number of public taxa retrieved: ({len(pids)}) number of updates: ({len(pub_flt)})"
        )
        return message, pd.DataFrame([])
    del pub_flt, pids

    join.set_index(keys="P.id", inplace=True)

    # convert strings back to list.
    join["informal_groups"] = join["informal_groups"].apply(
        lambda x: literal_eval(x) if isinstance(x, str) else x
    )
    join["vernacular_names"] = join["vernacular_names"].apply(
        lambda x: literal_eval(x) if isinstance(x, str) else x
    )
    cur_upt["informalGroup"] = cur_upt["informalGroup"].apply(
        lambda x: literal_eval(x) if isinstance(x, str) else x
    )
    cur_upt["dwc:vernacularName"] = cur_upt["informalGroup"].apply(
        lambda x: literal_eval(x) if isinstance(x, str) else x
    )
    pub_upt["informal_groups"] = pub_upt["informal_groups"].apply(
        lambda x: literal_eval(x) if isinstance(x, str) else x
    )
    pub_upt["vernacular_names"] = pub_upt["vernacular_names"].apply(
        lambda x: literal_eval(x) if isinstance(x, str) else x
    )

    # create case query on query_inputs.
    join["case"] = join["persistent_id"].apply(
        lambda x: {"$in": [f"$persistent_id", x]}
    )
    join["curation_then"] = cur_upt[curation_fields].apply(
        lambda x: curation_then(x.to_dict()), axis=1
    )
    join["public_then"] = pub_upt[public_fields].apply(
        lambda x: public_then(x.to_dict()), axis=1
    )
    del cur_upt, pub_upt
    # create branch column.
    join["public_branch"] = join[["case", "public_then"]].apply(
        lambda x: {"case": x["case"], "then": x["public_then"]}, axis=1
    )
    join["curation_branch"] = join[["case", "curation_then"]].apply(
        lambda x: {"case": x["case"], "then": x["curation_then"]}, axis=1
    )
    join.drop(columns=["case", "curation_then", "public_then"], inplace=True)
    return None, join


def push_update(
    settings: dict[str, any],
    this_filter: dict[str, any],
    public_update: dict[str, any],
    curation_update: dict[str, any],
    key: str,
    user: str,
) -> dict[str, Union[int, str]]:
    """Push update to curation and public simultaneously."""

    public_client: MongoClient = MongoClient(host=settings["public"]["uri"])
    curation_client: MongoClient = MongoClient(host=settings["curation"]["uri"])

    try:
        with public_client.start_session() as public_session:
            with curation_client.start_session() as curation_session:
                with public_session.start_transaction(
                    read_concern=ReadConcern("snapshot"),
                    write_concern=WriteConcern(w="majority"),
                    read_preference=ReadPreference.PRIMARY,
                ):
                    with curation_session.start_transaction(
                        read_concern=ReadConcern("snapshot"),
                        write_concern=WriteConcern(w="majority"),
                        read_preference=ReadPreference.PRIMARY,
                    ):
                        public_records: Collection = public_session.client[
                            settings["public"]["db"]
                        ][settings["public"]["records"]]
                        curation_records: Collection = curation_session.client[
                            settings["curation"]["db"]
                        ][settings["curation"]["records"]]

                        try:
                            r1 = public_records.update_many(
                                filter=this_filter,
                                update=public_update,
                                session=public_session,
                            )
                            r2 = curation_records.update_many(
                                filter=this_filter,
                                update=curation_update,
                                session=curation_session,
                            )
                            condition_1: bool = r1.acknowledged and r2.acknowledged
                            condition_2: bool = (
                                r1.matched_count
                                == r1.modified_count
                                == r2.modified_count
                            )

                            if condition_1 and condition_2:
                                public_session.commit_transaction()
                                curation_session.commit_transaction()
                                return {
                                    "key": key,
                                    "updated": datetime.now(),
                                    "public_records_modified": r1.modified_count,
                                    "curation_records_modified": r2.modified_count,
                                    "user": user,
                                    "message": None,
                                }
                            else:
                                public_session.abort_transaction()
                                curation_session.abort_transaction()
                                message: str = (
                                    f"Inconsistent state public: ({r1.modified_count}) curation: ({r2.modified_count})"
                                )
                                return {
                                    "key": key,
                                    "updated": datetime.now(),
                                    "public_records_modified": 0,
                                    "curation_records_modified": 0,
                                    "user": user,
                                    "message": message,
                                }
                        except Exception as e:
                            public_session.abort_transaction()
                            curation_session.abort_transaction()
                            return {
                                "key": key,
                                "updated": datetime.now(),
                                "public_records_modified": 0,
                                "curation_records_modified": 0,
                                "user": user,
                                "message": str(e),
                            }
    except Exception as e:
        return {
            "key": key,
            "updated": datetime.now(),
            "public_records_modified": 0,
            "curation_records_modified": 0,
            "user": user,
            "message": str(e),
        }


def format_push_update(
    key: str, user: str, inputs: list[dict[str, any]], settings: dict[str, any]
) -> dict[str, Union[int, str, None]]:
    """
    Given inputs from comparison, generate an update query and execute.
    If no update is required, then return message.

    Args:
        key (str): Of the partition value eg. scientific_name.
        user (str): Details of the user pushing the change.
        inputs (list[dict[str, any]]): From the public v taxonomy comparison.
        settings (dict[str, any]): The environment settings eg. dev, hotfix etc.

    Returns:
        dict[str, Union[int, str]]: summary of update.
    """
    inputs: pd.DataFrame = pd.DataFrame(inputs)
    message, updates = generate_updates(inputs=inputs, settings=settings)

    if updates.empty:
        out: dict[str, Union[int, str]] = {
            "key": key,
            "updated": datetime.now(),
            "public_records_modified": 0,
            "curation_records_modified": 0,
            "user": user,
            "message": message,
        }
        return out
    else:
        my_ids: list[str] = updates["persistent_id"].explode().to_list()
        this_filter: dict[str, any] = {"persistent_id": {"$in": my_ids}}
        public_update: dict[str, any] = get_update(updates["public_branch"].to_list())
        curation_update: dict[str, any] = get_update(
            updates["curation_branch"].to_list()
        )

        out: dict[str, Union[int, str]] = push_update(
            settings=settings,
            this_filter=this_filter,
            public_update=public_update,
            curation_update=curation_update,
            key=str(key),
            user=user,
        )
        return out
