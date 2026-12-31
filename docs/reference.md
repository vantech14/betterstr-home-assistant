# BetterSTR reference

[Back to setup](../README.md#setup) · [Dashboard examples](dashboard.md) · [Bookings](#bookings) · [TV status](#tv-status-and-communication) · [Actions](#actions) · [Automations](automations.md)

## Bookings

> [!WARNING]
> Saving or deleting a manual stay changes live BetterSTR data. A manual stay entered on a PMS-connected property stays in BetterSTR. It does not update the property management system (PMS) or block dates on external booking channels. Check availability in your source calendar first.

### New booking

Sign in as a Home Assistant administrator. Choose the property and expand **Bookings → New booking**. Enter the first name, check-in and checkout. Use the **property time zone** shown on the card, even when travelling. Use the extra sections for guest contact, booking reference and date, door code, notes, currency and amount.

| Action fields | How they work |
| --- | --- |
| `property_entity` | Select the BetterSTR calendar. The integration supplies the API’s `property_uuid`. A reservation cannot move between properties. |
| `reference` | Omit for an automatic `ha-` reference. Supply a stable, unique reference for imports. Maximum 64 characters. Avoid the reserved `direct_` prefix. |
| `first_name`, `last_name`, `email`, `phone` | First name is required on creation. Use an international phone number where possible. |
| `check_in`, `check_out` | Required on creation. Actions accept property-local dates or times and convert offset-aware inputs. Date-only values use property defaults. Maximum 365 nights. Check-in must be within the past five or next three years. Avoid skipped and repeated daylight-saving times. |
| `guests`, `status` | Positive whole number, default 1. Status defaults to `accepted`. Other values are `pending` and `cancelled`. Use the cancellation action for existing stays. |
| `door_code`, `notes` | Door codes are write-only in Home Assistant. The guest can see the code in BetterSTR. Quote codes such as `"0042"` in YAML to preserve leading zeros. Notes are for the host. |
| `total_amount`, `currency` | A non-negative total, including zero, and three-letter ISO currency code such as EUR. BetterSTR derives the nightly rate. |
| `booking_date` | Optional on creation. Defaults to the booking time and is fixed afterwards. |
| `notify` | Defaults to `false` for creation, modification and cancellation. |
| `create_only` | Integration option that checks for a conflicting reference before creation. The interactive form enables it. Use letters, digits, dot, underscore or hyphen for checked references. |

### Manage bookings

**Manage bookings** starts with a 90-day window. Change the date range and choose **Refresh list** for other stays. Select a reservation for details. The editor uses the BetterSTR reservation ID for changes. PMS-synced and BetterSTR direct reservations are read-only.

The door code field always opens blank. Leave it blank to keep the existing code or enter a replacement. Change only the fields you need. The card sends changed values and preserves zero amounts. If the API returns only a combined name or formatted price, the card displays it without guessing the missing parts. Use the BetterSTR portal to clear a stored field. **Cancel booking** asks you to check the property, booking and notification choice. After success, the cancelled record remains in BetterSTR and disappears from active lists.

**Notify guest** is a separate choice for each operation. It requests matching BetterSTR rules, which can include email or SMS. A saved booking or positive notification flag does not confirm delivery. For a one-off **Send Guide** email use the BetterSTR portal.

### References and retries

BetterSTR can replace an existing manual reservation when you reuse its reference. Use **Modify booking** for ordinary changes. A preflight check cannot prevent every collision with another writer or a reference that BetterSTR normalises to the same ID.

- If the connection drops during creation, keep the draft open and check the reference in BetterSTR before trying again. Check whether notifications already ran.
- Starting a new draft, changing property or reloading the browser discards the card’s generated reference. For uncertain calendar or action creates without a supplied reference, the integration remembers the property and stay times in memory until reload.
- If the write succeeded but refresh failed, refresh the list later. Do not submit a second booking to refresh the calendar.
- Scheduled imports should always provide their own stable reference. Avoid guest contact information in references.

### Native calendar

In **Calendar**, add one timed event to the property's **Bookings** calendar. Use the guest name as the title and set explicit arrival and departure times. Saving creates a manual reservation. Renaming a manual event replaces the displayed guest name. Deleting it cancels the reservation. Calendar writes disable notifications and ignore location and description. All-day and repeating events are unsupported.

The date-range view includes historical and pending stays and omits cancellations. Calendar entity state tracks the current or next accepted stay. The arrival and departure sensors independently select the next qualifying timestamps. Calendar events use an exclusive end time, so one checkout can coincide with the next arrival.

## TV status and communication

Use **TV ON** or **TV OFF** for the selected media player. The TV panel shows the reported power, last device check-in, last successful Home Assistant refresh and regular refresh interval. Hover over a relative time for the exact browser-local timestamp. Relative times update every 30 seconds in the browser without making another API request. **Refresh status** uses `homeassistant.update_entity` on the selected media player. It reads the property's TV list and requests details only for the selected TV. Scheduled booking polling is unaffected.

The following attributes belong to the existing media player. No separate sensor or dashboard is required.

| Attribute | Meaning |
| --- | --- |
| `betterstr_power` | BetterSTR's on, standby or off. HA's standard media player maps both standby and off to off. Unknown readings stay unknown. |
| `betterstr_last_seen` | Estimated TV check-in in UTC. Subtract the report age from the timestamp of the same HA poll. Fall back to the API last-seen value if the age is missing or invalid. |
| `betterstr_api_last_seen` | BetterSTR’s separate `last_seen` timestamp converted to UTC for diagnostics. It can lag behind the TV’s power report. |
| `betterstr_seconds_ago` | BetterSTR's power.seconds_ago snapshot at retrieval, in seconds. This value does not tick between reads. |
| `betterstr_last_polled` | UTC time of the HA response used for the TV report. A failed TV list request leaves the previous timestamp intact. |
| `betterstr_poll_interval` | Regular account polling interval in seconds (300). Actual spacing can vary. |
| `betterstr_last_power_event`, `betterstr_last_power_event_at`, `betterstr_last_power_event_cause` | Latest reported power event, its UTC timestamp and API cause when available. |
| `betterstr_event_checked_at` | UTC time when HA last successfully retrieved the event details. Cached details can be older than the main TV reading. |
| `betterstr_model`, `betterstr_app_version`, `betterstr_tier` | Device model, installed app version and BetterSTR plan. HA device information also receives model and software version on entity setup. |

For example, a 16:56:49 refresh with a report age of 828 seconds puts the check-in at 16:43:01. The card rounds this to 14 minutes. The estimate can differ slightly from BetterSTR because of network latency and polling intervals.

An off TV can check in normally. An old check-in alone never changes the reported power. If the property TV list is unavailable, the media player becomes unavailable. Missing or invalid timestamps are unknown. Explicit offsets are respected. Unzoned TV times are interpreted as Pacific/Auckland server time, including daylight saving. This assumes event timestamps without an offset follow the same convention as last_seen.

The regular TV list includes check-in and power data. Last power events require a separate read per TV. Additional status reads share an eight-per-minute budget per account and rotate across TVs. Repeated targeted refreshes for one TV are limited to one every 15 seconds. The client also observes BetterSTR's rate-limit cooldown. A power command queues one follow-up check after 60 seconds. Repeated commands replace the pending check. The card never assumes a successful command means the TV changed state.

## Actions

Run these from **Developer tools → Actions** or in an automation. For booking and banner actions, open **Property** and select the property's BetterSTR bookings calendar by name. For **Send TV message** or **Leave launcher**, select the BetterSTR media player under **TV**. Home Assistant resolves its property automatically. In YAML use `property_entity: calendar.harbour_bookings` or `tv_entity: media_player.harbour_living_room` with your own entity IDs.

Existing YAML and templates can still use `property_uuid` (plus `tv` for direct TV messages). When updating an old action in the visual editor, select its entity or retain the legacy fields in YAML mode. Conflicting IDs are rejected. The dashboard's separate multi-property configuration still uses `uuid`.

Only Home Assistant administrators can call `manage_bookings`, `create_booking` and `modify_booking` interactively. Booking responses omit `door_code` for everyone.

Booking action dates use the property’s local time in `YYYY-MM-DD HH:MM` format.

| Action | Inputs and result |
| --- | --- |
| `betterstr.list_bookings` | Property calendar. Requires a response and returns cached accepted reservations with id, arrival_date and departure_date from the poll window beginning yesterday UTC. Recently ended stays may be included. |
| `betterstr.manage_bookings` | Property calendar plus start/end (YYYY-MM-DD) for a list, or reservation ID for confidential details. Requires a response. |
| `betterstr.create_booking` | Property calendar, first name, check-in and checkout. Optional reference, booking_date, create_only and other [booking fields](#new-booking). Returns reference, reservation_id, created, notified and refresh_pending when requested. |
| `betterstr.modify_booking` | Property calendar, reservation ID or reference, and fields to change. |
| `betterstr.cancel_booking` | Property calendar and reservation ID or reference. Optional notify. |
| `betterstr.leave_launcher` | Select a TV and an optional duration in whole minutes (1–10,080, default 10). At its next check-in the TV opens Android Home or Settings. BetterSTR resumes automatically when the time expires. |
| `betterstr.send_tv_message` | TV entity, text, and optional title, pop-up, and wake settings. |
| `betterstr.post_emergency_banner` | Property calendar, message, and ISO 8601 expiry with an offset. Requires a response and returns `banner_id`. |
| `betterstr.clear_emergency_banner` | Property calendar and banner ID. |

Modify and cancel optionally return `reservation_id`, `notified` and `refresh_pending`. Use `calendar.get_events` and `calendar.create_event` for native calendar actions, and `media_player.turn_on` and `media_player.turn_off` for power.
