from celery.app import Celery
from .functions import *
from .settings.settings import *
from typing import Union
from datetime import datetime

base_settings = BasicSettings()
app_name: str = "celery"
app: Celery = Celery(
    main=app_name, broker=base_settings.redis, backend=base_settings.redis
)
app.conf.timezone = "Australia/Perth"


@app.task
def apply_update(
    settings, this_filter, public_update, curation_update, key, user
) -> dict[str, Union[str, int, None]]:
    return push_update(settings, this_filter, public_update, curation_update, key, user)


@app.task
def format_and_push_update(
    key, user, inputs, settings
) -> dict[str, Union[int, str, None]]:
    return format_push_update(key=key, user=user, inputs=inputs, settings=settings)


@app.task
def async_update(
    settings: dict[str, any], user: str
) -> list[dict[str, Union[int, str, None]]]:

    message, inputs = public_taxa(settings=settings)
    log: Collection = MongoClient(settings["log"]["uri"])[settings["log"]["db"]][
        settings["log"]["records"]
    ]

    if inputs.empty:
        return_val = [
            {
                "key": "all",
                "updated": datetime.now(),
                "public_records_modified": 0,
                "curation_records_modified": 0,
                "user": user,
                "message": message,
            }
        ]
        log.insert_many([x.copy() for x in return_val])
        return return_val

    updates: pd.DataFrame = inputs.loc[inputs["update_required"]].copy(deep=True)
    if updates.empty:
        return_val = [
            {
                "key": "all",
                "updated": datetime.now(),
                "public_records_modified": 0,
                "curation_records_modified": 0,
                "user": user,
                "message": "No updates available.",
            }
        ]
        log.insert_many([x.copy() for x in return_val])
        return return_val

    nomos = updates["P.NomosID"]
    updates["_recurate_key"] = "name:" + updates["P.scientific_name"].astype(str)
    m = nomos.notna()
    updates.loc[m, "_recurate_key"] = "NomosID:" + nomos[m].astype("Int64").astype(str)

    keys: list[str] = updates["_recurate_key"].unique().tolist()
    results: list[dict[str, Union[int, str, None]]] = []

    for key in keys:
        m: pd.Series = updates["_recurate_key"] == key
        my_inputs: list[dict[str, any]] = (
            updates.loc[m].drop(columns=["_recurate_key"]).to_dict(orient="records")
        )
        result: dict[str, dict[str, int, None]] = format_push_update(
            key=key, user=user, inputs=my_inputs, settings=settings
        )
        results.append(result)
        log.insert_one(result.copy())
    return results
