"""エラーの形が {"error": {"code", "message"}} にそろうことを確かめる（app/main.py の例外ハンドラ）。"""

from collections.abc import AsyncIterator
from datetime import date
from typing import Annotated, Literal

import pytest
from fastapi import FastAPI, Query
from httpx import ASGITransport, AsyncClient
from pydantic import BaseModel, Field

from app.core.errors import AppError
from app.main import add_exception_handlers


class MeetingIn(BaseModel):
    held_on: date
    transcript: str = Field(min_length=1)


class TaskPatch(BaseModel):
    status: Literal["open", "done"]


@pytest.fixture
async def sample_client() -> AsyncIterator[AsyncClient]:
    # エラーの形だけを確かめるための、小さなアプリ
    sample = FastAPI()
    add_exception_handlers(sample)

    @sample.post("/meetings")
    async def create_meeting(body: MeetingIn) -> dict[str, str]:
        return {"status": "imported"}

    @sample.get("/meetings/{meeting_id}")
    async def get_meeting(meeting_id: int) -> dict[str, int]:
        raise AppError(404, "MEETING_NOT_FOUND", "会議が見つかりません")

    @sample.patch("/tasks/{task_id}")
    async def update_task(
        task_id: int, body: TaskPatch, per_page: Annotated[int, Query(le=100)] = 20
    ) -> dict[str, str]:
        return {"status": body.status}

    async with AsyncClient(transport=ASGITransport(app=sample), base_url="http://test") as ac:
        yield ac


async def test_validation_error_lists_fields(sample_client: AsyncClient) -> None:
    res = await sample_client.post("/meetings", json={"held_on": "来週", "transcript": ""})

    assert res.status_code == 422
    body = res.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert {f["field"] for f in body["error"]["fields"]} == {"held_on", "transcript"}


async def test_validation_messages_are_japanese(sample_client: AsyncClient) -> None:
    res = await sample_client.patch("/tasks/7?per_page=101", json={"status": "finished"})

    messages = {f["field"]: f["message"] for f in res.json()["error"]["fields"]}
    assert messages == {
        "status": "決まった値のどれかにしてください（'open'、'done'）",
        "per_page": "100 以下にしてください",
    }


async def test_app_error_keeps_code_and_message(sample_client: AsyncClient) -> None:
    res = await sample_client.get("/meetings/42")

    assert res.status_code == 404
    assert res.json() == {"error": {"code": "MEETING_NOT_FOUND", "message": "会議が見つかりません"}}


async def test_unknown_url_uses_same_shape(sample_client: AsyncClient) -> None:
    res = await sample_client.get("/nothing")

    assert res.status_code == 404
    assert res.json() == {"error": {"code": "NOT_FOUND", "message": "見つかりません"}}
