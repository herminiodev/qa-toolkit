from typing import Any

import pytest
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel

from qa_toolkit import Contract, ContractError


class User(BaseModel):
    name: str
    age: int


app = FastAPI()


@app.get("/users/me")
def me() -> str:
    return "me"


@app.get("/users/{user_id}")
def user(user_id: str) -> User:
    if user_id == "wrong-type":
        # A Response skips FastAPI's own validation, like a proxy or an exception handler does.
        return JSONResponse({"name": "Ana", "age": "thirty"})  # type: ignore[return-value]
    if user_id == "plain":
        return PlainTextResponse("Ana")  # type: ignore[return-value]
    if user_id == "missing":
        raise HTTPException(404)
    return User(name="Ana", age=30)


@app.delete("/users/{user_id}", status_code=204)
def delete(user_id: str) -> Response:
    return Response(status_code=204)


@app.get("/hidden", include_in_schema=False)
def hidden() -> None: ...


@pytest.fixture
def client() -> TestClient:
    test_client = TestClient(app)
    Contract(app.openapi()).watch(test_client)
    return test_client


def test_accepts_documented_responses(client: TestClient) -> None:
    assert client.get("/users/1").json() == {"name": "Ana", "age": 30}
    assert client.get("/users/me").json() == "me"
    assert client.delete("/users/1").status_code == 204


@pytest.mark.parametrize(
    ("path", "problem"),
    [
        ("/users/wrong-type", r"\$\.age: type"),
        ("/users/plain", "content type 'text/plain' not documented"),
        ("/users/missing", "404: status not documented"),
        ("/hidden", "operation not documented"),
    ],
)
def test_reports_what_is_not_documented(client: TestClient, path: str, problem: str) -> None:
    with pytest.raises(ContractError, match=problem):
        client.get(path)


def test_error_never_shows_the_value_received(client: TestClient) -> None:
    with pytest.raises(ContractError) as caught:
        client.get("/users/wrong-type")
    assert "thirty" not in str(caught.value)


@pytest.mark.parametrize("key", ["4XX", "default"])
def test_understands_ranges_default_and_references(key: str) -> None:
    document: dict[str, Any] = {
        "openapi": "3.1.0",
        "paths": {
            "/users/{id}": {"get": {"responses": {key: {"$ref": "#/components/responses/E"}}}}
        },
        "components": {
            "schemas": {"Error": {"type": "object", "required": ["code"]}},
            "responses": {
                "E": {
                    "content": {
                        "application/json": {"schema": {"$ref": "#/components/schemas/Error"}}
                    }
                }
            },
        },
    }
    with pytest.raises(ContractError, match="required"):
        Contract(document).check(TestClient(app).get("/users/missing"))


def test_refuses_an_old_document() -> None:
    with pytest.raises(ValueError, match=r"3\.1"):
        Contract({"openapi": "3.0.3", "paths": {}})
