"""Shared booking operations for the calendar, dashboard and automations."""
from datetime import datetime, timezone
import math
import re
from urllib.parse import quote
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from homeassistant.exceptions import HomeAssistantError

from .api import BetterSTRError, WriteUncertain


def property_zone(prop):
    try:
        return ZoneInfo(prop["timezone_iana"])
    except (ValueError, KeyError, TypeError, ZoneInfoNotFoundError):
        raise HomeAssistantError("Set a valid time zone in BetterSTR first.") from None


def local_time(value, zone):
    """Keep date-only values for property defaults. Never guess a DST fold."""
    try:
        if re.fullmatch(r"\d{4}-\d\d-\d\d", value):
            return datetime.fromisoformat(value).date().isoformat()
        if not re.match(r"^\d{4}-\d\d-\d\d[ T]\d\d:\d\d", value):
            raise ValueError
        dt = datetime.fromisoformat(value)
        if dt.tzinfo:
            dt = dt.astimezone(zone).replace(tzinfo=None)
    except (ValueError, TypeError, OverflowError):
        raise HomeAssistantError("Enter a valid ISO date or date and time.") from None
    if dt.replace(tzinfo=zone, fold=0).utcoffset() != dt.replace(tzinfo=zone, fold=1).utcoffset():
        raise HomeAssistantError("Choose a time outside the daylight-saving transition.")
    return dt.strftime("%Y-%m-%d %H:%M")


def prepare(data, prop, previous=None):
    """Only serialise supplied fields, including zero and explicit false."""
    fields = dict(data)
    fields.setdefault("notify", False)
    if "first_name" in fields and not fields["first_name"].strip():
        raise HomeAssistantError("Enter a first name.")
    if "reference" in fields:
        ref = fields["reference"].strip()
        if not 1 <= len(ref) <= 64 or ref.lower().startswith("direct_"):
            raise HomeAssistantError("Use 1–64 characters and avoid the direct_ prefix.")
        fields["reference"] = ref
    if "total_amount" in fields:
        amount = fields["total_amount"]
        if isinstance(amount, bool) or not math.isfinite(amount) or amount < 0:
            raise HomeAssistantError("Enter a non-negative total.")
    if "guests" in fields and (type(fields["guests"]) is not int or fields["guests"] < 1):
        raise HomeAssistantError("Guest count must be a positive whole number.")
    if "currency" in fields:
        code = fields["currency"].strip().upper()
        if not re.fullmatch("[A-Z]{3}", code):
            raise HomeAssistantError("Use a three-letter ISO currency code.")
        fields["currency"] = code
    if any(k in fields for k in ("check_in", "check_out", "booking_date")):
        zone = property_zone(prop)
        for key in ("check_in", "check_out", "booking_date"):
            if key in fields:
                fields[key] = local_time(fields[key], zone)
        stay = previous or {}
        start = fields.get("check_in") or stay.get("arrival_date")
        end = fields.get("check_out") or stay.get("departure_date")
        if start and end:
            a = datetime.fromisoformat(local_time(start, zone))
            b = datetime.fromisoformat(local_time(end, zone))
            days = (b.date() - a.date()).days
            if days < 0 or days > 365 or (len(start) > 10 and len(end) > 10 and b <= a):
                raise HomeAssistantError("Checkout must follow arrival, within 365 nights.")
    return fields


def editable(row):
    return (str(row.get("id", "")).startswith("manual_")
            and row.get("status") in ("accepted", "pending")
            and not row.get("pms_synced") and not row.get("direct_booking"))


def view(row, detail=False):
    """Never pass through raw API records, guest links or property metadata."""
    keys = ["id", "status", "guest_name", "arrival_date", "departure_date", "platform_id"]
    if detail:
        keys.extend(("first_name", "last_name", "guest_email", "guest_phone", "email",
                     "phone", "guests", "door_code", "notes", "total_amount", "total_price",
                     "currency", "booking_date"))
    return {**{k: row[k] for k in keys if k in row}, "editable": editable(row)}


async def browse(coordinator, uuid, query):
    client = coordinator.client
    if key := query.get("reservation"):
        _, row = await client.reservation_for_property(uuid, key)
        if row.get("id") != key:
            raise HomeAssistantError("Select the reservation again.")
        return {"reservation": view(row, True)}
    start, end = query.get("start"), query.get("end")
    try:
        if not start or not end or not re.fullmatch(r"\d{4}-\d\d-\d\d", start) or not re.fullmatch(r"\d{4}-\d\d-\d\d", end):
            raise ValueError
        if not 0 <= (datetime.fromisoformat(end) - datetime.fromisoformat(start)).days <= 366:
            raise ValueError
    except ValueError:
        raise HomeAssistantError("Select a date range of up to one year.") from None
    rows = []
    async for row in client.reservations(property_uuid=uuid, checkout_from=start, checkin_to=end):
        if (row.get("property") or {}).get("uuid") == uuid and row.get("status") != "cancelled":
            rows.append(view(row))
    return {"reservations": rows}


async def save(coordinator, uuid, action, data):
    """Serialise writes per credential. Never replay a POST on a network failure."""
    client = coordinator.client
    fields = dict(data)
    async with coordinator.booking_lock:
        prop = coordinator.data["properties"].get(uuid)
        if not prop:
            raise HomeAssistantError("Property unavailable.")
        if action == "create_booking":
            generated = "reference" not in fields
            fields.setdefault("reference", f"ha-{uuid4().hex}")
            protect = fields.pop("create_only", False)
            fields = prepare(fields, prop)
            stay = (uuid, fields["check_in"], fields["check_out"])
            if generated and stay in coordinator.uncertain_creates:
                fields["reference"] = coordinator.uncertain_creates[stay]
                fields["notify"] = False
                protect = True
            if protect:
                # The API normalises references before matching. Check account-wide.
                ref = fields["reference"]
                if ref in (".", "..") or not re.fullmatch(r"[a-zA-Z0-9._-]+", ref):
                    raise HomeAssistantError("Use letters, numbers, dot, underscore or hyphen in a dashboard reference.")
                try:
                    await client.request("/reservations/" + quote(ref, safe=""))
                except BetterSTRError as err:
                    if err.status != 404:
                        raise
                else:
                    raise HomeAssistantError("Reference already exists. Review the booking before editing it.")
                # A lookup by reference can also return 404 on an ambiguous match.
                async for _ in client.reservations(platform_id=ref):
                    raise HomeAssistantError("Reference already in use. Select an existing booking.")
            try:
                result = await client.request("/reservations", "POST", body={**fields, "property_uuid": uuid})
                reservation = result.get("reservation")
                if not isinstance(reservation, dict) or not reservation.get("id"):
                    raise WriteUncertain("Check BetterSTR before retrying.")
                rid = reservation["id"]
            except WriteUncertain:
                if generated:
                    coordinator.uncertain_creates[stay] = fields["reference"]
                raise
            if generated:
                coordinator.uncertain_creates.pop(stay, None)
        else:
            key = fields.pop("reservation")
            _, row = await client.reservation_for_property(uuid, key)
            if not editable(row):
                raise HomeAssistantError("Only active manual reservations can be changed.")
            rid = row["id"]
            path = "/reservations/" + quote(rid, safe="")
            if action == "cancel_booking":
                result = await client.request(path + "/cancel", "POST", body={"notify": fields.get("notify", False)})
            else:
                if title := fields.pop("_calendar_title", None):
                    if title != (row.get("guest_name") or "BetterSTR booking"):
                        fields["first_name"] = title
                        fields["last_name"] = ""
                    for k, source in (("check_in", "arrival_date"), ("check_out", "departure_date")):
                        if row.get(source) and local_time(row[source], property_zone(prop)) == fields[k]:
                            fields.pop(k)
                fields = prepare(fields, prop, row)
                if not fields.keys() - {"notify"}:
                    raise HomeAssistantError("Change at least one booking field.")
                result = await client.request(path, "PATCH", body=fields)
        coordinator.booking_revisions[uuid] += 1
        response = {"reservation_id": rid, "notified": result.get("notified")}
        if action == "create_booking":
            response.update(reference=fields["reference"], created=result.get("created"))
        try:
            if listener := coordinator.calendar_listeners.get(uuid):
                listener()
            await coordinator.async_request_refresh()
            response["refresh_pending"] = not coordinator.last_update_success or coordinator.data["reservations"] is None
        except Exception:
            # The write has committed. A failed refresh must never invite a second POST.
            response["refresh_pending"] = True
        return response
