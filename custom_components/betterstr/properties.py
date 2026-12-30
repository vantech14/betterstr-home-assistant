"""Property subentries and device registry migrations."""
from types import MappingProxyType

from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr, entity_registry as er

DOMAIN = "betterstr"
PROPERTY_SUBENTRY = "property"


def property_subentry(uuid, name):
    """Describe a property independently of the account credential."""
    return {
        "data": {"property_uuid": uuid}, "subentry_type": PROPERTY_SUBENTRY,
        "title": name, "unique_id": uuid,
    }


def property_subentries(entry):
    """Index the account's property subentries by BetterSTR UUID."""
    return {
        subentry.data["property_uuid"]: subentry
        for subentry in entry.get_subentries_of_type(PROPERTY_SUBENTRY)
    }


@callback
def migrate_properties(hass, entry):
    """Keep the original account and turn its selected properties into subentries."""
    data = dict(entry.data)
    previous = data.pop("properties", [])
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    names = {
        identifier: device.name_by_user or device.name
        for device in devices
        for domain, identifier in device.identifiers
        if domain == DOMAIN
    }
    configured = property_subentries(entry)
    for uuid in dict.fromkeys(previous):
        if uuid in configured:
            continue
        descriptor = property_subentry(uuid, names.get(uuid) or uuid)
        descriptor["data"] = MappingProxyType(descriptor["data"])
        hass.config_entries.async_add_subentry(entry, ConfigSubentry(**descriptor))
    hass.config_entries.async_update_entry(entry, data=data, version=2)


@callback
def move_device_to_property(hass, device, subentry_id):
    """Move a registered device and its existing entities without changing IDs."""
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    if device.config_subentry_id != subentry_id:
        devices.async_update_device(device.id, new_config_subentry_id=subentry_id)
    for entity in er.async_entries_for_device(entities, device.id, include_disabled_entities=True):
        if entity.config_entry_id == device.config_entry_id and entity.config_subentry_id != subentry_id:
            entities.async_update_entity(entity.entity_id, config_subentry_id=subentry_id)


@callback
def register_property_devices(hass, entry, coordinator):
    """Register properties first and preserve linkage for already known TVs."""
    registry = dr.async_get(hass)
    existing = dr.async_entries_for_config_entry(registry, entry.entry_id)
    by_identifier = {
        identifier: device for device in existing for domain, identifier in device.identifiers
        if domain == DOMAIN
    }
    for uuid, subentry in coordinator.properties.items():
        name = coordinator.data["properties"].get(uuid, {}).get("name") or subentry.title
        if subentry.title == uuid and name != uuid:
            hass.config_entries.async_update_subentry(entry, subentry, title=name)
        if device := by_identifier.get(uuid):
            move_device_to_property(hass, device, subentry.subentry_id)
        property_device = registry.async_get_or_create(
            config_entry_id=entry.entry_id,
            config_subentry_id=subentry.subentry_id,
            identifiers={(DOMAIN, uuid)},
            name=name,
            manufacturer="BetterSTR",
        )
        coordinator.property_device_ids[uuid] = property_device.id

    subentry_by_device_id = {
        device_id: coordinator.properties[uuid].subentry_id
        for uuid, device_id in coordinator.property_device_ids.items()
    }
    for device in existing:
        if subentry_id := subentry_by_device_id.get(device.via_device_id):
            move_device_to_property(hass, device, subentry_id)
