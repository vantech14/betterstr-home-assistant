# BetterSTR dashboard examples

[Setup and card registration](../README.md#dashboard) · [Overview](#arrival-departure-and-tv) · [Bookings](#booking-editor) · [Messages](#multiple-properties-and-guest-messages) · [Presets](#optional-preset-buttons)

In the dashboard editor, choose **Add card → Manual**. Paste one example at a time and replace the sample entity IDs using **Developer tools → States**. The previews show the bundled BetterSTR Controls card rendered offline with fictional data and a custom dark theme. The arrival and departure panel illustrates a standard Markdown card. Colours and date formats follow your own theme and browser.

## Arrival, departure and TV

<a href="images/overview.png"><img src="images/overview.png" width="460" alt="Next arrival on 12 July and departure on 15 July above Harbour apartment TV status, power controls and Leave launcher"></a>

This vertical stack shows two timestamp sensors above the controls. The dates use Home Assistant’s local time. Each sensor finds its own next milestone among accepted stays, so the two times can belong to different bookings.

The status indicator shows whether the TV is on, in standby or off. **TV ON** and **TV OFF** send commands. **Refresh status** checks the selected TV. Expand **Device details** for the last Home Assistant refresh, polling interval and available device information.

To access the TV’s own home screen or Android settings, choose **Leave launcher for 10 min** and confirm the TV name. The command waits for the TV’s next check-in. BetterSTR returns automatically after 10 minutes. To choose another duration, use the [Leave launcher action](automations.md#leave-launcher-for-maintenance).

A dash (—) means there is no usable timestamp. Check the sensor IDs and availability if you expect a stay. For a read-only summary, use just the Markdown card. For bookings without a TV, remove the `entity` line.

[Open the YAML file](../examples/overview.yaml)

```yaml
type: vertical-stack
cards:
  - type: markdown
    content: |
      **Next arrival**<br>
      {% set arrival = as_datetime(states('sensor.harbour_next_arrival'), none) %}
      {{ as_local(arrival).strftime('%a %d %b %Y, %H:%M') if arrival else '—' }}

      **Next departure**<br>
      {% set departure = as_datetime(states('sensor.harbour_next_departure'), none) %}
      {{ as_local(departure).strftime('%a %d %b %Y, %H:%M') if departure else '—' }}
  - type: custom:betterstr-controls
    title: Harbour apartment
    calendar: calendar.harbour_bookings
    entity: media_player.harbour_living_room
```

## Booking editor

<a href="images/bookings.png"><img src="images/bookings.png" width="400" alt="Manage bookings with July dates, guest fields, notification choices and cancellation controls"></a>

Sign in as a Home Assistant administrator. Open **Bookings → Manage bookings**, choose a date range and select **Refresh list**. Select a manual stay to edit it. The example shows a fictional booking in the property’s time zone. Leave **Notify guest** unchecked unless you intend to run notification rules.

> [!WARNING]
> Saving or cancelling changes live reservations. Review the [booking rules and retry guidance](reference.md#bookings) before making changes.

[Open the YAML file](../examples/bookings.yaml)

```yaml
type: custom:betterstr-controls
title: Harbour apartment
calendar: calendar.harbour_bookings
```

## Multiple properties and guest messages

Use the calendar’s `betterstr_property_uuid` attribute for `uuid`. A mismatched calendar and UUID disables booking controls. Configure the IDs once, then select properties and TVs by name.

<a href="images/messaging.png"><img src="images/messaging.png" width="400" alt="Living room selected for a draft welcome message, with Bedroom and Wake TV unchecked"></a>

Choose a property, then use **TV for power and launcher** to control one TV. For a standard message, tick the TVs under **TVs to receive the message** independently of that selection. In this example only the living room receives the welcome message. Verify the property and recipients before sending.

[Open the YAML file](../examples/messaging.yaml)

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

**Emergency banner** targets all linked TVs at the selected property. Choose a duration or an expiry in the browser’s local time. Confirm the property name before publishing. The card sends the expiry in UTC. Keep the returned banner ID to clear the banner early with `betterstr.clear_emergency_banner`.

## Optional preset buttons

Preset actions use the targets in their own YAML. Label them clearly if you also use a property picker. The banner expiry picker defaults to five minutes. For a fixed expiry, omit `expiry_picker` and supply an offset-aware `expires_at` under `data`.

These buttons perform live actions when pressed. A banner reaches every linked TV at the property.

[Open the YAML file](../examples/presets.yaml)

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

See the [action reference](reference.md#actions) and [automation examples](automations.md) for other options.
