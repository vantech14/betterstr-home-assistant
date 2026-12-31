# BetterSTR changelog

Stable release for Home Assistant Core 2026.12.0 and newer. Maintained by [@vantech14](https://github.com/vantech14) under Apache-2.0.

## Installation

Add BetterSTR as a custom repository in Marketplace or HACS, or follow the [manual installation guide](README.md#manual-installation-from-github). The ZIP contains the integration, dashboard card and licence. GitHub Actions checks the integration with HACS, Hassfest and the offline regression suite.

## 1.1.2 — Booking access and time zones

- Restrict booking detail, creation and modification actions to Home Assistant administrators. Review any scripts that run these actions under a non-admin account.
- Exclude door codes from all booking responses. Leave the field blank when editing to keep the existing code.
- Resolve property time zones asynchronously during coordinator updates. Calendars, sensors and booking actions reuse the resolved zones. TV timestamps use a single Auckland zone.

Restart Home Assistant after upgrading. For the bundled card, use `/betterstr/dashboard-card.js?v=1.1.2` and reload the browser.

## 1.1.1 — Leave launcher and dashboard improvements

- Leave the BetterSTR launcher for 10 minutes from the TV card, or choose a duration with `betterstr.leave_launcher`. The command takes effect at the next TV check-in.
- Keep the TV status visible and move polling information into Device details. Improve date field sizing on phones.
- Select TVs individually for messages and confirm the property before publishing an emergency banner to all its TVs.

After updating, restart Home Assistant and refresh the dashboard module URL to `/betterstr/dashboard-card.js?v=1.1.1`.

## 1.0.1 — TV check-in accuracy

- Calculate `betterstr_last_seen` from the report age and its matching HA poll time. Keep the API timestamp as `betterstr_api_last_seen` for diagnostics and fallback.
- Round recent TV check-ins to the nearest minute on the bundled card. Power events, device identifiers and polling intervals stay unchanged.
- Include the copyright notice alongside the licence in the release ZIP.

## 1.0.0 — Initial release

### TV status

- Keep reported power independent of TV check-ins and HA refresh times. Show each on the card and the existing media player, including the regular 300-second refresh interval.
- Expose the latest reported power event, its cause and time, device model, app version and plan when available. Rotate optional detail reads within a per-account budget.
- Add a targeted refresh button and one delayed check after a queued power command. Keep entity IDs, device links and the existing five-minute account schedule.

### Automation editor

Choose a property by its BetterSTR bookings calendar for the seven booking and banner actions. Select a TV by name to send a message. The integration resolves its property and numeric ID from the registry and coordinator. Existing UUID and TV ID calls remain supported. Restart Home Assistant and refresh the browser to load the new action fields.

### Booking controls

- Create bookings with all 16 documented reservation inputs. Optional fields remain absent unless supplied. Stay times in the enhanced card now use the displayed property time zone.
- Browse property stays, view protected bookings and edit active manual reservations by BetterSTR ID. Confirm the property and stay before cancellation.
- Choose **Notify guest** independently for each operation. BetterSTR handles matching rules. Delivery is unconfirmed.
- Reuse the booking logic across the card, native calendar and automation actions. Check for reference conflicts on interactive creation, keep a draft reference for retries and report partial refresh failures.
- Preserve the original seven action names, existing entity identifiers, account and property subentries, calendar, TV and banner controls. Add the response-only `betterstr.manage_bookings` query.

## Upgrade notes

Update the integration and the dashboard resource together. Reload the browser. See [installation and upgrade](README.md#upgrading-and-rollback).

## Verification and limits

Run `python -B -m unittest discover -s tests` with Python 3.14 and an IANA time-zone database. Open `tests/card.html` in a browser to exercise the shipped JavaScript offline. Both suites use synthetic records and mock HA or HTTP boundaries. They never require a BetterSTR credential. A real HA installation, authenticated API writes, delivery and registry upgrades still need separate acceptance testing.

BetterSTR exposes a create-or-replace operation. Checks for existing references cannot guarantee atomic create-only behaviour against concurrent external writers or every server-side reference normalisation collision. Prefer generated references for manual entries. A booking received by BetterSTR just before a connection failure must be verified before another submission. No automatic replay of failed writes is performed.
