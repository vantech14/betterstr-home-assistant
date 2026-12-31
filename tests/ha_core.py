"""Run separately with Home Assistant installed, outside the offline stub suite."""
import asyncio
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, main
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.util import dt as dt_util

from custom_components import betterstr
from custom_components.betterstr.bookings import prepare
from custom_components.betterstr.calendar import BetterSTRCalendar
from custom_components.betterstr.coordinator import BetterSTRCoordinator
from custom_components.betterstr.sensor import BookingTimestamp


class BookingAccessTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.hass = HomeAssistant(directory.name)
        self.hass.http = AsyncMock()
        self.hass.auth = Mock()
        self.user = SimpleNamespace(is_admin=False)
        self.hass.auth.async_get_user = AsyncMock(return_value=self.user)
        self.client = AsyncMock()
        self.client.reservation_for_property.return_value = ("path", {
            "id": "manual_test", "status": "accepted", "door_code": "0042",
        })
        coordinator = SimpleNamespace(client=self.client)
        target = patch.object(betterstr, "resolve_target", return_value=(coordinator, "p"))
        self.resolve = target.start()
        self.addCleanup(target.stop)
        await betterstr.async_setup(self.hass, {})

    async def call(self, service, **data):
        return await self.hass.services.async_call(
            "betterstr", service, {"property_uuid": "p", **data},
            blocking=True, return_response=True, context=Context(user_id="user"),
        )

    async def test_non_admin_blocked_before_lookup(self):
        for name, data in (
            ("manage_bookings", {"reservation": "manual_test"}),
            ("create_booking", {"door_code": "0042", "first_name": "Test",
                                "check_in": "2027-01-03", "check_out": "2027-01-04"}),
            ("modify_booking", {"reservation": "manual_test", "door_code": "0042"}),
        ):
            with self.subTest(service=name), self.assertRaises(Unauthorized):
                await self.call(name, **data)
        self.resolve.assert_not_called()

    async def test_admin_gets_details_without_code(self):
        self.user.is_admin = True
        result = await self.call("manage_bookings", reservation="manual_test")
        self.assertEqual(result["reservation"]["id"], "manual_test")
        self.assertNotIn("door_code", result["reservation"])


class PropertyZoneTests(IsolatedAsyncioTestCase):
    async def test_resolved_zones_and_changes(self):
        async def reservations(**kwargs):
            yield {"id": "manual_test", "property": {"uuid": "p"},
                   "arrival_date": "2099-07-12 15:00", "departure_date": "2099-07-15 10:00",
                   "door_code": "0042"}

        props = [{"uuid": key, "timezone_iana": "Europe/Zagreb"} for key in ("p", "q")]
        props.append({"uuid": "bad", "timezone_iana": "Invalid/Missing"})
        client = SimpleNamespace(request=AsyncMock(return_value={"properties": props}),
                                 reservations=reservations)
        poller = SimpleNamespace(lock=asyncio.Lock(), read=AsyncMock(return_value=({}, set())))
        co = SimpleNamespace(client=client, selected={"p", "q", "bad"}, tv_poller=poller,
                             data={}, known_bookings=None, last_update_success=True)
        with patch.object(dt_util, "async_get_time_zone", wraps=dt_util.async_get_time_zone) as load:
            co.data = await BetterSTRCoordinator._async_update_data(co)
            self.assertEqual(load.await_count, 2)
            self.assertNotIn("door_code", co.data["reservations"]["p"][0])
            self.assertIsNone(co.data["properties"]["bad"]["_zone"])
            with self.assertRaises(HomeAssistantError):
                prepare({"check_in": "2099-07-12 15:00"}, co.data["properties"]["bad"])
            calendar = BetterSTRCalendar(co, "p")
            sensor = BookingTimestamp(co, "p", "arrival_date", "Arrival")
            self.assertEqual(calendar.event.start.hour, 13)
            self.assertEqual(sensor.native_value.hour, 15)
            self.assertEqual(dt_util.as_utc(sensor.native_value), calendar.event.start)
            self.assertEqual(load.await_count, 2)
            props[0]["timezone_iana"] = "UTC"
            co.data = await BetterSTRCoordinator._async_update_data(co)
            self.assertEqual(calendar.event.start.hour, 15)
            self.assertEqual(dt_util.as_utc(sensor.native_value), calendar.event.start)


if __name__ == "__main__":
    main()
