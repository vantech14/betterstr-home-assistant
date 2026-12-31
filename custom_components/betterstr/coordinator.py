"""Poll selected BetterSTR properties, reservations and TVs."""
from asyncio import Lock
from datetime import datetime, timedelta
from logging import getLogger
from time import monotonic

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import BetterSTRError
from .tv_status import POLL_SECONDS, TVPoller
from .properties import property_subentries

LOGGER = getLogger(__name__)


def booking_time(value, property_data):
    """Interpret dates from the API in the property's time zone."""
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            zone = property_data.get("_zone")
            if zone is None:
                return None
            parsed = parsed.replace(tzinfo=zone)
        return parsed
    except (ValueError, TypeError):
        return None


class BetterSTRCoordinator(DataUpdateCoordinator):
    """Share a single poll across entities for a BetterSTR credential."""

    def __init__(self, hass, entry, client):
        super().__init__(
            hass, LOGGER, config_entry=entry, name="BetterSTR",
            update_interval=timedelta(seconds=POLL_SECONDS),
        )
        self.client = client
        self.tv_poller = TVPoller(client)
        self.properties = property_subentries(entry)
        self.selected = self.properties.keys()
        self.property_device_ids = {}
        self.booking_revisions = dict.fromkeys(self.selected, 0)
        self.calendar_listeners = {}
        self.booking_lock = Lock()
        self.uncertain_creates = {}
        self.known_bookings = None

    async def _async_update_data(self):
        try:
            properties = {
                p["uuid"]: dict(p) for p in (await self.client.request("/properties"))["properties"]
                if p["uuid"] in self.selected
            }
        except BetterSTRError as err:
            raise UpdateFailed(str(err)) from err

        # Resolve each distinct zone once per update. HA caches loaded zones.
        zones = {}
        for prop in properties.values():
            name = prop.get("timezone_iana")
            prop["_zone"] = None
            if isinstance(name, str) and name:
                if name not in zones:
                    zones[name] = await dt_util.async_get_time_zone(name)
                prop["_zone"] = zones[name]

        reservations = None
        try:
            rows_by_property = {uuid: [] for uuid in properties}
            async for row in self.client.reservations(
                status="accepted", checkout_from=(dt_util.utcnow() - timedelta(days=1)).date().isoformat(),
            ):
                uuid = (row.get("property") or {}).get("uuid")
                if uuid in rows_by_property:
                    # Keep only the fields needed for automation.
                    rows_by_property[uuid].append({
                        field: row.get(field) for field in ("id", "arrival_date", "departure_date")
                    })
            reservations = rows_by_property
        except BetterSTRError as err:
            LOGGER.debug("BetterSTR reservation poll failed: %s", err)

        previous = self.data or {}
        async with self.tv_poller.lock:
            devices, unavailable_tvs = await self.tv_poller.read(properties, previous.get("devices", {}))

        if reservations is not None:
            known = {(uuid, row["id"]) for uuid, rows in reservations.items() for row in rows if row["id"]}
            if self.known_bookings is not None:
                for uuid, booking_id in sorted(known - self.known_bookings):
                    if uuid not in previous.get("properties", {}):
                        continue
                    self.hass.bus.async_fire("betterstr_new_booking", {
                        "property_uuid": uuid, "reservation_id": booking_id,
                    })
            self.known_bookings = known
        return {
            "properties": properties,
            "reservations": reservations,
            "devices": devices,
            "unavailable_tvs": unavailable_tvs,
        }

    async def async_refresh_tv(self, tv_id):
        """Refresh one TV without polling bookings or delaying the normal schedule."""
        poller = self.tv_poller
        async with poller.lock:
            current = self.data["devices"]
            if not self.last_update_success or tv_id not in current:
                raise BetterSTRError("TV unavailable. Wait for the next account refresh.")
            uuid = current[tv_id]["property_uuid"]
            if monotonic() - poller.last_manual.get(tv_id, -15) < 15 or not poller.reserve_read():
                raise BetterSTRError("Please wait before refreshing the TV again.")
            poller.last_manual[tv_id] = monotonic()
            devices, _ = await poller.read([uuid], current, target=tv_id)
            if tv_id not in devices:
                raise BetterSTRError("TV no longer listed at this property.")
            current[tv_id] = devices[tv_id]
            self.async_update_listeners()
