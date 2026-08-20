from pymongo.mongo_client import MongoClient
from pymongo.collection import Collection
from pydantic import BaseModel, model_validator
from pydantic_settings import BaseSettings
from ..functions import (
    check_connection,
    retry_query,
)


class AuthSettings(BaseModel):
    client_id: str
    client_secret: str
    domain: str
    audience: str
    urn: str | None = None


class MongoDBSettings(BaseModel):
    uri: str
    db: str
    records: str
    submissions: str


class GeoSpatialSettings(BaseModel):
    uri: str
    db: str
    records: str
    wa_boundary_name: str


class BasicSettings(BaseSettings):
    conf_uri: str = "mongodb://conf:27017"
    conf_db: str = "conf"
    conf_collection: str = "conf"
    root_path: str = ""
    app_title: str = "Dandjoo Optics API"
    ms: str = "200"
    timeout_s: str = "10"
    redis: str = "redis://redis:6379"


class Settings(BaseSettings):
    env_name: str
    description: str
    time_zone: str
    curation: MongoDBSettings
    deleted: MongoDBSettings
    public: MongoDBSettings
    taxonomy: MongoDBSettings
    geospatial: GeoSpatialSettings
    auth: AuthSettings
    log: MongoDBSettings

    @model_validator(mode="after")
    def require_production_auth_urn(self):
        if self.env_name.lower() in {"prod", "production"} and not self.auth.urn:
            raise ValueError("auth.urn is required in production")
        return self


def get_base_settings():
    settings: BasicSettings = BasicSettings()
    if not check_connection(
        settings.conf_uri, ms=int(settings.ms), mxs=int(settings.timeout_s)
    ):
        message: str = f"Conf mongo server disconnected."
        return message
    else:
        return settings


def get_settings(base_settings: BasicSettings) -> dict[str, Settings]:
    """Retrieve settings for all environments from the conf db."""

    conf_collection: Collection = MongoClient(base_settings.conf_uri)[
        base_settings.conf_db
    ][base_settings.conf_collection]

    result: dict[str, any] = retry_query(
        query={"$and": [{"auth": {"$exists": True}}, {"env_name": {"$exists": True}}]},
        project={"_id": 0},
        col=conf_collection,
        mxtime=int(base_settings.timeout_s),
    )

    if result == []:
        return "No environments found."
    else:
        try:
            settings: dict[str, Settings] = {}
            for myenv in result:
                env: Settings = Settings(**myenv)
                settings[env.env_name] = env
                for myserver in [
                    "curation",
                    "deleted",
                    "public",
                    "taxonomy",
                    "geospatial",
                    "log",
                ]:
                    if not check_connection(
                        myenv[myserver]["uri"],
                        ms=int(base_settings.ms),
                        mxs=int(base_settings.timeout_s),
                    ):
                        return (
                            f"Env: ({env.env_name}) Server: ({myserver}) disconnected."
                        )
            return settings
        except Exception as e:
            return str(e)
