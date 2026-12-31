# BetterSTR for Home Assistant

<!-- ha-marketplace:exclude-start -->
[![Open BetterSTR in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=vantech14&repository=betterstr-home-assistant&category=integration)
[![Download latest ZIP](https://img.shields.io/badge/Download_latest_ZIP-087F5B?style=for-the-badge&logo=github&logoColor=white)](https://github.com/vantech14/betterstr-home-assistant/releases/latest/download/betterstr.zip)
<!-- ha-marketplace:exclude-end -->

[![Latest release](https://img.shields.io/github/v/release/vantech14/betterstr-home-assistant?label=Release)](https://github.com/vantech14/betterstr-home-assistant/releases/latest)
[![Total ZIP downloads](https://img.shields.io/github/downloads/vantech14/betterstr-home-assistant/betterstr.zip.svg?displayAssetName=false&label=ZIP%20downloads&color=0078A8)](https://github.com/vantech14/betterstr-home-assistant/releases)
![Home Assistant Core 2026.12.0 or later](https://img.shields.io/badge/Home_Assistant_Core-2026.12.0%2B-0078A8)
[![Apache License 2.0](https://img.shields.io/badge/licence-Apache--2.0-555)](LICENSE)

[![HACS and Hassfest on main](https://github.com/vantech14/betterstr-home-assistant/actions/workflows/validate.yaml/badge.svg?branch=main)](https://github.com/vantech14/betterstr-home-assistant/actions/workflows/validate.yaml?query=branch%3Amain)
[![BetterSTR regression tests on main](https://github.com/vantech14/betterstr-home-assistant/actions/workflows/tests.yaml/badge.svg?branch=main)](https://github.com/vantech14/betterstr-home-assistant/actions/workflows/tests.yaml?query=branch%3Amain)

<img src="custom_components/betterstr/brand/icon.png" alt="BetterSTR integration icon" align="right" width="92">

**See who’s arriving, manage manual reservations and check the TVs at each property from Home Assistant.**

This community integration uses the **[official BetterSTR User API](https://api.betterstr.com/user-api/docs/)**. **The integration itself is unofficial.** [@vantech14](https://github.com/vantech14) develops and maintains it independently, with no affiliation, endorsement or support from BetterSTR.

## Contents

| Topic | Guides |
| --- | --- |
| Get started | [Features](#what-the-integration-provides) · [Installation](#installation) · [Setup](#setup) · [Dashboard](#dashboard) |
| Use BetterSTR | [Bookings](#bookings) · [TV status](#tv-status-and-communication) · [Actions](#actions) · [Automation examples](#automation-examples) |
| Maintain | [Upgrading and rollback](#upgrading-and-rollback) · [Troubleshooting](#troubleshooting) · [Privacy and permissions](#privacy-and-permissions) · [Changelog](CHANGELOG.md) |
| Project | [Verification and feedback](#verification-and-feedback) · [Documentation and acknowledgements](#documentation-and-acknowledgements) · [Support](#support-development) · [Licence](#licence) · [Affiliation](#trademark-and-affiliation-notice) · [Important notice](#important-notice) |

## What the integration provides

Connect a BetterSTR account once and select the properties you manage. Home Assistant groups each property’s devices and entities under its own entry. You can use the native calendar and automation editor without installing the optional dashboard card.

| For each selected property | What you can do |
| --- | --- |
| Bookings calendar | Browse stays, see pending bookings and create, edit or cancel eligible manual reservations. |
| Next arrival and Next departure | Use timestamp sensors as time triggers for accepted stays. |
| TV media players | Queue power commands, see standby separately from off, and check communication times. |
| [Leave launcher](#leave-launcher) | Open Android Home or Settings on one TV for 10 minutes from the card, or choose the duration in an automation. |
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

In **Developer tools → States**, select the BetterSTR bookings calendar (for example, `calendar.harbour_bookings`). Look under **State attributes** for `betterstr_property_uuid` and `betterstr_timezone`. Both belong to the calendar and have no separate entity IDs. Open **Calendar** and compare a known stay with BetterSTR. An empty calendar or unknown next-arrival value can be normal when there are no qualifying stays. If you have a TV, compare its check-in time with the last HA poll. None of these steps sends a message or changes a reservation.

## Dashboard

### Register the bundled card

1. Enable **Advanced mode** in your Home Assistant profile if the Resources menu is hidden.
2. Open **Settings → Dashboards → ⋮ → Resources**. Choose **Add resource** for a new installation. For an upgrade, edit the existing BetterSTR Controls resource.
3. Enter `/betterstr/dashboard-card.js?v=1.1.2` and select **JavaScript module**. The integration serves this file directly. No copy to `www` is needed.
4. Reload resources and hard-refresh your browser with **Ctrl+Shift+R** or **Cmd+Shift+R**. Reopen the companion app if needed.
5. Edit a dashboard, choose **Add card → Manual**, paste one of the examples below and replace the sample entities with your own.

### One property

```yaml
type: custom:betterstr-controls
title: Harbour apartment
calendar: calendar.harbour_bookings
entity: media_player.harbour_living_room
```

Omit `entity` for bookings only or `calendar` for TV controls only. Check for **New booking** and **Manage bookings** inside **Bookings**, or **Refresh status** beside the TV. No dashboard layout is installed automatically.

### Dashboard examples

<a href="docs/dashboard.md#arrival-departure-and-tv"><img src="docs/images/overview.png" width="460" alt="Harbour apartment arrival and departure times, TV status, power buttons and Leave launcher"></a>

The preview combines a Home Assistant Markdown card with the bundled BetterSTR Controls card. It uses fictional stays and a sample dark theme. A dash (—) appears when a sensor has no usable timestamp.

| Example | Preview and instructions | Copy the YAML |
| --- | --- | --- |
| Next arrival, departure and TV controls | [Property overview](docs/dashboard.md#arrival-departure-and-tv) | [overview.yaml](examples/overview.yaml) |
| Find and edit manual stays | [Booking editor](docs/dashboard.md#booking-editor) | [bookings.yaml](examples/bookings.yaml) |
| Pick a property and message selected TVs | [Guest messages](docs/dashboard.md#multiple-properties-and-guest-messages) | [messaging.yaml](examples/messaging.yaml) |
| Add one-touch actions for fixed targets | [Preset buttons](docs/dashboard.md#optional-preset-buttons) | [presets.yaml](examples/presets.yaml) |

<details>
<summary>Preview the booking editor and guest messaging controls</summary>

<a href="docs/dashboard.md#booking-editor"><img src="docs/images/bookings.png" width="46%" alt="Booking editor with dates, guest count and notification choices"></a>
<a href="docs/dashboard.md#multiple-properties-and-guest-messages"><img src="docs/images/messaging.png" width="46%" alt="Guest message drafted for the living room TV"></a>

</details>

## Bookings

> [!WARNING]
> Saving or deleting a manual stay changes live BetterSTR data. A manual stay entered on a PMS-connected property stays in BetterSTR. It does not update the property management system (PMS) or block dates on external booking channels. Check availability in your source calendar first.

Sign in as a Home Assistant administrator to use the booking editor. Use **Bookings → New booking** to enter a stay in the property’s time zone. Choose **Manage bookings** for existing stays. PMS-synced and BetterSTR direct reservations are read-only. Guest notifications are off by default. If a save times out, check BetterSTR before retrying.

[Booking fields and limits](docs/reference.md#new-booking) · [Editing and cancellation](docs/reference.md#manage-bookings) · [References and retries](docs/reference.md#references-and-retries) · [Native calendar](docs/reference.md#native-calendar)

## TV status and communication

**Refresh status** checks the selected TV. Last TV check-in estimates the TV’s most recent report from the age returned by BetterSTR. It falls back to the API’s last-seen timestamp when the report age is unavailable. Open **Device details** for HA refresh times and the polling interval. Last HA refresh shows when Home Assistant last retrieved its status. A queued command does not confirm a power change.

[TV attributes and polling](docs/reference.md#tv-status-and-communication) · [Messaging and banners](docs/dashboard.md#multiple-properties-and-guest-messages)

### Leave launcher

For temporary access to Android settings, select the TV and confirm **Leave launcher for 10 min**. The TV opens Android Home or Settings at its next check-in. BetterSTR returns automatically when the timer expires.

For a different duration, run `betterstr.leave_launcher` with a TV entity and a whole number of minutes from 1 to 10,080 (7 days). The default is 10 minutes. [See the 15-minute automation example](docs/automations.md#leave-launcher-for-maintenance).

## Actions

In **Developer tools → Actions**, search for BetterSTR. Choose a property calendar for bookings and emergency banners. Choose a TV media player for messages and **Leave launcher**. Start with a read-only query. See the [nine actions and their inputs](docs/reference.md#actions).

## Automation examples

Start with [reading upcoming stays](docs/automations.md#read-upcoming-stays) or [refreshing a TV at arrival](docs/automations.md#refresh-the-tv-at-the-next-arrival). The [full automation guide](docs/automations.md) also covers booking events, imports, cancellations and banners. Write actions can affect guests immediately.

## Upgrading and rollback

1. Back up your HA configuration, current integration folder and card resource before replacing files.
2. Keep the existing account entry and property subentries. Update through Marketplace or HACS, or replace the integration folder manually and restart Home Assistant. Home Assistant migrates older configuration entries to property subentries automatically.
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
| Custom element missing or old buttons visible | Check for exactly one BetterSTR Controls module, correct URL and cache version. |
| Property mismatch or disabled form | Compare the calendar’s `betterstr_property_uuid` with the card configuration. Check the property has a valid named time zone. |
| TV is off but still checking in | Power and communication are independent. Compare `betterstr_power`, `betterstr_last_seen` and `betterstr_last_polled`. A separate Android box and TV screen can differ. |
| TV command queued with no change | Wait for a device check-in. Check connectivity, standby checks and [TV power settings](https://betterstr.com/help/knowledge/article/tv-network-control). |
| Rate limit or delayed updates | Wait for the retry interval. Calendar queries, imports and TV details share credential budgets with other clients. Avoid rapid retries. |
| No guest notification | Check the matching rule and delivery records in BetterSTR before trying again. A successful API response alone cannot establish delivery. |

## Privacy and permissions

Home Assistant requires administrator access for `betterstr.manage_bookings`, `betterstr.create_booking` and `betterstr.modify_booking`. Door codes are write-only. No booking action returns the door code, even to administrators. When editing a stay, leave the code blank to keep the current value.

Only grant access to trusted operators. Booking details can include guest names, contact information and private notes. The coordinator retains reservation IDs and dates for entity state. Calendar views can include guest names and the detailed management action can return confidential fields. Home Assistant service data, automation traces, backups and browser tools may retain submitted values, including door codes.

Users need calendar read access to list cached stays and calendar control to cancel a booking. Native calendar edits cannot set door codes. Internal automations may run without an interactive user. Restrict access to dashboards, scripts and configuration. Avoid embedding credentials, access codes or guest information in static YAML. Remove sensitive values before sharing screenshots, logs or traces.

## Verification and feedback

The [change log](CHANGELOG.md) covers this release. For local checks, use a checkout of the [source repository](https://github.com/vantech14/betterstr-home-assistant) with Python 3.14, an IANA time-zone database (`tzdata` on Windows) and Node.js. From the repository root run

```sh
python -B -m unittest discover -s tests
node --check custom_components/betterstr/frontend/dashboard-card.js
```

To test administrator permissions and property time zones with Home Assistant Core installed, run `python -B -m tests.ha_core` in a separate process. These tests use a temporary Home Assistant instance with simulated BetterSTR responses.

Open [tests/card.html](tests/card.html) from the source checkout in a browser. Look for a PASS count. The tests use mock Home Assistant and HTTP interfaces. They cannot confirm guest delivery, plan eligibility or migration on your installation.

For integration problems, [open an issue](https://github.com/vantech14/betterstr-home-assistant/issues) with your Home Assistant version, integration version, card URL, expected behaviour and steps to reproduce. Use synthetic examples. For account, subscription and delivery questions, see the [BetterSTR help centre](https://betterstr.com/help/knowledge/).

## Documentation and acknowledgements

- [Official BetterSTR User API reference](https://api.betterstr.com/user-api/README.md) and [interactive console](https://api.betterstr.com/user-api/docs/). Authorised console calls affect live data.
- [Home Assistant calendars](https://www.home-assistant.io/integrations/calendar/) and [automation triggers](https://www.home-assistant.io/docs/automation/trigger/).
- Thanks to BetterSTR for providing the documented User API and to the Home Assistant community for the integration platform and feedback.

## Support development

If you find the integration useful, you can support [@vantech14](https://github.com/vantech14) with an optional contribution. BetterSTR subscriptions and TV plan requirements are separate.

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/vantech14)

## Licence

Copyright © 2026 [@vantech14](https://github.com/vantech14). BetterSTR for Home Assistant is licensed under the [Apache License 2.0](LICENSE). See [NOTICE](NOTICE) for attribution.

## Trademark and affiliation notice

BetterSTR and other product names and marks belong to their respective owners. They identify compatible products and services. This independently maintained Home Assistant integration is unofficial and has no association with BetterSTR. Use of BetterSTR’s official API does not imply sponsorship, endorsement or technical support for this project.

## Important notice

> [!WARNING]
> This software is provided **AS IS** under the [Apache License 2.0](LICENSE). Booking changes, messages and TV commands can affect real guests. Verify dates, properties and recipients before enabling automations. Cloud outages, API limits and sleeping devices can delay or prevent delivery. Always maintain another way to reach guests in an emergency.
