from fastapi import HTTPException, Request
from .models.models import *


def check_env(environment: str, envrionments: list[str]) -> None:
    if not (environment in envrionments):
        message: str = (
            f"Environment: ({environment}) not available, please choose from: {envrionments}"
        )
        raise HTTPException(status_code=400, detail=message)
    return None


def get_user(request: Request) -> str:
    first_name: str = request.headers.get("x-first-name")
    last_name: str = request.headers.get("x-last-name")
    email: str = request.headers.get("x-email")

    if any([first_name, last_name, email]):
        return f"{first_name} {last_name} ({email})"
    else:
        return "Unknown user"
