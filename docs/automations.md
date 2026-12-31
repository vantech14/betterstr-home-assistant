# BetterSTR automation examples

[Back to the README](../README.md) · [Action inputs and responses](reference.md#actions) · [Privacy and permissions](../README.md#privacy-and-permissions)

Calls to `manage_bookings`, `create_booking` and `modify_booking` require administrator access when made under a user account. Restrict who can trigger automations that run without a user context. Replace the sample entity IDs before use. Start with a read-only query. Actions with a required response need a `response_variable` in a script or automation. The card shows feedback for manual actions. Background calls do not generate success notifications.

## Read upcoming stays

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

## Edit or cancel an existing manual stay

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

## Refresh the TV at the next arrival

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

## Leave launcher for maintenance

Create a **Button** helper in **Settings → Devices & services → Helpers**. Replace the helper and TV entity IDs below with your own. Keep the button on a staff dashboard. Pressing it queues the command immediately, without the confirmation shown by the BetterSTR card.

```yaml
alias: Open Android settings for maintenance
triggers:
  - trigger: state
    entity_id: input_button.harbour_tv_maintenance
    not_from: "unavailable"
    not_to:
      - "unknown"
      - "unavailable"
conditions:
  - condition: template
    value_template: "{{ trigger.from_state is not none and trigger.to_state is not none }}"
actions:
  - action: betterstr.leave_launcher
    data:
      tv_entity: media_player.harbour_living_room
      minutes: 15
mode: single
```

At its next check-in the selected TV opens Android Home or Settings. BetterSTR returns automatically after 15 minutes. Omit `minutes` for the 10-minute default, or set a whole number from 1 to 10,080. Restarting the TV or the BetterSTR app ends maintenance early.

## Respond to new bookings

The `betterstr_new_booking` event contains `property_uuid` and `reservation_id`. It fires when a later successful poll first observes an accepted reservation at an already known property. There is no startup replay. A previously pending stay can trigger it when it becomes accepted. Filter by property and confirm the current reservation before acting.

## Publish and clear a banner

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

## Importing from another calendar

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
