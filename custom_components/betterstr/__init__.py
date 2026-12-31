"""Home Assistant integration for the BetterSTR User API."""
import re
from pathlib import Path
from urllib.parse import quote

import voluptuous as vol

from homeassistant.auth.permissions.const import POLICY_CONTROL, POLICY_READ
from homeassistant.helpers import entity_registry as er

from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.helpers import config_validation as cv

from .api import BetterSTR
from .bookings import browse, save
from .coordinator import BetterSTRCoordinator
from .properties import migrate_properties, property_subentries, register_property_devices
from .targets import resolve_target

DOMAIN = "betterstr"
ADMIN_ACTIONS = {"manage_bookings", "create_booking", "modify_booking"}
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.SENSOR, Platform.MEDIA_PLAYER, Platform.CALENDAR]


def positive_integer(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, bool) or not re.fullmatch(r"[0-9]+", str(value)) or int(value) < 1:
        raise vol.Invalid("Enter a positive whole number.")
    return int(value)


BOOKING_OPTIONS = {
    vol.Optional("phone"): cv.string,
    vol.Optional("door_code"): str,
    vol.Optional("notes"): cv.string,
    vol.Optional("status"): vol.In(["accepted", "pending", "cancelled"]),
    vol.Optional("currency"): cv.string,
    vol.Optional("total_amount"): vol.Any(int, float, vol.All(str, vol.Coerce(float))),
    vol.Optional("last_name"): cv.string,
    vol.Optional("email"): vol.All(cv.string, str.strip, vol.Email()),
    vol.Optional("guests"): positive_integer,
    vol.Optional("notify", default=False): cv.boolean,
}
# Picker fields are required by the visual editor. YAML may use legacy IDs.
PROPERTY = {vol.Optional("property_entity"): cv.entity_id, vol.Optional("property_uuid"): cv.string}


async def async_setup(hass, config):
    """Register write actions independently of the number of config entries."""
    await hass.http.async_register_static_paths([
        StaticPathConfig(
            "/betterstr/dashboard-card.js",
            str(Path(__file__).parent / "frontend" / "dashboard-card.js"),
            False,
        ),
    ])

    async def handle(call):
        fields = dict(call.data)
        coordinator, property_uuid = resolve_target(
            hass, fields, message=call.service in ("send_tv_message", "leave_launcher"),
        )
        client = coordinator.client
        action = call.service
        if call.context.user_id and action in ("list_bookings", "cancel_booking"):
            user = await hass.auth.async_get_user(call.context.user_id)
            entity = er.async_get(hass).async_get_entity_id("calendar", DOMAIN, f"{property_uuid}_bookings")
            if not user or not (user.is_admin or (
                entity and user.permissions.check_entity(entity, POLICY_READ)
                and (action == "list_bookings" or user.permissions.check_entity(entity, POLICY_CONTROL))
            )):
                raise HomeAssistantError("Access to this property calendar is required.")
        if action == "manage_bookings":
            return await browse(coordinator, property_uuid, fields)
        if action == "list_bookings":
            reservations = coordinator.data["reservations"]
            if not coordinator.last_update_success or reservations is None:
                raise HomeAssistantError("BetterSTR reservations are temporarily unavailable.")
            return {"reservations": reservations[property_uuid]}
        if action in ("create_booking", "modify_booking", "cancel_booking"):
            response = await save(coordinator, property_uuid, action, fields)
            return response if call.return_response else None
        if action == "leave_launcher":
            if call.context.user_id:
                user = await hass.auth.async_get_user(call.context.user_id)
                if not user or not (user.is_admin or user.permissions.check_entity(
                    call.data["tv_entity"], POLICY_CONTROL
                )):
                    raise HomeAssistantError("Control access to this TV is required.")
            await client.leave_launcher(fields["tv"], fields["minutes"])
            return
        if action == "send_tv_message":
            tv = fields.pop("tv")
            if coordinator.data["devices"].get(tv, {}).get("property_uuid") != property_uuid:
                raise HomeAssistantError("The TV does not belong to the selected property.")
            await client.request(f"/android-tv/{quote(tv, safe='')}/message", "POST", body=fields)
        elif action == "post_emergency_banner":
            payload = await client.request(
                "/android-tv/emergency", "POST", body={**fields, "property_uuid": property_uuid}
            )
            return {"banner_id": payload["broadcast"]["id"]}
        else:
            banner_id = fields["banner_id"]
            payload = await client.request("/android-tv/emergency")
            if not any(
                str(item["id"]) == banner_id and item.get("property_uuid") == property_uuid
                for item in payload.get("broadcasts", [])
            ):
                raise HomeAssistantError("The banner does not belong to the selected property.")
            await client.request(f"/android-tv/emergency/{quote(banner_id, safe='')}", "DELETE")
        return None

    schemas = {
        "list_bookings": PROPERTY,
        "manage_bookings": {
            **PROPERTY, vol.Optional("reservation"): cv.string,
            vol.Optional("start"): cv.string, vol.Optional("end"): cv.string,
        },
        "create_booking": {
            **BOOKING_OPTIONS, **PROPERTY,
            vol.Optional("booking_date"): cv.string,
            vol.Optional("create_only"): cv.boolean,
            vol.Optional("reference"): vol.All(
                cv.string, str.strip, vol.Length(min=1, max=64),
            ),
            vol.Required("first_name"): cv.string,
            vol.Required("check_in"): cv.string,
            vol.Required("check_out"): cv.string,
        },
        "modify_booking": {
            **BOOKING_OPTIONS, **PROPERTY, vol.Required("reservation"): cv.string,
            vol.Optional("first_name"): cv.string, vol.Optional("check_in"): cv.string,
            vol.Optional("check_out"): cv.string,
        },
        "cancel_booking": {**PROPERTY, vol.Required("reservation"): cv.string, vol.Optional("notify", default=False): cv.boolean},
        "leave_launcher": {
            vol.Required("tv_entity"): cv.entity_id,
            vol.Optional("property_uuid"): cv.string,
            vol.Optional("minutes", default=10): vol.All(
                positive_integer, vol.Range(min=1, max=10080),
            ),
        },
        "send_tv_message": {
            vol.Optional("tv_entity"): cv.entity_id,
            vol.Optional("property_uuid"): cv.string, vol.Optional("tv"): cv.string,
            vol.Required("text"): vol.All(cv.string, vol.Length(min=1, max=1000)),
            vol.Optional("title"): cv.string, vol.Optional("popup", default=True): cv.boolean,
            vol.Optional("wake_tv", default=False): cv.boolean,
        },
        "post_emergency_banner": {
            **PROPERTY, vol.Required("message"): vol.All(cv.string, vol.Length(min=1, max=500)),
            vol.Required("expires_at"): cv.string,
        },
        "clear_emergency_banner": {**PROPERTY, vol.Required("banner_id"): cv.string},
    }
    for action, schema in schemas.items():
        response = SupportsResponse.NONE
        if action in ("post_emergency_banner", "list_bookings", "manage_bookings"):
            response = SupportsResponse.ONLY
        elif action in ("create_booking", "modify_booking", "cancel_booking"):
            response = SupportsResponse.OPTIONAL
        if action in ADMIN_ACTIONS:
            async_register_admin_service(
                hass, DOMAIN, action, handle, schema=vol.Schema(schema), supports_response=response
            )
        else:
            hass.services.async_register(
                DOMAIN, action, handle, schema=vol.Schema(schema), supports_response=response
            )
    return True


async def async_setup_entry(hass, entry):
    """Connect the credential and load entities."""
    client = BetterSTR(async_get_clientsession(hass), entry.data["client_id"], entry.data["client_secret"])
    entry.runtime_data = BetterSTRCoordinator(hass, entry, client)
    await entry.runtime_data.async_config_entry_first_refresh()
    register_property_devices(hass, entry, entry.runtime_data)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    original_subentries = {
        uuid: subentry.subentry_id for uuid, subentry in entry.runtime_data.properties.items()
    }

    async def reload_for_property_change(hass, updated_entry):
        updated_subentries = {
            uuid: subentry.subentry_id for uuid, subentry in property_subentries(updated_entry).items()
        }
        if updated_subentries != original_subentries:
            hass.config_entries.async_schedule_reload(updated_entry.entry_id)

    entry.async_on_unload(entry.add_update_listener(reload_for_property_change))
    return True


async def async_migrate_entry(hass, entry):
    """Upgrade an existing account to property subentries in place."""
    if entry.version == 1:
        migrate_properties(hass, entry)
    return entry.version == 2


async def async_unload_entry(hass, entry):
    """Unload entity platforms."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
