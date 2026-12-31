"""TV power and check-in observations. Only retain displayable API fields."""
from asyncio import Lock, timeout
from collections import deque
from datetime import datetime, timedelta, timezone
from time import monotonic
from urllib.parse import quote
from zoneinfo import ZoneInfo

from homeassistant.util import dt as dt_util

from .api import BetterSTRError

SERVER_ZONE = ZoneInfo("Pacific/Auckland")
POLL_SECONDS = 300
# Leave headroom for property discovery, messages, banners and commands.
EXTRA_READS_PER_MINUTE = 8


def timestamp(raw):
    """BetterSTR uses New Zealand server time for unzoned TV timestamps."""
    if not isinstance(raw, str) or len(raw) < 16:
        return None
    try:
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            zone = SERVER_ZONE
            if dt.replace(tzinfo=zone, fold=0).utcoffset() != dt.replace(tzinfo=zone, fold=1).utcoffset():
                return None
            dt = dt.replace(tzinfo=zone)
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, KeyError, OverflowError):
        return None


def power_fields(power, polled):
    """Pair each report age with the time that specific response arrived."""
    state = power.get("state")
    raw = str(power.get("seconds_ago"))
    age = int(raw) if len(raw) <= 12 and raw.isascii() and raw.isdigit() else None
    check_in = None
    if age is not None:
        try:
            check_in = (datetime.fromisoformat(polled) - timedelta(seconds=age)).isoformat()
        except (ValueError, TypeError, OverflowError):
            age = None
    return {
        "power": state if state in ("on", "standby", "off") else None,
        "seconds_ago": age,
        "check_in": check_in,
        "last_polled": polled,
    }


def snapshot(tv, uuid, polled):
    power = tv.get("power")
    return {
        "property_uuid": uuid,
        "name": tv.get("name") or tv.get("title"),
        "last_seen": timestamp(tv.get("last_seen")),
        "model": tv.get("model"),
        "app_version": tv.get("installed_version"),
        "tier": tv.get("tier"),
        **power_fields(power if isinstance(power, dict) else {}, polled),
    }


def add_detail(record, detail, now):
    """A missing event or failed detail read must not fabricate a power change."""
    record["event_checked_at"] = now
    for field in ("last_power_event", "last_power_event_at", "last_power_event_cause"):
        record.pop(field, None)
    event = detail.get("last_power_event")
    if isinstance(event, dict):
        flag = event.get("on")
        record.update(
            last_power_event=("on" if flag in (True, 1, "1", "on") else
                              "off" if flag in (False, 0, "0", "off") else None),
            last_power_event_at=timestamp(event.get("at")),
            last_power_event_cause=event.get("cause"),
        )
    fields = power_fields(detail, now)
    if fields["power"] is not None:
        record["power"] = fields["power"]
    # A partial detail response must not re-anchor the list age to a later poll.
    if fields["check_in"] is not None:
        for key in ("seconds_ago", "last_polled", "check_in"):
            record[key] = fields[key]
    record["last_seen"] = timestamp(detail.get("last_seen")) or record["last_seen"]


class TVPoller:
    """Serialise periodic and targeted reads for a single credential."""

    def __init__(self, client):
        self.client = client
        self.lock = Lock()
        self.extra_reads = deque()
        self.last_detail = {}
        self.last_manual = {}

    def reserve_read(self):
        now = monotonic()
        while self.extra_reads and now - self.extra_reads[0] >= 60:
            self.extra_reads.popleft()
        if len(self.extra_reads) >= EXTRA_READS_PER_MINUTE:
            return False
        self.extra_reads.append(now)
        return True

    async def read(self, properties, previous, target=None):
        """Read property membership before power details. Caller holds the lock."""
        devices = {}
        unavailable = set()
        for uuid in properties:
            try:
                result = await self.client.request(
                    "/android-tv", params={"property_uuid": uuid, "include": "power"}
                )
                rows = result.get("devices")
                if not isinstance(rows, list) or any(
                    not isinstance(tv, dict) or tv.get("id") is None for tv in rows
                ):
                    raise BetterSTRError("Invalid BetterSTR device list.")
            except BetterSTRError:
                if target is not None:
                    raise
                unavailable.add(uuid)
                for key, old in previous.items():
                    if old["property_uuid"] == uuid:
                        devices.setdefault(key, old)
                continue
            polled = dt_util.utcnow().isoformat()
            for tv in rows:
                key = str(tv["id"])
                record = devices[key] = snapshot(tv, uuid, polled)
                old = previous.get(key, {})
                if old.get("property_uuid") == uuid:
                    for field in ("last_power_event", "last_power_event_at", "last_power_event_cause", "event_checked_at"):
                        if field in old:
                            record[field] = old[field]

        # Oldest detail request first so a large account rotates through its TVs.
        ids = sorted(devices, key=lambda key: self.last_detail.get(key, 0))
        deadline = monotonic() + 6
        for key in ids:
            record = devices[key]
            if record["property_uuid"] in unavailable or (target is not None and key != target):
                continue
            if target is None and monotonic() - self.last_detail.get(key, -POLL_SECONDS) < 60:
                continue
            if monotonic() >= deadline or not self.reserve_read():
                break
            self.last_detail[key] = monotonic()
            try:
                async with timeout(min(5, deadline - monotonic())):
                    detail = await self.client.request(f"/android-tv/{quote(key, safe='')}/power")
            except (BetterSTRError, TimeoutError):
                break
            add_detail(record, detail, dt_util.utcnow().isoformat())
        return devices, unavailable
