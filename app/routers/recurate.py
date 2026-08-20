from fastapi import APIRouter, Depends
from ..functions import *
from ..settings.settings import *
from ..models.models import *
from ..errors import *
from fastapi.responses import StreamingResponse
from celery.result import AsyncResult
from typing import Annotated
from fastapi import HTTPException, Query

router = APIRouter()
from ..main import environs, app
from .. import tasks


@router.get(
    path="/api/v1/recurate/report",
    status_code=200,
    response_class=StreamingResponse,
)
async def recurate_report(
    environment: Annotated[str, Query(enum=environs)],
) -> StreamingResponse:
    """
    Compare the public collection with the taxonomy to identify non-current records. Returns an excel file for download (public_updates.xlsx) which contains updates for each name in public. The excel file contains multiple sheets (public_names_part_xxx), which are segmented due to sheet size constraints in .xlsx files.

    Column notation:
    - Columns prefixed with P. refer to fields from the public collection.
    - Columns prefixed with I. refer to fields from the taxonomy collection. 'I' means input taxon that public name was matched against.
    - Columns prefixed with U. refer to values from the taxonomy collection. 'U' means updated taxon that the input taxon is mapped to using accepted_name_usage.

    Errors:
    - The “matching_error” column gives errors for matching public name to taxonomy. Possible values for this column are:
        - “No match” means the public name was not matched against any taxon.
        - “Ambiguous” means the public name was matched against multiple taxa, with different accepted_name_usage.
        - An empty cell indicates no error.
    - The “accepted_name_usage_error” has the following possible values:
        - “No current name” which means the accepted_name_usage for this taxon has no current names associated with it.
        - “Ambiguous” means the accepted_name_usage has more than one current name or it has no current name and multiple non-current names.
        - “Null accepted name usage” means there is an error in the taxonomy collection, and the public name was matched against a taxa with no accepted name usage.
        - An empty cell indicates no error.

    Args:
    - environment (str): the environment to run on, examples: dev, hotfix, prod or staging.

    Raises:
    - HTTPException: Bad request 400

    Returns:
    - StreamingResponse: an excel file (public_updates.xlsx)
    """
    check_env(environment, list(app.state.settings.keys()))
    settings: Settings = app.state.settings[environment]

    if not check_connection(settings.taxonomy.uri):
        message: str = f"curation mongo server not found."
        raise HTTPException(status_code=400, detail=message)
    if not check_connection(settings.public.uri):
        message: str = f"public mongo server not found."
        raise HTTPException(status_code=400, detail=message)

    curation_client: MongoClient = MongoClient(host=settings.curation.uri)
    public_client: MongoClient = MongoClient(host=settings.public.uri)
    taxonomy_client: MongoClient = MongoClient(host=settings.taxonomy.uri)
    public: Collection = public_client[settings.public.db][settings.public.records]
    taxonomy: Collection = taxonomy_client[settings.taxonomy.db][
        settings.taxonomy.records
    ]

    settings: dict[str, any] = settings.model_dump()
    EXCEL_LIMIT: int = 1048575
    message, result = public_taxa(settings=settings)
    if result.empty:
        raise HTTPException(status_code=400, detail=message)

    results: dict[str, pd.DataFrame] = partition_df(
        EXCEL_LIMIT, [], result, "public_names"
    )
    results = {
        k: v.sort_values(
            by=["P.scientific_name", "accepted_name_usage"], ascending=True
        )
        for k, v in results.items()
    }

    # submission_map = {
    #     doc["_id"]: doc["submissionIds"]
    #     for doc in public.aggregate([
    #         {
    #             "$group": {
    #                 "_id": "$scientific_name",
    #                 "submissionIds": {"$addToSet": "$submissionId"}
    #             }
    #         }
    #     ])
    # }

    # result["submissionIds"] = result["P.scientific_name"].apply(
    #     lambda x: "; ".join(
    #         map(str, submission_map.get(x, []))
    #     )
    # )
    
    stream: BytesIO = BytesIO()

    with pd.ExcelWriter(path=stream) as writer:
        for name, df in results.items():
            df.to_excel(writer, index=False, sheet_name=name)

    response: StreamingResponse = StreamingResponse(
        content=BytesIO(stream.getvalue()),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=public_updates.xlsx"},
    )
    return response


@router.patch(
    path="/api/v1/recurate/update",
    status_code=200,
    response_model=CeleryTask,
)
async def recurate_update(
    request: Request,
    environment: Annotated[str, Query(enum=environs)],
) -> CeleryTask:
    """
    Description:
    - Pushes the updates identified by the reporting endpoint /api/v1/taxonomy/public/recurate/report.
    - It is important for the users to review the output from the reporting endpoint carefully before executing this endpoint.
    - This is because this endpoint will push all updates listed in the report, except where there is an error in column(s) “accepted_name_usage_error” and or “matching_error”.
    - Note that updates are only applied to published records, but the update is applied consistently to public and curation.

    Queuing:
    - this update operation does not execute immediately, instead the update is separated into tasks and submitted to a queueing system to be executed over time. The output of this endpoint is the identifier and status of the task.
    - To check on the status of a task, enter the id into the endpoint “/api/v1/celery/get_task”.

    Args:
    - environment (str): the environment to run on, examples: dev, hotfix, prod or staging.

    Raises:
    - HTTPException: Bad request 400

    Returns:
    - dict[str, str]: in format {id: str, status: str, result: str}
    """
    check_env(environment, list(app.state.settings.keys()))
    user: str = get_user(request)
    settings: Settings = app.state.settings[environment]

    if not check_connection(settings.taxonomy.uri):
        message: str = f"curation mongo server not found."
        raise HTTPException(status_code=400, detail=message)
    if not check_connection(settings.public.uri):
        message: str = f"public mongo server not found."
        raise HTTPException(status_code=400, detail=message)

    settings: dict[str, any] = settings.model_dump()
    task: AsyncResult = tasks.async_update.delay(settings=settings, user=user)
    return CeleryTask(id=task.id, status=task.status, result=task.result)


@router.get(
    path="/api/v1/recurate/get_task", status_code=200, response_model=CeleryTask
)
async def get_celery_task(id: str) -> CeleryTask:
    task: AsyncResult = AsyncResult(id)
    return CeleryTask(id=task.task_id, status=task.status, result=task.result)
