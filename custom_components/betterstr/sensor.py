"""Upcoming arrival and departure timestamps."""
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .coordinator import booking_time


async def async_setup_entry(hass, entry, async_add_entities):
    """Add two timestamp sensors for each selected property."""
    coordinator = entry.runtime_data
    for uuid, subentry in coordinator.properties.items():
        async_add_entities(
            [BookingTimestamp(coordinator, uuid, field, name)
             for field, name in (("arrival_date", "Next arrival"), ("departure_date", "Next departure"))],
            config_subentry_id=subentry.subentry_id,
        )


class BookingTimestamp(CoordinatorEntity, SensorEntity):
    """Expose the next scheduled time without guest details."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator, uuid, field, name):
        super().__init__(coordinator)
        self.uuid = uuid
        self.field = field
        self._attr_name = name
        self._attr_unique_id = f"{uuid}_{field}"
        property_data = coordinator.data["properties"].get(uuid, {})
        self._attr_device_info = DeviceInfo(
            identifiers={("betterstr", uuid)}, name=property_data.get("name", uuid),
            manufacturer="BetterSTR",
        )

    @property
    def available(self):
        data = self.coordinator.data
        return super().available and data["reservations"] is not None and self.uuid in data["properties"]

    @property
    def native_value(self):
        data = self.coordinator.data
        now = dt_util.utcnow()
        values = (
            booking_time(row[self.field], data["properties"][self.uuid])
            for row in (data["reservations"] or {}).get(self.uuid, [])
        )
        return min((value for value in values if value is not None and value >= now), default=None)
