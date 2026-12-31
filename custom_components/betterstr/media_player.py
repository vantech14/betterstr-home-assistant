"""BetterSTR TV power entities."""
from urllib.parse import quote

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass, MediaPlayerEntity, MediaPlayerEntityFeature, MediaPlayerState,
)
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_call_later
from homeassistant.exceptions import HomeAssistantError

from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .properties import move_device_to_property
from .tv_status import POLL_SECONDS


async def async_setup_entry(hass, entry, async_add_entities):
    """Discover TVs when BetterSTR first reports them."""
    coordinator = entry.runtime_data
    added = {}
    registry = dr.async_get(hass)

    @callback
    def discover():
        if any(added[tv] != info["property_uuid"] for tv, info in coordinator.data["devices"].items() if tv in added):
            hass.config_entries.async_schedule_reload(entry.entry_id)
            return
        ids = coordinator.data["devices"].keys() - added.keys()
        if not ids:
            return
        existing = {
            identifier: device
            for device in dr.async_entries_for_config_entry(registry, entry.entry_id)
            for domain, identifier in device.identifiers if domain == "betterstr"
        }
        for tv_id in sorted(ids):
            uuid = coordinator.data["devices"][tv_id]["property_uuid"]
            subentry_id = coordinator.properties[uuid].subentry_id
            if device := existing.get(f"tv_{tv_id}"):
                move_device_to_property(hass, device, subentry_id)
            async_add_entities([BetterSTRTV(coordinator, tv_id)], config_subentry_id=subentry_id)
            added[tv_id] = uuid

    entry.async_on_unload(coordinator.async_add_listener(discover))
    discover()


class BetterSTRTV(CoordinatorEntity, MediaPlayerEntity):
    """Show the TV's reported power state and queue power commands."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_device_class = MediaPlayerDeviceClass.TV
    _attr_supported_features = MediaPlayerEntityFeature.TURN_ON | MediaPlayerEntityFeature.TURN_OFF

    def __init__(self, coordinator, tv_id):
        super().__init__(coordinator)
        self.tv_id = tv_id
        self._cancel_check = None
        tv = coordinator.data["devices"][tv_id]
        self._attr_unique_id = f"tv_{tv_id}"
        self._attr_device_info = DeviceInfo(
            identifiers={("betterstr", self._attr_unique_id)},
            name=tv["name"] or "BetterSTR TV", manufacturer="BetterSTR",
            model=tv.get("model"), sw_version=tv.get("app_version"),
            via_device_id=coordinator.property_device_ids[tv["property_uuid"]],
        )

    @property
    def available(self):
        data = self.coordinator.data
        tv = data["devices"].get(self.tv_id)
        return super().available and tv is not None and tv["property_uuid"] not in data["unavailable_tvs"]

    @property
    def state(self):
        power = self.coordinator.data["devices"].get(self.tv_id, {}).get("power")
        return {
            "on": MediaPlayerState.ON, "off": MediaPlayerState.OFF,
            "standby": MediaPlayerState.OFF,
        }.get(power)

    @property
    def extra_state_attributes(self):
        tv = self.coordinator.data["devices"].get(self.tv_id, {})
        fields = (
            "power", "seconds_ago", "last_polled", "app_version", "model",
            "tier", "last_power_event", "last_power_event_at", "last_power_event_cause",
            "event_checked_at",
        )
        return {
            "betterstr_tv_id": self.tv_id,
            "betterstr_property_uuid": tv.get("property_uuid"),
            "betterstr_poll_interval": POLL_SECONDS,
            "betterstr_last_seen": tv.get("check_in") or tv.get("last_seen"),
            "betterstr_api_last_seen": tv.get("last_seen"),
            **{f"betterstr_{key}": tv.get(key) for key in fields},
        }

    async def async_update(self):
        """Handle homeassistant.update_entity for this media player."""
        if self.enabled:
            await self.coordinator.async_refresh_tv(self.tv_id)

    async def async_will_remove_from_hass(self):
        if self._cancel_check:
            self._cancel_check()
            self._cancel_check = None
        await super().async_will_remove_from_hass()

    async def _check_after_command(self, _now):
        self._cancel_check = None
        try:
            await self.coordinator.async_refresh_tv(self.tv_id)
        except HomeAssistantError:
            # The command is already queued. Let the regular poll recover.
            return

    async def _set_power(self, state):
        await self.coordinator.client.request(
            f"/android-tv/{quote(self.tv_id, safe='')}/power", "POST", body={"state": state}
        )
        # Coalesce repeated commands and never assume the queued state was applied.
        if self._cancel_check:
            self._cancel_check()
        self._cancel_check = async_call_later(self.hass, 60, self._check_after_command)

    async def async_turn_on(self):
        await self._set_power("on")

    async def async_turn_off(self):
        await self._set_power("off")
