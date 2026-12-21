from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

import pytest
from resonate.resonate import Resonate
from resonate.retry import Never

from pycon.resonate_app import database_step

if TYPE_CHECKING:
    from resonate.context import Context


@dataclass
class StepResult:
    recorded_at: datetime


@database_step
def read_date(ctx: Context) -> datetime:
    return datetime(2026, 9, 26)


@database_step
def read_result(ctx: Context) -> "StepResult":
    return StepResult(recorded_at=datetime(2026, 9, 26))


@pytest.mark.parametrize(
    ("step", "expected"),
    [
        (read_date, datetime(2026, 9, 26)),
        (read_result, StepResult(recorded_at=datetime(2026, 9, 26))),
    ],
)
def test_database_step_preserves_postponed_return_annotations(step, expected):
    async def run_workflow():
        resonate = Resonate(env={}, retry_policy=Never())

        @resonate.register
        async def workflow(ctx: Context) -> bool:
            return await ctx.run(step) == expected

        try:
            return await asyncio.wait_for(
                resonate.run("typed-result", workflow).result(), timeout=5
            )
        finally:
            await resonate.stop()

    assert asyncio.run(run_workflow())


def test_database_step_preserves_postponed_argument_annotations():
    @database_step
    def read_year(ctx: Context, value: datetime) -> int:
        return value.year

    async def run_workflow():
        resonate = Resonate(env={}, retry_policy=Never())
        resonate.register(read_year)

        try:
            return await asyncio.wait_for(
                resonate.rpc(
                    "typed-argument", "read_year", datetime(2026, 9, 26)
                ).result(),
                timeout=5,
            )
        finally:
            await resonate.stop()

    assert asyncio.run(run_workflow()) == 2026
