from datetime import date
from typing import Any

import aiohttp

from health.google import API_URL, header


async def daily_steps(
    session: aiohttp.ClientSession, access_token: str, start: date, end: date
) -> dict[date, int]:
    """
    Return the amount of steps for the last 90 days
    """
    body = {
        "range": {"start": _civil_date_time(start), "end": _civil_date_time(end)},
        "windowSizeDays": 1,
        "pageSize": 90,
    }
    async with session.post(
        f"{API_URL}/users/me/dataTypes/steps/dataPoints:dailyRollUp",
        json=body,
        headers=header(access_token),
    ) as response:
        response.raise_for_status()
        data: dict[str, Any] = await response.json()

    steps: dict[date, int] = {}
    for point in data.get("rollupDataPoints", []):
        if "steps" not in point:
            continue

        day = point["civilStartTime"]["date"]
        steps[date(day["year"], day["month"], day["day"])] = int(
            point["steps"]["countSum"]
        )

    return steps


def _civil_date_time(day: date) -> dict[str, Any]:
    return {
        "date": {"year": day.year, "month": day.month, "day": day.day},
        "time": {"hours": 0, "minutes": 0, "seconds": 0, "nanos": 0},
    }
