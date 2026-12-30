# BetterSTR for Home Assistant

<!-- ha-marketplace:exclude-start -->
[![Open BetterSTR in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=vantech14&repository=betterstr-home-assistant&category=integration)
[![Download latest ZIP](https://img.shields.io/badge/Download_latest_ZIP-087F5B?style=for-the-badge&logo=github&logoColor=white)](https://github.com/vantech14/betterstr-home-assistant/releases/latest/download/betterstr.zip)

[Installation guide](#installation) · [Release notes](https://github.com/vantech14/betterstr-home-assistant/releases/latest) · [Upgrading and rollback](#upgrading-and-rollback)
<!-- ha-marketplace:exclude-end -->

[![Latest release](https://img.shields.io/github/v/release/vantech14/betterstr-home-assistant?label=Release)](https://github.com/vantech14/betterstr-home-assistant/releases/latest)
[![Total ZIP downloads](https://img.shields.io/github/downloads/vantech14/betterstr-home-assistant/betterstr.zip.svg?displayAssetName=false&label=ZIP%20downloads&color=0078A8)](https://github.com/vantech14/betterstr-home-assistant/releases)
![Home Assistant Core 2026.12.0 or later](https://img.shields.io/badge/Home_Assistant_Core-2026.12.0%2B-0078A8)
[![Apache License 2.0](https://img.shields.io/badge/licence-Apache--2.0-555)](LICENSE)

[![HACS and Hassfest on main](https://github.com/vantech14/betterstr-home-assistant/actions/workflows/validate.yaml/badge.svg?branch=main)](https://github.com/vantech14/betterstr-home-assistant/actions/workflows/validate.yaml?query=branch%3Amain)
[![BetterSTR regression tests on main](https://github.com/vantech14/betterstr-home-assistant/actions/workflows/tests.yaml/badge.svg?branch=main)](https://github.com/vantech14/betterstr-home-assistant/actions/workflows/tests.yaml?query=branch%3Amain)

<img src="custom_components/betterstr/brand/icon.png" alt="BetterSTR integration icon" width="136">

**See who’s arriving, manage manual reservations and check the TVs at each property from Home Assistant.**

This community integration uses the **[official BetterSTR User API](https://api.betterstr.com/user-api/docs/)**. **The integration itself is unofficial.** [@vantech14](https://github.com/vantech14) develops and maintains it independently, with no affiliation, endorsement or support from BetterSTR.

[Installation](#installation) · [Setup](#setup) · [Dashboard](#dashboard) · [Bookings](#bookings) · [TVs](#tv-status-and-communication) · [Actions](#actions) · [Automations](#automation-examples) · [Troubleshooting](#troubleshooting)

## What the integration provides

Connect a BetterSTR account once and select the properties you manage. Home Assistant groups each property’s devices and entities under its own entry. You can use the native calendar and automation editor without installing the optional dashboard card.

| For each selected property | What you can do |
| --- | --- |
| Bookings calendar | Browse stays, see pending bookings and create, edit or cancel eligible manual reservations. |
| Next arrival and Next departure | Use timestamp sensors as time triggers for accepted stays. |
| TV media players | Queue power commands, see standby separately from off, and check communication times. |
| BetterSTR Controls card | Switch between properties, edit bookings, message selected TVs and publish property-wide banners. |
| Automation actions and events | Select entities by name, respond to newly observed bookings or import stays using a stable reference. |

The integration polls BetterSTR over the internet. It works with existing properties and linked Android TVs. Pair TVs and manage plans, notification rules and property settings in BetterSTR.

## Installation

### Requirements

- Home Assistant Core **2026.12.0 or later**, with access to the configuration folder and permission to restart.
- A BetterSTR account with at least one accessible property and a [User API credential](https://gb.betterstr.com/members/profile/api-keys.php).
- Internet access from Home Assistant to `api.betterstr.com`. TV features require a compatible linked device and an eligible TV plan.
- For manual booking creation and editing, enable **Write access** and use a property on Guidebook Premium or BetterSTR Simple. Cancellation requires write access and remains available if the property plan lapses. [Check current API eligibility](https://api.betterstr.com/user-api/README.md#reservations).

### Install with Marketplace or HACS

1. Back up Home Assistant. For an existing installation, see [Upgrading and rollback](#upgrading-and-rollback).
2. In Marketplace or HACS, open **Custom repositories** and add `https://github.com/vantech14/betterstr-home-assistant` as an **Integration**. Skip this step if you already see BetterSTR.
3. Select **BetterSTR**, download the latest release and restart Home Assistant.
4. Continue to [Setup](#setup). The [dashboard card](#dashboard) is optional.

### Manual installation from GitHub

1. Back up Home Assistant and download [`betterstr.zip`](https://github.com/vantech14/betterstr-home-assistant/releases/latest/download/betterstr.zip) from the latest release. GitHub’s source archives have a different folder layout.
2. Create `/config/custom_components/betterstr/` if necessary. Extract the contents of `betterstr.zip` directly into this folder.
3. Check that `manifest.json` is directly inside `betterstr/` as shown below. Keep the bundled `frontend`, `brand` and `translations` folders.
4. Restart Home Assistant and continue to [Setup](#setup).

```text
/config/
├── configuration.yaml
└── custom_components/
    └── betterstr/
        ├── manifest.json
        ├── __init__.py
        ├── frontend/dashboard-card.js
        └── … remaining integration files
```

## Setup

### Create a credential

1. Sign in to [BetterSTR → Profile → API keys](https://gb.betterstr.com/members/profile/api-keys.php).
2. Choose **New API Credentials** and give the credential a recognisable name such as Home Assistant.
3. For an initial calendar check, leave **Write access** off. Enable it when creating a credential for booking changes. This permission covers reservation writes and is separate from TV feature eligibility.
4. Save the **client ID** and **client secret** securely. Enter them only in the integration setup form. Keep them out of dashboard YAML and issue reports.

### Add the integration

1. Open **Settings → Devices & services → Add integration** and search for **BetterSTR**.
2. Enter the client ID and secret, then select one or more rental properties.
3. Open the BetterSTR account entry. Each selected property should have a **Bookings** calendar and two timestamp sensors. Linked TVs appear as media players after discovery.
4. To add another property, select **Add property** on the existing account. To remove one from Home Assistant, use its subentry menu. Check automations that depend on its entities first. Removing the subentry leaves the property in BetterSTR.

If Home Assistant requests reauthentication, enter replacement credentials with access to every selected property. To move from read-only to write access, create a replacement credential in BetterSTR. Retiring the old credential triggers reauthentication on a subsequent poll. Check for other applications using that credential before revoking it.

### Verify without making a booking

Open **Developer tools → States** and find the property calendar. Check `betterstr_property_uuid` and `betterstr_timezone`. Open **Calendar** and compare a known stay with BetterSTR. An empty calendar or unknown next-arrival value can be normal when there are no qualifying stays. If you have a TV, compare its check-in time with the last HA poll. None of these steps sends a message or changes a reservation.

## Dashboard

### Register the bundled card

1. Enable **Advanced mode** in your Home Assistant profile if the Resources menu is hidden.
2. Open **Settings → Dashboards → ⋮ → Resources**. Choose **Add resource** for a new installation. For an upgrade, edit the existing BetterSTR Controls resource.
3. Enter `/betterstr/dashboard-card.js?v=1.0.0` and select **JavaScript module**. The integration serves this file directly. No copy to `www` is needed.
4. Reload resources and hard-refresh your browser with **Ctrl+Shift+R** or **Cmd+Shift+R**. Reopen the companion app if needed.
5. Edit a dashboard, choose **Add card → Manual**, paste one of the examples below and replace the sample entities with your own.

> [!TIP]
> Resources are shared by all dashboards. If you previously used an inline `data:text/javascript` copy, save it for rollback and replace only the resource that defines `betterstr-controls`. Loading two copies can leave the older card active. Preserve unrelated custom cards. In YAML resource mode, update the existing module URL in your Lovelace resources instead.

### One property

```yaml
type: custom:betterstr-controls
title: Harbour apartment
calendar: calendar.harbour_bookings
entity: media_player.harbour_living_room
```

Omit `entity` for bookings only or `calendar` for TV controls only. Check for **New booking** and **Manage bookings** inside **Bookings**, or **Refresh status** beside the TV. No dashboard layout is installed automatically.

### Multiple properties and guest messages

Use the calendar’s `betterstr_property_uuid` attribute for `uuid`. A mismatched calendar and UUID disables booking controls. Configure the IDs once, then select properties and TVs by name.

```yaml
type: custom:betterstr-controls
title: Guest services
messaging: true
properties:
  - name: Harbour apartment
    uuid: "REPLACE_WITH_HARBOUR_UUID"
    calendar: calendar.harbour_bookings
    tvs:
      - name: Living room
        entity: media_player.harbour_living_room
      - name: Bedroom
        entity: media_player.harbour_bedroom
  - name: Garden cottage
    uuid: "REPLACE_WITH_GARDEN_UUID"
    calendar: calendar.garden_bookings
    tvs:
      - name: Lounge
        entity: media_player.garden_lounge
```

**Standard message** targets the checked TVs at the selected property. Choose whether to show a pop-up and wake the TV. A partial failure leaves only failed TVs selected for retry. A queued command does not confirm that a guest saw it.

**Emergency banner** targets all linked TVs at the selected property. Choose a duration or an expiry in the browser’s local time. The card sends UTC. Keep the returned banner ID to clear the banner early with `betterstr.clear_emergency_banner`.

### Optional preset buttons

Preset actions use the targets in their own YAML. Label them clearly if you also use a property picker. The banner expiry picker defaults to five minutes. For a fixed expiry, omit `expiry_picker` and supply an offset-aware `expires_at` under `data`.

```yaml
type: custom:betterstr-controls
actions:
  - label: Welcome on the harbour living room TV
    action: betterstr.send_tv_message
    data:
      tv_entity: media_player.harbour_living_room
      text: Welcome to the apartment!
      wake_tv: false
  - label: Publish harbour apartment banner
    action: betterstr.post_emergency_banner
    expiry_picker: true
    data:
      property_entity: calendar.harbour_bookings
      message: Please contact your host for an update.
```

## Bookings

> [!WARNING]
> Saving or deleting a manual stay changes live BetterSTR data. A manual stay entered on a PMS-connected property stays in BetterSTR. It does not update the property management system (PMS) or block dates on external booking channels. Check availability in your source calendar first.

### New booking

Choose the property and expand **Bookings → New booking**. Enter the first name, check-in and checkout. Use the **property time zone** shown on the card, even when travelling. Use the extra sections for guest contact, booking reference and date, door code, notes, currency and amount.

| Action fields | How they work |
| --- | --- |
| `property_entity` | Select the BetterSTR calendar. The integration supplies the API’s `property_uuid`. A reservation cannot move between properties. |
| `reference` | Omit for an automatic `ha-` reference. Supply a stable, unique reference for imports. Maximum 64 characters. Avoid the reserved `direct_` prefix. |
| `first_name`, `last_name`, `email`, `phone` | First name is required on creation. Use an international phone number where possible. |
| `check_in`, `check_out` | Required on creation. Actions accept property-local dates or times and convert offset-aware inputs. Date-only values use property defaults. Maximum 365 nights. Check-in must be within the past five or next three years. Avoid skipped and repeated daylight-saving times. |
| `guests`, `status` | Positive whole number, default 1. Status defaults to `accepted`. Other values are `pending` and `cancelled`. Use the cancellation action for existing stays. |
| `door_code`, `notes` | Treat both as sensitive. The guest can see the code. Quote codes such as `"0042"` in YAML to preserve leading zeros. Notes are for the host. |
| `total_amount`, `currency` | A non-negative total, including zero, and three-letter ISO currency code such as EUR. BetterSTR derives the nightly rate. |
| `booking_date` | Optional on creation. Defaults to the booking time and is fixed afterwards. |
| `notify` | Defaults to `false` for creation, modification and cancellation. |
| `create_only` | Integration option that checks for a conflicting reference before creation. The interactive form enables it. Use letters, digits, dot, underscore or hyphen for checked references. |

### Manage bookings

**Manage bookings** starts with a 90-day window. Change the date range and choose **Refresh list** for other stays. Select a reservation for details. The editor uses the BetterSTR reservation ID for changes. PMS-synced and BetterSTR direct reservations are read-only.

Change only the fields you need. The card sends changed values and preserves zero amounts. If the API returns only a combined name or formatted price, the card displays it without guessing the missing parts. Use the BetterSTR portal to clear a stored field. **Cancel booking** asks you to check the property, booking and notification choice. After success, the cancelled record remains in BetterSTR and disappears from active lists.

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
| `betterstr_last_seen` | Most recent TV communication reported by BetterSTR, in UTC. Use this to measure time since check-in. |
| `betterstr_seconds_ago` | BetterSTR's power.seconds_ago snapshot at retrieval, in seconds. This value does not tick between reads. |
| `betterstr_last_polled` | UTC time of HA's latest successful TV observation. A failed TV list request leaves the previous timestamp intact. |
| `betterstr_poll_interval` | Regular account polling interval in seconds (300). Actual spacing can vary. |
| `betterstr_last_power_event`, `betterstr_last_power_event_at`, `betterstr_last_power_event_cause` | Latest reported power event, its UTC timestamp and API cause when available. |
| `betterstr_event_checked_at` | UTC time when HA last successfully retrieved the event details. Cached details can be older than the main TV reading. |
| `betterstr_model`, `betterstr_app_version`, `betterstr_tier` | Device model, installed app version and BetterSTR plan. HA device information also receives model and software version on entity setup. |

An off TV can check in normally. An old check-in alone never changes the reported power. If the property TV list is unavailable, the media player becomes unavailable. Missing or invalid timestamps are unknown. Explicit offsets are respected. Unzoned TV times are interpreted as Pacific/Auckland server time, including daylight saving. This assumes event timestamps without an offset follow the same convention as last_seen.

The regular TV list includes check-in and power data. Last power events require a separate read per TV. Additional status reads share an eight-per-minute budget per account and rotate across TVs. Repeated targeted refreshes for one TV are limited to one every 15 seconds. The client also observes BetterSTR's rate-limit cooldown. A power command queues one follow-up check after 60 seconds. Repeated commands replace the pending check. The card never assumes a successful command means the TV changed state.

## Actions

Run these from **Developer tools → Actions** or in an automation. For booking and banner actions, open **Property** and select the property's BetterSTR bookings calendar by name. For **Send TV message**, select the BetterSTR media player under **TV**. Home Assistant resolves its property automatically. In YAML use `property_entity: calendar.harbour_bookings` or `tv_entity: media_player.harbour_living_room` with your own entity IDs.

Existing YAML and templates can still use `property_uuid` (plus `tv` for direct TV messages). When updating an old action in the visual editor, select its entity or retain the legacy fields in YAML mode. Conflicting IDs are rejected. The dashboard's separate multi-property configuration still uses `uuid`.

Booking action dates use the property’s local time in `YYYY-MM-DD HH:MM` format.

| Action | Inputs and result |
| --- | --- |
| `betterstr.list_bookings` | Property calendar. Requires a response and returns cached accepted reservations with id, arrival_date and departure_date from the poll window beginning yesterday UTC. Recently ended stays may be included. |
| `betterstr.manage_bookings` | Property calendar plus start/end (YYYY-MM-DD) for a list, or reservation ID for confidential details. Requires a response. |
| `betterstr.create_booking` | Property calendar, first name, check-in and checkout. Optional reference, booking_date, create_only and other [booking fields](#new-booking). Returns reference, reservation_id, created, notified and refresh_pending when requested. |
| `betterstr.modify_booking` | Property calendar, reservation ID or reference, and fields to change. |
| `betterstr.cancel_booking` | Property calendar and reservation ID or reference. Optional notify. |
| `betterstr.send_tv_message` | TV entity, text, and optional title, pop-up, and wake settings. |
| `betterstr.post_emergency_banner` | Property calendar, message, and ISO 8601 expiry with an offset. Requires a response and returns `banner_id`. |
| `betterstr.clear_emergency_banner` | Property calendar and banner ID. |

Modify and cancel optionally return `reservation_id`, `notified` and `refresh_pending`. Use `calendar.get_events` and `calendar.create_event` for native calendar actions, and `media_player.turn_on` and `media_player.turn_off` for power.

## Automation examples

Replace the sample entity IDs before use. Start with a read-only query. Actions with a required response need a `response_variable` in a script or automation. The card shows feedback for manual actions. Background calls do not generate success notifications.

### Read upcoming stays

Paste this into the YAML editor for a new script. It reads a bounded date range and writes the result to the script variable `stays`. The action does not change any bookings.

```yaml
alias: Read harbour bookings
sequence:
  - action: betterstr.manage_bookings
    data:
      property_entity: calendar.harbour_bookings
      start: "{{ now().date().isoformat() }}"
      end: "{{ (now().date() + timedelta(days=30)).isoformat() }}"
    response_variable: stays
```

The example uses Home Assistant's local date. Adjust the dates around midnight if your rental is in another time zone. `stays.reservations` can contain guest names. Protect script traces.

### Edit or cancel an existing manual stay

These are **live write actions** for Developer tools. Run them individually only when you intend to change a real reservation. First get the exact ID from the selected property's management list. Replace the placeholder below. The first example changes only the guest count.

```yaml
action: betterstr.modify_booking
data:
  property_entity: calendar.harbour_bookings
  reservation: "REPLACE_WITH_RESERVATION_ID"
  guests: 3
  notify: false
```

The dashboard card asks for confirmation. Direct automation and Developer tools calls bypass that dialog. This action cancels the stay immediately.

```yaml
action: betterstr.cancel_booking
data:
  property_entity: calendar.harbour_bookings
  reservation: "REPLACE_WITH_RESERVATION_ID"
  notify: false
```

### Refresh the TV at the next arrival

Use the property’s timestamp sensor as a time trigger. This example requests a status update without turning the TV on or contacting the guest.

```yaml
alias: Refresh harbour TV on arrival
triggers:
  - trigger: time
    at: sensor.harbour_next_arrival
actions:
  - action: homeassistant.update_entity
    target:
      entity_id: media_player.harbour_living_room
mode: single
```

For a standby condition, test the attribute with `{{ is_state_attr('media_player.harbour_living_room', 'betterstr_power', 'standby') }}`. A standard media player state of `off` alone also matches standby.

### Respond to new bookings

The `betterstr_new_booking` event contains `property_uuid` and `reservation_id`. It fires when a later successful poll first observes an accepted reservation at an already known property. There is no startup replay. A previously pending stay can trigger it when it becomes accepted. Filter by property and confirm the current reservation before acting.

### Publish and clear a banner

The following script sequence sends a **live property-wide banner** when run. Use the returned ID to clear the same banner after one minute. The five-minute expiry also limits its duration if the script stops.

```yaml
alias: Harbour service notice
sequence:
  - action: betterstr.post_emergency_banner
    data:
      property_entity: calendar.harbour_bookings
      message: Please contact your host for an update.
      expires_at: "{{ (utcnow() + timedelta(minutes=5)).isoformat() }}"
    response_variable: notice
  - delay: "00:01:00"
  - action: betterstr.clear_emergency_banner
    data:
      property_entity: calendar.harbour_bookings
      banner_id: "{{ notice.banner_id }}"
```

### Importing from another calendar

A Home Assistant automation can read events with `calendar.get_events` and call
`betterstr.create_booking` for each event it should import. A scheduled scan
can import future events before arrival. A calendar start trigger can also pass
`trigger.calendar_event.start` and `trigger.calendar_event.end` to a booking
action, with a negative offset if the booking should be created before the event.

Use a dedicated calendar or filter events for one property. Keep a stable
booking reference for each event, such as an explicit `BS-101` code stored in
the event description. Reuse that reference after the event moves so BetterSTR
updates the same booking. Supply a guest name and format the event start and end
in the property's local time. For all-day events, use your intended check-in
and checkout times and treat the calendar's end date as exclusive.

Example action after the automation has set `booking_reference`, `guest_first_name`,
`property_check_in`, and `property_check_out` from a calendar event:

```yaml
- action: betterstr.create_booking
  data:
    property_entity: calendar.harbour_bookings
    reference: "{{ booking_reference }}"
    first_name: "{{ guest_first_name }}"
    check_in: "{{ property_check_in }}"
    check_out: "{{ property_check_out }}"
    notify: false
```

If an event disappears from a separate source calendar, reconcile it in your
automation before calling `betterstr.cancel_booking`. Deleting a manual event
from the BetterSTR property calendar cancels the booking directly.

## Upgrading and rollback

1. Back up your HA configuration, current integration folder and card resource before replacing files. Save any inline JavaScript separately.
2. Keep the existing account entry and property subentries. Update through Marketplace or HACS, or replace the integration folder manually and restart Home Assistant. The V1 migration moves selected properties into subentries. Entries already using configuration version 2 keep that version.
3. Check that the calendar, timestamp sensors and linked TVs retain their device links and entity IDs. Verify dependent automations before enabling writes.
4. Update the [dashboard resource](#dashboard). Reload all dashboard clients.
5. For a rollback, restore the previous integration folder and resource together, then restart and refresh the browser. For an earlier configuration format restore the corresponding HA backup. Rolling back Home Assistant cannot undo changes already made in BetterSTR.

To uninstall, first review dependent automations and remove the card from your dashboards. Remove the integration through **Settings → Devices & services**, remove the unused resource and integration folder, then restart. Revoke a dedicated API credential in BetterSTR if nothing else needs it.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| BetterSTR is missing from Add integration | Check the Core version, folder nesting and `manifest.json`, restart, then inspect **Settings → System → Logs**. |
| Invalid credentials or missing properties | Verify the credential is active and has access to every selected property. Avoid selecting one property under two accounts. |
| A reservation write is refused | Check Write access, property subscription, conflicting dates and booking source. Only eligible manual bookings can be changed. |
| The calendar looks empty | Check the date range, time zone and entity availability. The state and next-stay sensors only consider accepted bookings. |
| Custom element missing or old buttons visible | Check for exactly one BetterSTR Controls module, correct URL and cache version. A separate inline copy can load first. |
| Property mismatch or disabled form | Compare the calendar’s `betterstr_property_uuid` with the card configuration. Check the property has a valid named time zone. |
| TV is off but still checking in | Power and communication are independent. Compare `betterstr_power`, `betterstr_last_seen` and `betterstr_last_polled`. A separate Android box and TV screen can differ. |
| TV command queued with no change | Wait for a device check-in. Check connectivity, standby checks and [TV power settings](https://betterstr.com/help/knowledge/article/tv-network-control). |
| Rate limit or delayed updates | Wait for the retry interval. Calendar queries, imports and TV details share credential budgets with other clients. Avoid rapid retries. |
| No guest notification | Check the matching rule and delivery records in BetterSTR before trying again. A successful API response alone cannot establish delivery. |

## Privacy and permissions

Only grant access to trusted operators. Booking details can include guest names, contact information, private notes and door codes. The coordinator retains reservation IDs and dates for entity state. Calendar views can include guest names and the detailed management action can return confidential fields. Home Assistant service data, automation traces, backups and browser tools may retain these values.

Interactive management calls require calendar read and control permissions for non-admin users. Internal automations may run without an interactive user. Restrict access to dashboards, scripts and configuration. Avoid embedding credentials, access codes or guest information in static YAML. Remove sensitive values before sharing screenshots, logs or traces.

## Verification and feedback

The [change log](CHANGELOG.md) covers this release. For local checks, use a checkout of the [source repository](https://github.com/vantech14/betterstr-home-assistant) with Python 3.14, an IANA time-zone database (`tzdata` on Windows) and Node.js. From the repository root run

```sh
python -B -m unittest discover -s tests
node --check custom_components/betterstr/frontend/dashboard-card.js
```

Open [tests/card.html](tests/card.html) from the source checkout in a browser. Look for a PASS count. The tests use mock Home Assistant and HTTP interfaces. They cannot confirm guest delivery, plan eligibility or migration on your installation.

For integration problems, [open an issue](https://github.com/vantech14/betterstr-home-assistant/issues) with your Home Assistant version, integration version, card URL, expected behaviour and steps to reproduce. Use synthetic examples. For account, subscription and delivery questions, see the [BetterSTR help centre](https://betterstr.com/help/knowledge/).

## Documentation and acknowledgements

- [Official BetterSTR User API reference](https://api.betterstr.com/user-api/README.md) and [interactive console](https://api.betterstr.com/user-api/docs/). Authorised console calls affect live data.
- [Home Assistant calendars](https://www.home-assistant.io/integrations/calendar/) and [automation triggers](https://www.home-assistant.io/docs/automation/trigger/).
- Thanks to BetterSTR for providing the documented User API and to the Home Assistant community for the integration platform and feedback.

## ☕ Support development

If you find the integration useful, you can support [@vantech14](https://github.com/vantech14) with an optional contribution. BetterSTR subscriptions and TV plan requirements are separate.

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/vantech14)

## Trademark and affiliation notice

BetterSTR and other product names and marks belong to their respective owners. They identify compatible products and services. This independently maintained Home Assistant integration is unofficial and has no association with BetterSTR. Use of BetterSTR’s official API does not imply sponsorship, endorsement or technical support for this project.

## Important notice

> [!WARNING]
> This software is provided **AS IS** under the [Apache License 2.0](LICENSE). Booking changes, messages and TV commands can affect real guests. Verify dates, properties and recipients before enabling automations. Cloud outages, API limits and sleeping devices can delay or prevent delivery. Always maintain another way to reach guests in an emergency.
