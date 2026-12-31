"""Offline TV tests, using the same isolation as test_bookings.py."""
from datetime import datetime, timezone
from types import SimpleNamespace as NS
from unittest import IsolatedAsyncioTestCase, main
from unittest.mock import AsyncMock, Mock, patch
from test_bookings import api, module
import importlib


class Entity:
    enabled = True

    def __init__(self, coordinator):
        self.coordinator = coordinator

    @property
    def available(self):
        return self.coordinator.last_update_success

    async def async_will_remove_from_hass(self):
        pass


clock = Mock()
clock.utcnow.return_value = datetime(2026, 12, 30, 10, 35, tzinfo=timezone.utc)
module("homeassistant.util", dt=clock)
module("homeassistant.helpers.update_coordinator", CoordinatorEntity=Entity,
       DataUpdateCoordinator=object, UpdateFailed=RuntimeError)
module("homeassistant.helpers.device_registry", DeviceInfo=dict)
later = Mock()
module("homeassistant.helpers.event", async_call_later=later)
module("homeassistant.components", __path__=[])
module("homeassistant.components.media_player", MediaPlayerDeviceClass=NS(TV="tv"),
       MediaPlayerEntity=object, MediaPlayerEntityFeature=NS(TURN_ON=1, TURN_OFF=2),
       MediaPlayerState=NS(ON="on", OFF="off"))
status = importlib.import_module("pilot.tv_status")
media = importlib.import_module("pilot.media_player")
coordinator = importlib.import_module("pilot.coordinator")


class TVTests(IsolatedAsyncioTestCase):
    async def test_leave_launcher(self):
        client = api.BetterSTR(Mock(), "test", "test")
        client.request = AsyncMock()
        await client.leave_launcher("tv/1")
        client.request.assert_awaited_once_with("/android-tv/tv%2F1/maintenance", "POST", body={"minutes": 10})
        await client.leave_launcher("2", 30)
        client.request.assert_awaited_with("/android-tv/2/maintenance", "POST", body={"minutes": 30})

    def setUp(self):
        self.row = dict(id=999001, name="Test", model="Box", installed_version="1.2",
                        tier="full", last_seen="2026-12-30 23:33:00",
                        power={"state":"off", "seconds_ago":120})
        self.detail = dict(state="off", seconds_ago=120, last_power_event={
            "on":False, "at":"2026-12-27T10:33:00Z", "cause":"test"})
        self.client = NS(request=AsyncMock())
        self.poller = status.TVPoller(self.client)
        self.co = coordinator.BetterSTRCoordinator.__new__(coordinator.BetterSTRCoordinator)
        self.co.client = self.client
        self.co.tv_poller = self.poller
        self.co.last_update_success = True
        self.co.property_device_ids = {"p":"d"}
        self.co.async_update_listeners = Mock()
        self.co.data = {"devices":{"999001":status.snapshot(self.row,"p","previous")}, "unavailable_tvs":set()}
        self.tv = media.BetterSTRTV(self.co,"999001")
        self.tv.hass = Mock()

    async def test_off_with_recent_checkin(self):
        self.client.request.side_effect = [{"devices":[self.row]}, self.detail]
        await self.tv.async_update()
        attrs = self.tv.extra_state_attributes
        self.assertEqual(self.tv.state, "off")
        self.assertEqual(attrs["betterstr_power"], "off")
        self.assertEqual(attrs["betterstr_last_seen"], "2026-12-30T10:33:00+00:00")
        self.assertEqual(attrs["betterstr_last_polled"], "2026-12-30T10:35:00+00:00")
        self.assertEqual(attrs["betterstr_seconds_ago"], 120)
        self.assertEqual(attrs["betterstr_poll_interval"], 300)
        self.assertEqual(attrs["betterstr_last_power_event"], "off")
        self.assertEqual(attrs["betterstr_last_power_event_at"], "2026-12-27T10:33:00+00:00")
        self.assertEqual(attrs["betterstr_last_power_event_cause"], "test")
        self.assertEqual(self.tv._attr_device_info["model"], "Box")
        self.assertEqual(self.tv._attr_device_info["sw_version"], "1.2")
        self.assertEqual(self.tv._attr_unique_id,"tv_999001")
        self.assertEqual(self.tv._attr_device_info["via_device_id"],"d")
        self.co.async_update_listeners.assert_called_once()
        with self.assertRaises(api.BetterSTRError):
            await self.tv.async_update()
        self.assertEqual(self.client.request.await_count,2)

    def test_report_age_overrides_stale_last_seen(self):
        polled = "2026-12-30T16:56:49+00:00"
        seen = "2026-12-30T15:48:55Z"
        self.row.update(last_seen=seen, power={"state": "off", "seconds_ago": "828"})
        record = status.snapshot(self.row, "p", polled)
        self.co.data["devices"]["999001"] = record
        attrs = self.tv.extra_state_attributes
        self.assertEqual(attrs["betterstr_last_seen"], "2026-12-30T16:43:01+00:00")
        self.assertEqual(attrs["betterstr_api_last_seen"], "2026-12-30T15:48:55+00:00")
        self.assertEqual(attrs["betterstr_seconds_ago"], 828)
        self.assertEqual(self.tv.state, "off")
        status.add_detail(record, {"state": "off", "last_seen": seen}, "2026-12-30T16:56:52Z")
        self.assertEqual(self.tv.extra_state_attributes["betterstr_last_polled"], polled)
        self.assertEqual(self.tv.extra_state_attributes["betterstr_last_seen"], attrs["betterstr_last_seen"])
        status.add_detail(record, dict(self.detail, seconds_ago=0), "2026-12-30T16:57:00Z")
        self.assertEqual(self.tv.extra_state_attributes["betterstr_last_seen"], "2026-12-30T16:57:00+00:00")
        self.assertEqual(self.tv.extra_state_attributes["betterstr_last_power_event"], "off")

    def test_invalid_report_age_falls_back_to_api_time(self):
        for age in (None, -1, True, "bad", "999999999999"):
            self.row["power"]["seconds_ago"] = age
            record = status.snapshot(self.row, "p", "2026-12-30T10:35:00+00:00")
            self.co.data["devices"]["999001"] = record
            self.assertIsNone(self.tv.extra_state_attributes["betterstr_seconds_ago"])
            self.assertEqual(self.tv.extra_state_attributes["betterstr_last_seen"], "2026-12-30T10:33:00+00:00")

    def test_power_and_communication_are_independent(self):
        for power, expected in (("standby","off"),("off","off"),("on","on"),("other",None)):
            data = status.snapshot({"power":{"state":power,"seconds_ago":0}},"p","2026-12-30T10:35:00+00:00")
            self.co.data["devices"]["999001"] = data
            self.assertEqual(self.tv.state, expected)
            self.assertEqual(self.tv.extra_state_attributes["betterstr_seconds_ago"],0)
            self.assertEqual(self.tv.extra_state_attributes["betterstr_last_seen"], "2026-12-30T10:35:00+00:00")
            self.assertIsNone(self.tv.extra_state_attributes["betterstr_api_last_seen"])
            self.assertTrue(self.tv.available)

    def test_timezones(self):
        self.assertEqual(status.timestamp("2026-07-01 12:00:00"),"2026-07-01T00:00:00+00:00")
        self.assertEqual(status.timestamp("2026-07-01T12:00:00+02:00"),"2026-07-01T10:00:00+00:00")
        for value in (None,"bad","2026-09-27 02:15:00","2026-04-05 02:15:00"):
            self.assertIsNone(status.timestamp(value))

    async def test_failed_poll_preserves_timestamps(self):
        self.client.request.side_effect = api.BetterSTRError("rate limit",429)
        devices, failed = await self.poller.read(["p"],self.co.data["devices"])
        self.co.data.update(devices=devices,unavailable_tvs=failed)
        self.assertFalse(self.tv.available)
        self.assertEqual(self.tv.extra_state_attributes["betterstr_last_polled"],"previous")

    async def test_detail_failure_keeps_list_data(self):
        self.client.request.side_effect = [{"devices":[self.row]},api.BetterSTRError("error")]
        await self.tv.async_update()
        self.assertTrue(self.tv.available)
        self.assertIsNone(self.tv.extra_state_attributes["betterstr_last_power_event"])
        self.assertEqual(self.tv.extra_state_attributes["betterstr_last_seen"],"2026-12-30T10:33:00+00:00")

    async def test_limit_and_rotation(self):
        rows=[dict(self.row,id=i) for i in range(10)]
        self.client.request.side_effect = lambda path, **kw: {"devices":rows} if path=="/android-tv" else self.detail
        with patch.object(status,"monotonic",return_value=100):
            first,_ = await self.poller.read(["p"],{})
            self.assertEqual(self.client.request.await_count,9)
            self.assertNotIn("event_checked_at",first["9"])
        with patch.object(status,"monotonic",return_value=400):
            second,_ = await self.poller.read(["p"],first)
            self.assertIn("event_checked_at",second["9"])
            self.assertIn("event_checked_at",second["7"])

    async def test_command_is_queued_and_followup_coalesced(self):
        later.reset_mock()
        await self.tv.async_turn_on()
        self.assertEqual(self.tv.state,"off")
        self.client.request.assert_awaited_with("/android-tv/999001/power","POST",body={"state":"on"})
        self.assertEqual(later.call_args.args[1],60)
        await self.tv.async_turn_off()
        self.assertEqual(later.return_value.call_count,1)
        await self.tv.async_will_remove_from_hass()
        self.assertEqual(later.return_value.call_count,2)


if __name__ == "__main__":
    main()
