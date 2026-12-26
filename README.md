# qa-toolkit

Four small tools for testing Python APIs with pytest. Each one finds a problem that ordinary tests miss.
[Versão em português](README.pt.md)

| Tool | Question it answers |
| --- | --- |
| `run_together` | What happens when several people do this at the same moment? |
| `record_queries` | Does this page send one query per row? |
| `Contract` | Does the API really answer what its OpenAPI document says? |
| `Template` | How do I get valid test data and change only one field? |

## Install

```bash
uv add --dev "qa-toolkit[sqlalchemy] @ git+https://github.com/herminiodev/qa-toolkit@v0.1.0"
```

It needs Python 3.12 or later. `sqlalchemy` is only needed for `record_queries`.

## Use

### Races

```python
from qa_toolkit import run_together


def test_one_seat_is_sold_once(client):
    outcomes = run_together(
        lambda person: client.post("/bookings", json={"person": person}), range(5)
    )
    statuses = sorted(outcome.unwrap().status_code for outcome in outcomes)
    assert statuses == [201, 409, 409, 409, 409]
```

All calls wait for each other and start together. If one never finishes, the test fails with `TimeoutError` instead of hanging.

### N+1 queries

```python
from qa_toolkit import record_queries

with record_queries(engine) as queries:
    client.get("/destinations?limit=50")
assert len(queries) == 2, str(queries)
```

### OpenAPI contract

```python
from qa_toolkit import Contract


@pytest.fixture
def client():
    with TestClient(app) as client:
        Contract(app.openapi()).watch(client)
        yield client
```

Every response in every test that uses this client is now checked: status, content type and JSON body. A 404 that is missing from the document fails the test with `ContractError`.

### Test data

```python
from qa_toolkit import Template

place = Template(
    {"slug": "bay", "names": {"en": "Bay", "pt": "Baía"}},
    unique={"slug": "bay-{n}"},
)
place()  # valid, with a new slug each time
place(names__en="")  # changes one nested field
place.without("names__pt")  # removes one
```

A path through a field that does not exist, such as `nmaes__en`, raises `KeyError`. A new name at the end is added, so a test can also send a field that the API should refuse.

## Limits

- `run_together` uses threads, so it is for sync code and clients. It makes a race likely, not certain: a pass is not proof.
- `Contract` checks responses, not requests, and only OpenAPI 3.1, which is what FastAPI produces.
- `Contract.watch` needs a client with `event_hooks`: httpx, httpx2 or the Starlette and FastAPI `TestClient`.
- `record_queries` takes a sync SQLAlchemy engine.

## Work on it

```bash
uv sync
uv run ruff format --check . && uv run ruff check . && uv run mypy && uv run pytest
```

The tests include small programs with the real mistakes: a seat sold twice, one query per row, an answer that breaks its contract. Each tool has to find its mistake and accept the corrected version.

[MIT](LICENSE)
