"""BetterSTR User API client."""
import asyncio
from time import monotonic
from urllib.parse import quote

from aiohttp import BasicAuth, ClientError, ClientTimeout
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError

BASE_URL = "https://api.betterstr.com/user-api/v1"


class BetterSTRError(HomeAssistantError):
    """A BetterSTR operation failed."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class WriteUncertain(BetterSTRError):
    """The server may have received the write."""


class BetterSTR:
    """Reuse Home Assistant's HTTP session and respect API cooldowns."""

    def __init__(self, session, client_id, secret):
        self.session = session
        self.auth = BasicAuth(client_id, secret)
        self.cooldowns = {}

    async def leave_launcher(self, tv, minutes=10):
        """Queue temporary access to the Android home screen at next check-in."""
        await self.request(
            f"/android-tv/{quote(tv, safe='')}/maintenance", "POST", body={"minutes": minutes}
        )

    async def reservations(self, **filters):
        """Yield all reservations matching the API's date and property filters."""
        offset = 0
        while True:
            page = await self.request("/reservations", params={
                **filters, "limit": 200, "offset": offset,
            })
            if (not isinstance(page.get("reservations"), list)
                    or page.get("returned") != len(page["reservations"])
                    or not isinstance(page.get("total"), int)
                    or any(not isinstance(row, dict) for row in page["reservations"])):
                raise BetterSTRError("Invalid reservation page.")
            for row in page["reservations"]:
                yield row
            offset += page["returned"]
            if not page["returned"] or offset >= page["total"]:
                return

    async def reservation_for_property(self, property_uuid, reference):
        """Resolve a reservation before allowing any edit or cancellation."""
        if not reference.strip() or reference in (".", ".."):
            raise BetterSTRError("Enter a valid reservation ID or reference.")
        path = f"/reservations/{quote(reference, safe='')}"
        payload = await self.request(path)
        reservation = payload.get("reservation", payload)
        if not isinstance(reservation, dict) or (reservation.get("property") or {}).get("uuid") != property_uuid:
            raise BetterSTRError("The reservation does not belong to the selected property.")
        return path, reservation

    async def request(self, path, method="GET", *, params=None, body=None):
        scope = "reservations" if path.startswith("/reservations") else "global"
        remaining = self.cooldowns.get(scope, 0) - monotonic()
        if remaining > 0:
            raise BetterSTRError(f"BetterSTR rate limit. Retry in {remaining:.0f} seconds.")
        try:
            async with self.session.request(
                method, BASE_URL + path, auth=self.auth, params=params, json=body,
                timeout=ClientTimeout(total=20), allow_redirects=False,
            ) as response:
                if response.status == 401:
                    raise ConfigEntryAuthFailed("BetterSTR rejected the credential.")
                if response.status == 429:
                    try:
                        delay = max(1, int(response.headers.get("Retry-After", "60")))
                    except ValueError:
                        delay = 60
                    self.cooldowns[scope] = monotonic() + delay
                    raise BetterSTRError(f"BetterSTR rate limit. Retry in {delay} seconds.", 429)
                if response.status >= 500 and method != "GET":
                    raise WriteUncertain("Outcome unknown. Check BetterSTR before retrying.")
                if response.status == 204:
                    return {}
                payload = await response.json()
                if not 200 <= response.status < 300:
                    code = payload.get("error", {}).get("code", "request_failed")
                    explanations = {
                        "paid_property_required": "This property needs Guidebook Premium or BetterSTR Simple.",
                        "paid_tv_required": "This TV needs an eligible TV plan.",
                        "insufficient_scope": "This BetterSTR credential needs Write access.",
                        "direct_booking": "BetterSTR direct bookings are read-only.",
                        "property_locked": "A booking cannot be moved to another property.",
                        "reference_conflict": "This booking reference is already used.",
                        "overlapping_stay": "The requested booking overlaps an existing stay.",
                    }
                    detail = explanations.get(code, f"BetterSTR returned HTTP {response.status}.")
                    raise BetterSTRError(detail, response.status)
                if not isinstance(payload.get("data"), dict):
                    raise ValueError
                return payload["data"]
        except (ClientError, asyncio.TimeoutError, ValueError, KeyError, TypeError, AttributeError):
            if method != "GET":
                raise WriteUncertain("Outcome unknown. Check BetterSTR before retrying.") from None
            raise BetterSTRError("Could not read a response from BetterSTR.") from None
