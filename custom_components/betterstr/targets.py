"""Translate HA action selectors without relying on names or state attributes."""
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er


def resolve_target(hass, fields, *, message=False):
    """Consume targeting fields and leave only BetterSTR request data in fields."""
    entries = list(hass.config_entries.async_loaded_entries("betterstr"))
    uuid = fields.pop("property_uuid", None)
    entity_id = fields.pop("tv_entity" if message else "property_entity", None)
    selected = None
    if entity_id is not None:
        domain = "media_player" if message else "calendar"
        entity = er.async_get(hass).async_get(entity_id)
        if (not entity or entity.platform != "betterstr" or entity.disabled_by is not None
                or not entity_id.startswith(domain + ".")):
            raise HomeAssistantError(f"Select an enabled BetterSTR {domain} entity.")
        selected = next((e for e in entries if e.entry_id == entity.config_entry_id), None)
        if selected is None:
            raise HomeAssistantError("The selected BetterSTR account is not loaded.")
        coordinator = selected.runtime_data
        prop = next((key for key, sub in coordinator.properties.items()
                     if sub.subentry_id == entity.config_subentry_id), None)
        if not prop or (uuid is not None and prop != uuid):
            raise HomeAssistantError("The selected entity and property do not match.")
        uuid = prop
        if message:
            tv = entity.unique_id.removeprefix("tv_")
            if (not tv or entity.unique_id != f"tv_{tv}" or fields.get("tv", tv) != tv
                    or not coordinator.last_update_success or uuid in coordinator.data["unavailable_tvs"]
                    or coordinator.data["devices"].get(tv, {}).get("property_uuid") != uuid):
                raise HomeAssistantError("The selected TV is unavailable or has changed property.")
            fields["tv"] = tv
        elif entity.unique_id != f"{uuid}_bookings":
            raise HomeAssistantError("Select the property's BetterSTR bookings calendar.")

    if message and not fields.get("tv"):
        raise HomeAssistantError("Select a BetterSTR TV.")
    candidates = [e for e in entries if uuid in e.runtime_data.data["properties"]]
    if not candidates or (selected is not None and selected not in candidates):
        raise HomeAssistantError("Select a property in a loaded BetterSTR integration.")
    if len(candidates) != 1:
        raise HomeAssistantError("This property is selected in more than one BetterSTR entry.")
    return candidates[0].runtime_data, uuid
