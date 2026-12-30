"""Expose BetterSTR reservations as property calendars."""
from asyncio import Lock
from datetime import datetime
from time import monotonic
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from homeassistant.components.calendar import (
    CalendarEntity,
    CalendarEntityFeature,
    CalendarEvent,
    CalendarEventStatus,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .bookings import editable, local_time, save
from .coordinator import booking_time


async def async_setup_entry(hass, entry, async_add_entities):
    """Create one booking calendar for each selected property."""
    coordinator = entry.runtime_data
    for uuid, subentry in coordinator.properties.items():
        async_add_entities(
            [BetterSTRCalendar(coordinator, uuid)], config_subentry_id=subentry.subentry_id,
        )


class BetterSTRCalendar(CoordinatorEntity, CalendarEntity):
    """A view of BetterSTR bookings with write-back for manual bookings."""

    _attr_has_entity_name = True
    _attr_name = "Bookings"
    _attr_supported_features = (
        CalendarEntityFeature.CREATE_EVENT
        | CalendarEntityFeature.UPDATE_EVENT
        | CalendarEntityFeature.DELETE_EVENT
    )

    def __init__(self, coordinator, property_uuid):
        super().__init__(coordinator)
        self.property_uuid = property_uuid
        self._attr_unique_id = f"{property_uuid}_bookings"
        property_data = coordinator.data["properties"].get(property_uuid, {})
        self._attr_device_info = DeviceInfo(
            identifiers={("betterstr", property_uuid)},
            name=property_data.get("name", property_uuid),
            manufacturer="BetterSTR",
        )
        self._range_lock = Lock()
        self._range_cache = None

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.coordinator.calendar_listeners[self.property_uuid] = self.async_update_event_listeners
        self.async_on_remove(lambda: self.coordinator.calendar_listeners.pop(self.property_uuid, None))

    @property
    def extra_state_attributes(self):
        prop = self.coordinator.data["properties"].get(self.property_uuid, {})
        return {"betterstr_property_uuid": self.property_uuid, "betterstr_timezone": prop.get("timezone_iana")}

    @property
    def available(self):
        return (super().available and self.property_uuid in self.coordinator.data["properties"]
                and self.coordinator.data["reservations"] is not None)

    @property
    def event(self):
        """Return the active or next accepted stay for calendar entity state."""
        data = self.coordinator.data
        property_data = data["properties"].get(self.property_uuid, {})
        bookings = (data["reservations"] or {}).get(self.property_uuid, [])
        events = (self._as_event(row, property_data) for row in bookings)
        now = dt_util.utcnow()
        return min(
            (event for event in events if event and event.end > now),
            key=lambda event: event.start,
            default=None,
        )

    def _property_data(self):
        property_data = self.coordinator.data["properties"].get(self.property_uuid)
        if not property_data:
            raise HomeAssistantError("This BetterSTR property is unavailable.")
        return property_data

    @staticmethod
    def _timezone(property_data):
        try:
            return ZoneInfo(property_data["timezone_iana"])
        except (KeyError, TypeError, ValueError, ZoneInfoNotFoundError) as err:
            raise HomeAssistantError("BetterSTR did not provide a valid property time zone.") from err

    @staticmethod
    def _as_event(row, property_data):
        start = booking_time(row.get("arrival_date"), property_data)
        end = booking_time(row.get("departure_date"), property_data)
        if not start or not end or dt_util.as_utc(start) >= dt_util.as_utc(end):
            return None
        start, end = dt_util.as_utc(start), dt_util.as_utc(end)
        reservation_id = str(row.get("id") or "")
        manual = editable(row)
        return CalendarEvent(
            start=start,
            end=end,
            summary=(row.get("guest_name") or "BetterSTR booking") if manual else "BetterSTR booking",
            uid=reservation_id if manual else None,
            status={
                "accepted": CalendarEventStatus.CONFIRMED,
                "pending": CalendarEventStatus.TENTATIVE,
            }.get(row.get("status")),
        )

    async def async_get_events(self, hass, start_date, end_date):
        """Fetch bookings overlapping the visible range, including past stays."""
        property_data = self._property_data()
        zone = self._timezone(property_data)
        start_date, end_date = dt_util.as_utc(start_date), dt_util.as_utc(end_date)
        key = (start_date.astimezone(zone).date(), end_date.astimezone(zone).date())
        async with self._range_lock:
            cache = self._range_cache
            revision = self.coordinator.booking_revisions[self.property_uuid]
            if cache is not None and cache[0] == (key, revision) and monotonic() < cache[1]:
                events = cache[2]
            else:
                events = []
                async for row in self.coordinator.client.reservations(
                    property_uuid=self.property_uuid,
                    checkout_from=key[0].isoformat(),
                    checkin_to=key[1].isoformat(),
                ):
                    if row.get("status") == "cancelled":
                        continue
                    if (row.get("property") or {}).get("uuid") != self.property_uuid:
                        continue
                    event = self._as_event(row, property_data)
                    if event is not None:
                        events.append(event)
                events.sort(key=lambda event: (event.start, event.end))
                self._range_cache = ((key, revision), monotonic() + 45, events)
        return [event for event in events if event.start < end_date and event.end > start_date]

    def _booking_fields(self, event):
        if event.get("rrule"):
            raise HomeAssistantError("Create a separate timed event for each BetterSTR booking.")
        start, end = event.get("dtstart"), event.get("dtend")
        if not isinstance(start, datetime) or not isinstance(end, datetime):
            raise HomeAssistantError("Set explicit check-in and checkout times.")
        if start.utcoffset() is None or end.utcoffset() is None:
            raise HomeAssistantError("The calendar must supply time-zone-aware dates.")
        zone = self._timezone(self._property_data())
        check_in = local_time(start.isoformat(), zone)
        check_out = local_time(end.isoformat(), zone)
        if check_out <= check_in:
            raise HomeAssistantError("Checkout must be after check-in in the property's time zone.")
        name = event.get("summary", "").strip()
        if not name:
            raise HomeAssistantError("Enter the guest name as the calendar event title.")
        return {"first_name": name, "check_in": check_in, "check_out": check_out, "notify": False}

    @staticmethod
    def _check_single(uid, recurrence_id, recurrence_range):
        if not uid or not uid.startswith("manual_") or recurrence_id or recurrence_range:
            raise HomeAssistantError("Only individual manual bookings can be changed.")

    async def async_create_event(self, **kwargs):
        await save(self.coordinator, self.property_uuid, "create_booking", self._booking_fields(kwargs))

    async def async_update_event(self, uid, event, recurrence_id=None, recurrence_range=None):
        self._check_single(uid, recurrence_id, recurrence_range)
        fields = self._booking_fields(event)
        fields["_calendar_title"] = fields.pop("first_name")
        await save(self.coordinator, self.property_uuid, "modify_booking", {"reservation": uid, **fields})

    async def async_delete_event(self, uid, recurrence_id=None, recurrence_range=None):
        self._check_single(uid, recurrence_id, recurrence_range)
        await save(self.coordinator, self.property_uuid, "cancel_booking", {"reservation": uid})
