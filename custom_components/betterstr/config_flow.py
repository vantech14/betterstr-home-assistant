"""Set up and reauthenticate a BetterSTR account."""
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import selector

from .api import BetterSTR, BetterSTRError
from .properties import PROPERTY_SUBENTRY, property_subentries, property_subentry

DOMAIN = "betterstr"
CREDENTIALS = vol.Schema({
    vol.Required("client_id"): str,
    vol.Required("client_secret"): selector.TextSelector(
        selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
    ),
})


def property_schema(properties, *, multiple=False):
    """Build a selector from properties accessible to the credential."""
    choices = [{"value": p["uuid"], "label": p["name"]} for p in properties]
    return vol.Schema({
        vol.Required("properties" if multiple else "property_uuid"): selector.SelectSelector(
            selector.SelectSelectorConfig(options=choices, multiple=multiple)
        ),
    })


async def available_properties(hass, credentials):
    """Read the properties available to an existing account credential."""
    client = BetterSTR(
        async_get_clientsession(hass), credentials["client_id"], credentials["client_secret"],
    )
    return (await client.request("/properties"))["properties"]


def other_properties(hass, current=None):
    """Property identifiers are global in the entity registry."""
    return {uuid for entry in hass.config_entries.async_entries(DOMAIN)
            if entry is not current for uuid in property_subentries(entry)}


class BetterSTRConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Connect an API credential and select properties."""

    VERSION = 2

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry):
        return {PROPERTY_SUBENTRY: BetterSTRPropertyFlow}

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                self.properties = await available_properties(self.hass, user_input)
            except ConfigEntryAuthFailed:
                errors["base"] = "invalid_auth"
            except BetterSTRError:
                errors["base"] = "cannot_connect"
            else:
                if self.properties:
                    await self.async_set_unique_id(user_input["client_id"])
                    self._abort_if_unique_id_configured()
                    self.credentials = user_input
                    return await self.async_step_properties()
                errors["base"] = "no_properties"
        return self.async_show_form(step_id="user", data_schema=CREDENTIALS, errors=errors)

    async def async_step_properties(self, user_input=None):
        errors = {}
        if user_input is not None:
            selected = list(dict.fromkeys(user_input["properties"]))
            names = {p["uuid"]: p["name"] for p in self.properties}
            if not selected:
                errors["base"] = "no_selection"
            elif set(selected) & other_properties(self.hass):
                return self.async_abort(reason="already_configured")
            elif not set(selected) <= names.keys():
                errors["base"] = "missing_properties"
            else:
                return self.async_create_entry(
                    title="BetterSTR", data=self.credentials,
                    subentries=[property_subentry(uuid, names[uuid]) for uuid in selected],
                )
        return self.async_show_form(
            step_id="properties", data_schema=property_schema(self.properties, multiple=True), errors=errors,
        )

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        errors = {}
        if user_input is not None:
            entry = self._get_reauth_entry()
            try:
                properties = await available_properties(self.hass, user_input)
            except ConfigEntryAuthFailed:
                errors["base"] = "invalid_auth"
            except BetterSTRError:
                errors["base"] = "cannot_connect"
            else:
                if property_subentries(entry).keys() <= {p["uuid"] for p in properties}:
                    await self.async_set_unique_id(user_input["client_id"])
                    if self.unique_id != entry.unique_id:
                        self._abort_if_unique_id_configured()
                    result = self.async_update_and_abort(
                        entry, data_updates=user_input, unique_id=self.unique_id,
                    )
                    self.hass.config_entries.async_schedule_reload(entry.entry_id)
                    return result
                errors["base"] = "missing_properties"
        return self.async_show_form(step_id="reauth_confirm", data_schema=CREDENTIALS, errors=errors)


class BetterSTRPropertyFlow(config_entries.ConfigSubentryFlow):
    """Add another property to the same BetterSTR account."""

    async def async_step_user(self, user_input=None):
        entry = self._get_entry()
        try:
            properties = await available_properties(self.hass, entry.data)
        except ConfigEntryAuthFailed:
            return self.async_abort(reason="invalid_auth")
        except BetterSTRError:
            return self.async_abort(reason="cannot_connect")

        configured = property_subentries(entry).keys() | other_properties(self.hass, entry)
        choices = [p for p in properties if p["uuid"] not in configured]
        if not choices:
            return self.async_abort(reason="no_unconfigured_properties")
        errors = {}
        if user_input is not None:
            uuid = user_input["property_uuid"]
            for choice in choices:
                if choice["uuid"] == uuid:
                    return self.async_create_entry(
                        title=choice["name"], data={"property_uuid": uuid}, unique_id=uuid,
                    )
            errors["base"] = "missing_properties"
        return self.async_show_form(step_id="user", data_schema=property_schema(choices), errors=errors)
