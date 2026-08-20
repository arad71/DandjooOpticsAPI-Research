from fastapi import FastAPI
from contextlib import asynccontextmanager
from .settings.settings import *


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Defines start-up and shut-down events.

    Args:
        app (FastAPI): fast api application.

    Raises:
        ConnectionError: Conf mongo server disconnected.
        ConnectionError: Curation/Public mongo server(s) disconnected.
    """

    base_settings: BasicSettings | str = get_base_settings()
    if isinstance(base_settings, str):
        raise ConnectionError(base_settings)

    settings: Settings | str = get_settings(base_settings)
    if isinstance(settings, str):
        raise ConnectionError(settings)

    for x in settings.keys():
        environs.append(x)

    app.root_path = base_settings.root_path
    app.title = base_settings.app_title
    app.state.settings = settings
    yield


environs: list[str] = []
app: FastAPI = FastAPI(lifespan=lifespan, version="1.1.6")
from .routers import recurate, submissions, records, taxonomy

app.include_router(router=submissions.router, tags=["submissions"])
app.include_router(router=records.router, tags=["records"])
# app.include_router(router=taxonomy.router, tags=["taxonomy"])
app.include_router(router=recurate.router, tags=["re-curate"])
