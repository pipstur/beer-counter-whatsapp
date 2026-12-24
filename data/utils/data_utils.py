import re
from typing import Optional, Tuple
from playwright.sync_api import Locator
from listener import TIME_REGEX, PLUS_BEER_REGEX
from datetime import datetime, timedelta

DEBUG_UNMATCHED = False  # set to True to log unmatched messages for debugging


def extract_user_timestamp(msg: Locator) -> Tuple[str, str, Optional[str]]:
    nickname_loc = msg.locator("span[aria-label]")
    nickname = (
        nickname_loc.nth(0).get_attribute("aria-label") if nickname_loc.count() > 0 else None
    )
    nickname = nickname.replace("Maybe ", "") if nickname else "unknown"

    timestamp: Optional[str] = None
    ampm: Optional[str] = None

    span_locs = msg.locator("span")
    for i in range(span_locs.count()):
        text = span_locs.nth(i).inner_text()
        match = TIME_REGEX.search(text)
        if match:
            timestamp = match.group(0)
            upper = timestamp.upper()
            if "AM" in upper:
                ampm = "AM"
            elif "PM" in upper:
                ampm = "PM"
            break

    return timestamp or "unknown", nickname, ampm


def parse_time_12h(timestamp: str) -> tuple[int, int, str]:
    """
    Parses a WhatsApp timestamp ('10:51 AM', '10:51AM' or 24h '14:30') and returns
    hour, minute, AM/PM ('' for 24h times, which convert_to_24h leaves unchanged).
    """
    match = re.fullmatch(r"(\d{1,2}):(\d{2})\s?([AaPp][Mm])?", timestamp.strip())
    if not match:
        raise ValueError(f"Invalid timestamp format: {timestamp}")
    hour_str, minute_str, ampm = match.groups()
    return int(hour_str), int(minute_str), (ampm or "").upper()


PRE_PLAIN_REGEX = re.compile(r"\[\s*([^,\]]+?)\s*,\s*(\d{1,2})[/.](\d{1,2})[/.](\d{4})\s*\]")


def parse_pre_plain_datetime(pre: Optional[str]) -> Optional[datetime]:
    """
    Reads WhatsApp's own timestamp from a message's data-pre-plain-text, e.g.
    '[8:04 PM, 11/9/2026] Jonas: '. 12h clocks come with month/day dates (US
    locale), 24h clocks with day/month. Returns None when there is no usable date.
    """
    match = PRE_PLAIN_REGEX.search(pre or "")
    if not match:
        return None
    time_str, first, second, year = match.groups()
    try:
        hour, minute, ampm = parse_time_12h(time_str)
        month, day = (int(first), int(second)) if ampm else (int(second), int(first))
        return datetime(int(year), month, day, convert_to_24h(hour, ampm), minute)
    except ValueError:
        return None


def extract_message_datetime(msg: Locator) -> Optional[datetime]:
    """WhatsApp's own date for a message; only text and captioned messages carry one."""
    pre = msg.locator("[data-pre-plain-text]")
    if pre.count() == 0:
        return None
    return parse_pre_plain_datetime(pre.first.get_attribute("data-pre-plain-text"))


def resolve_message_date(
    timestamp_ampm: Optional[str],
    last_seen_ampm: Optional[str],
    current_date: datetime.date,
) -> datetime.date:
    if last_seen_ampm is None and timestamp_ampm == "AM":
        if datetime.now().hour >= 12:
            return current_date - timedelta(days=1)

    if last_seen_ampm == "PM" and timestamp_ampm == "AM":
        return current_date - timedelta(days=1)

    return current_date


def convert_to_24h(hour: int, ampm: str) -> int:
    if ampm == "AM" and hour == 12:
        return 0
    elif ampm == "PM" and hour != 12:
        return hour + 12
    return hour


def determine_day_rollover(
    last_hour: Optional[int],
    last_minute: Optional[int],
    current_hour: int,
    current_minute: int,
    current_date: datetime.date,
) -> datetime.date:
    if last_hour is not None and last_minute is not None:
        last_total_min = last_hour * 60 + last_minute
        current_total_min = current_hour * 60 + current_minute
        if current_total_min > last_total_min:
            return current_date - timedelta(days=1)
    return current_date


def extract_message_text(msg: Locator) -> str:
    text = msg.locator(".selectable-text")
    if text.count() == 0:
        return ""
    return text.first.inner_text().strip()


def has_view_once(msg: Locator) -> bool:
    try:
        badge = msg.locator("text=/view once/i")
        return badge.count() > 0
    except Exception:
        return False


def has_image_thumb(msg: Locator) -> bool:
    """True for photo messages, even before the 'Open picture' button has mounted.
    Quoted photos in replies don't carry this, so it won't flag text replies."""
    return msg.locator('[data-testid="image-thumb"]').count() > 0


def get_beer_count(msg: Locator) -> Optional[int]:
    """
    Returns the beer count for a message, or None if it's not beer-relevant.
    Caller is responsible for ensuring `msg` is fully rendered before calling this
    (see is_rendered) — a virtualized stub will just look like "no media, no text".
    """
    image_count = msg.locator('div[role="button"][aria-label="Open picture"]').count()
    gif_count = msg.locator('div[role="button"][aria-label="Play GIF"]').count()
    video_count = msg.locator('[data-icon="media-play"]').count()
    has_media = image_count > 0 or gif_count > 0 or video_count > 0

    if not has_media and has_view_once(msg):
        return 1

    if has_media:
        text = extract_message_text(msg).lower()
        match = PLUS_BEER_REGEX.search(text)
        if match:
            return int(match.group(1))
        if image_count > 0:
            return image_count
        if gif_count > 0:
            return gif_count
        if video_count > 0:
            return video_count
        return None

    if DEBUG_UNMATCHED:
        _log_unmatched(msg)

    return None


def _log_unmatched(msg: Locator) -> None:
    print("---- UNMATCHED ----")
    print("data-id:", msg.get_attribute("data-id"))
    print(
        "aria-labels:",
        msg.locator("[aria-label]").evaluate_all(
            "els => els.map(e => e.getAttribute('aria-label'))"
        ),
    )
    print(
        "data-icons:",
        msg.locator("[data-icon]").evaluate_all(
            "els => els.map(e => e.getAttribute('data-icon'))"
        ),
    )
    print("text:", extract_message_text(msg)[:120])
