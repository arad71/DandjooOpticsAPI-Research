from pymongo.mongo_client import MongoClient
from pymongo.collection import Collection
from pymongo.collection import Collection
from fastapi.testclient import TestClient
from fastapi.responses import Response
from app.settings.settings import *
from app.main import app
from app.functions import *
from app.models import *
import json


def test_recurate() -> None:
    base_settings = get_base_settings()
    settings = get_settings(base_settings)
    settings: dict[str, any] = settings["local"].model_dump()
    # updates: pd.DataFrame = public_taxa(settings=settings)
    my_public_records: Collection = MongoClient(settings["public"]["uri"])[
        settings["public"]["db"]
    ][settings["public"]["records"]]
    my_curation_records: Collection = MongoClient(settings["curation"]["uri"])[
        settings["curation"]["db"]
    ][settings["curation"]["records"]]
    all_public_records = list(my_public_records.find({}))
    all_curation_records = list(my_curation_records.find({}))

    with TestClient(app) as client:
        response: Response = client.patch("/api/v1/recurate/update?environment=local")
        assert response.status_code == 200
        content: dict[str, any] = json.loads(response.text)
        assert len(content) > 0
        celery_task = CeleryTask(**content)
        assert celery_task
