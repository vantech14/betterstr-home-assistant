"""Offline contract tests. Mock HA and HTTP, load the actual integration modules."""
import asyncio
from datetime import datetime
import importlib
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace as NS
import unittest
from unittest.mock import Mock, AsyncMock
from zoneinfo import ZoneInfo


def module(name, **kwargs):
    obj = sys.modules[name] = ModuleType(name)
    vars(obj).update(kwargs)
    return obj


root = Path(__file__).resolve().parents[1] / 'custom_components' / 'betterstr'
module('pilot', __path__=[str(root)])
module('homeassistant', __path__=[])
module('homeassistant.exceptions', HomeAssistantError=ValueError, ConfigEntryAuthFailed=PermissionError)
module('homeassistant.config_entries', ConfigSubentry=NS)
module('homeassistant.core', callback=lambda fn: fn)
helpers = module('homeassistant.helpers', device_registry=Mock(), entity_registry=Mock())
module('aiohttp', BasicAuth=Mock(), ClientError=OSError, ClientTimeout=Mock())
api = importlib.import_module('pilot.api')
b = importlib.import_module('pilot.bookings')
properties = importlib.import_module('pilot.properties')
prop = {'timezone_iana':'Europe/Zagreb', '_zone':ZoneInfo('Europe/Zagreb')}
row = dict(id='manual_u1_test', property={'uuid':'p'}, status='accepted',
           arrival_date='2027-07-12 15:00:00', departure_date='2027-07-15 10:00:00',
           guest_name='Example', door_code='0001', guide_url='private')
create = dict(first_name='Example', check_in='2027-07-12T13:00:00Z', check_out='2027-07-15 10:00')


class BookingTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = api.BetterSTR(Mock(), 'test', 'test')
        self.http = self.client.request = AsyncMock(return_value={'reservation':row,'created':True})
        self.co = NS(client=self.client, booking_lock=asyncio.Lock(), uncertain_creates={}, booking_revisions={'p':0},
                     data={'properties':{'p':prop},'reservations':{}},last_update_success=True,
                     calendar_listeners={'p':Mock()},async_request_refresh=AsyncMock())

    async def test_create(self):
        result = await b.save(self.co,'p','create_booking',create)
        data = self.http.call_args.kwargs['body']
        self.assertRegex(data['reference'],'^ha-[0-9a-f]{32}$')
        self.assertEqual(data['check_in'],'2027-07-12 15:00')
        self.assertFalse(data['notify'])
        self.assertNotIn('email',data)
        self.assertNotIn('door_code',result)
        self.co.calendar_listeners['p'].assert_called_once()
        self.assertEqual(self.co.booking_revisions['p'],1)

    async def test_all_fields(self):
        fields = dict(create, reference='import-1', guests=1, email='example@example.org',
                      phone='+44123456789', last_name='Guest', notes='x', notify=True,
                      door_code='0042', status='pending', booking_date='2026-12-01',
                      total_amount=0, currency='eur')
        await b.save(self.co,'p','create_booking',fields)
        data = self.http.call_args.kwargs['body']
        self.assertEqual(len(data),16)
        self.assertEqual((data['currency'],data['total_amount'],data['door_code'],data['notify']),('EUR',0,'0042',True))

    async def test_write_success_refresh_failure(self):
        self.co.async_request_refresh.side_effect = TimeoutError()
        result = await b.save(self.co,'p','create_booking',create)
        self.assertTrue(result['refresh_pending'])
        self.assertEqual(self.http.await_count,1)

    async def test_retry_after_lost_response(self):
        self.http.side_effect=[api.BetterSTRError('missing',404),
            {'returned':0,'total':0,'reservations':[]},api.BetterSTRError('unknown'),{'reservation':row}]
        for _ in range(2):
            with self.assertRaises(api.BetterSTRError if _ == 0 else ValueError):
                await b.save(self.co,'p','create_booking',dict(create,reference='test',create_only=True,notify=True))
        self.assertEqual(sum('POST' in c.args for c in self.http.await_args_list),1)

    async def test_generated_reference_recovery(self):
        self.http.side_effect=[api.WriteUncertain("unknown"), {"reservation":row}]
        with self.assertRaises(api.WriteUncertain):
            await b.save(self.co,"p","create_booking",create)
        ref=self.http.call_args.kwargs["body"]["reference"]
        with self.assertRaisesRegex(ValueError,"already exists"):
            await b.save(self.co,"p","create_booking",create)
        self.http.assert_awaited_with("/reservations/"+ref)

    async def test_partial_write(self):
        for notify in (False,True):
            await b.save(self.co,'p','modify_booking',dict(reservation='test',total_amount=0,notify=notify))
            self.http.assert_awaited_with('/reservations/manual_u1_test','PATCH',body={'total_amount':0,'notify':notify})
            await b.save(self.co,'p','cancel_booking',dict(reservation='test',notify=notify))
            self.http.assert_awaited_with('/reservations/manual_u1_test/cancel','POST',body={'notify':notify})

    async def test_protected(self):
        for changes in ({'property':{'uuid':'other'}},{'id':'pms123'},{'id':'direct_12'},
                        {'pms_synced':True},{'status':'cancelled'}):
            self.http.return_value={'reservation':dict(row,**changes)}
            for action in ('cancel_booking','modify_booking'):
                with self.assertRaises(ValueError):
                    await b.save(self.co,'p',action,{'reservation':'test'})
        self.assertTrue(all(len(c.args)==1 for c in self.http.await_args_list))

    async def test_calendar_edit(self):
        await b.save(self.co,'p','modify_booking',dict(reservation=row['id'],_calendar_title='Example',
                     check_in='2027-07-12 15:00',check_out='2027-07-15 11:00'))
        self.assertEqual(self.http.call_args.kwargs['body'],{'check_out':'2027-07-15 11:00','notify':False})

    async def test_browse(self):
        self.http.side_effect=[dict(returned=2,total=3,reservations=[row,dict(row,status='cancelled')]),
            dict(returned=1,total=3,reservations=[dict(row,property={'uuid':'b'})])]
        rows=(await b.browse(self.co,'p',dict(start='2027-07-01',end='2027-07-31')))['reservations']
        self.assertEqual(len(rows),1)
        self.assertFalse({'door_code','guide_url','property'} & rows[0].keys())

    async def test_booking_details_exclude_access_code(self):
        details = await b.browse(self.co, 'p', {'reservation':row['id']})
        self.assertEqual(details['reservation']['guest_name'], 'Example')
        self.assertNotIn('door_code', details['reservation'])
        self.assertNotIn('0001', str(details))

    def test_missing_resolved_zone(self):
        with self.assertRaisesRegex(ValueError, 'valid time zone'):
            b.prepare(create, {'timezone_iana':'Europe/Zagreb', '_zone':None})

    def test_validation(self):
        for changes in (dict(total_amount=-1),dict(total_amount=float('nan')),dict(guests=0),
                        dict(guests=2.2),dict(reference='direct_1'),dict(check_in='bad'),
                        dict(check_out='2027-07-11'),dict(check_out='2028-07-13')):
            with self.assertRaises(ValueError):
                b.prepare(dict(create,**changes),prop)

    def test_dst(self):
        zone=ZoneInfo('Europe/Zagreb')
        self.assertEqual(b.local_time('2027-01-05T13:00Z',zone),'2027-01-05 14:00')
        self.assertEqual(b.local_time('2027-07-05T13:00Z',zone),'2027-07-05 15:00')
        self.assertEqual(b.local_time('2027-07-05',zone),'2027-07-05')
        for dt in ('2027-03-28T02:30','2027-10-31T02:30'):
            with self.assertRaises(ValueError):
                b.local_time(dt,zone)

    async def test_cooldown(self):
        session=Mock()
        response=AsyncMock(status=429,headers={'Retry-After':'60'})
        response.__aenter__.return_value=response
        session.request.return_value=response
        client=api.BetterSTR(session,'test','test')
        for _ in range(2):
            with self.assertRaises(api.BetterSTRError):
                await client.request('/reservations')
        self.assertEqual(session.request.call_count,1)
        response.status=200
        response.json.return_value={'data':{'properties':[]}}
        self.assertEqual(await client.request('/properties'),{'properties':[]})

    def test_migration(self):
        device=NS(id='d',config_entry_id='e',config_subentry_id=None,identifiers={('betterstr','p')},
                  name_by_user='Home',name='House')
        helpers.device_registry.async_entries_for_config_entry.return_value=[device]
        entity=NS(entity_id='calendar.kept',config_entry_id='e',config_subentry_id=None)
        helpers.entity_registry.async_entries_for_device.return_value=[entity]
        hass=Mock()
        entry=NS(entry_id='e', data={'properties':['p','p'],'client_id':'key'},get_subentries_of_type=lambda t:[])
        properties.migrate_properties(hass,entry)
        hass.config_entries.async_add_subentry.assert_called_once()
        hass.config_entries.async_update_entry.assert_called_with(entry,data={'client_id':'key'},version=2)
        properties.move_device_to_property(hass,device,'s')
        helpers.entity_registry.async_get.return_value.async_update_entity.assert_called_with('calendar.kept',config_subentry_id='s')
        helpers.device_registry.async_get.return_value.async_update_device.assert_called_with('d',new_config_subentry_id='s')


class TargetTests(unittest.TestCase):
    def setUp(self):
        self.target = importlib.import_module("pilot.targets").resolve_target
        self.hass = Mock()
        self.entity = NS(platform="betterstr", disabled_by=None, unique_id="p_bookings",
                         config_entry_id="account", config_subentry_id="sub")
        helpers.entity_registry.async_get.return_value.async_get.return_value = self.entity
        self.co = NS(properties={"p": NS(subentry_id="sub")}, last_update_success=True,
                     data={"properties":{"p":{}}, "devices":{"27":{"property_uuid":"p"}},
                           "unavailable_tvs":set()})
        self.entries = [NS(entry_id="account", runtime_data=self.co)]
        self.hass.config_entries.async_loaded_entries.return_value = self.entries

    def test_calendar_and_legacy(self):
        for target in ({"property_entity":"calendar.renamed"}, {"property_uuid":"p"},
                       {"property_entity":"calendar.renamed","property_uuid":"p"}):
            fields = dict(target, first_name="Guest")
            self.assertEqual(self.target(self.hass, fields), (self.co, "p"))
            self.assertEqual(fields, {"first_name":"Guest"})

    def test_tv_and_legacy(self):
        self.entity.unique_id = "tv_27"
        for target in ({"tv_entity":"media_player.lounge"}, {"property_uuid":"p","tv":"27"}):
            fields = dict(target, text="Hello")
            self.assertEqual(self.target(self.hass, fields, message=True), (self.co, "p"))
            self.assertEqual(fields, {"tv":"27","text":"Hello"})

    def test_invalid_calendar(self):
        for data in ({}, {"property_entity":"sensor.incorrect"},
                     {"property_uuid":"b","property_entity":"calendar.house"}):
            with self.assertRaises(ValueError):
                self.target(self.hass, data)
        for key in ("platform", "config_entry_id", "config_subentry_id", "unique_id", "disabled_by"):
            original = getattr(self.entity,key)
            setattr(self.entity,key,"wrong")
            with self.assertRaises(ValueError):
                self.target(self.hass, {"property_entity":"calendar.house"})
            setattr(self.entity,key,original)
        self.entries.append(NS(entry_id="duplicate",runtime_data=self.co))
        with self.assertRaises(ValueError):
            self.target(self.hass, {"property_entity":"calendar.house"})

    def test_tv_isolation(self):
        self.entity.unique_id = "tv_27"
        for extra in ({"tv":"28"}, {"property_uuid":"other"}):
            with self.assertRaises(ValueError):
                self.target(self.hass,dict(tv_entity="media_player.tv",**extra),message=True)
        self.co.data["devices"]["27"]["property_uuid"]="other"
        with self.assertRaises(ValueError):
            self.target(self.hass,{"tv_entity":"media_player.tv"},message=True)
        self.co.data["devices"]["27"]["property_uuid"]="p"
        self.co.data["unavailable_tvs"].add("p")
        with self.assertRaises(ValueError):
            self.target(self.hass,{"tv_entity":"media_player.tv"},message=True)

    def test_all_visual_selectors(self):
        import json
        services = json.loads((root / "services.yaml").read_bytes())
        self.assertEqual(len(services),9)
        for name, service in services.items():
            tv = name in ("send_tv_message", "leave_launcher")
            fields = service["fields"]
            picker = fields["tv_entity" if tv else "property_entity"]
            self.assertTrue(picker["required"])
            self.assertFalse({"property_uuid","tv"}.intersection(fields))
            self.assertEqual(picker["selector"]["entity"]["filter"],
                             [{"integration":"betterstr","domain":"media_player" if tv else "calendar"}])


if __name__ == '__main__':
    unittest.main()
