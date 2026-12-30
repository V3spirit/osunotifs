from ossapi import Event, Ossapi, UserLookupKey
from ossapi.models import EventType
from os import environ
from dotenv import load_dotenv
from datetime import datetime, timedelta, timezone
from time import sleep
from requests import post
import logging
logger = logging.getLogger(__name__)

def get_new_events(
    api: Ossapi, userid: int, processed_events: set[tuple[int, datetime]]
) -> list[Event]:
    result: list[Event] = []
    events = api.user_recent_activity(userid, limit=2)
    for event in reversed(events):
        if (
            event.type == EventType.RANK_LOST
            and (event.id, event.created_at) not in processed_events
        ):
            result.append(event)
            logger.info(f"Found new event {event.beatmap} at {event.created_at}")
    return result


def process_event(event: Event, ntfy_topic: str):
    title = "osu! - #1 Lost"
    message = (
        f"Beatmap: {event.beatmap.title}\n{event.beatmap.url}\nMode: {event.mode}\n"
    )
    url = event.beatmap.url
    headers = {"Title": title, "Priority": "high", "Click": url}
    response = post(
        f"https://ntfy.sh/{ntfy_topic}",
        data=message.encode("utf-8"),
        headers=headers,
        timeout=15,
    )
    response.raise_for_status()


def purge_processed_events(processed_events: set[tuple[int, datetime]]):
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    processed_events.difference_update({e for e in processed_events if e[1] < cutoff})


def main():
    logging.basicConfig(level=logging.INFO)
    _ = load_dotenv()
    client_id = int(environ["CLIENT_ID"])
    client_secret = environ["CLIENT_SECRET"]
    ntfy_topic = environ["NTFY_TOPIC"]
    username = environ["OSU_USERNAME"]
    logger.debug("Environment variables loaded")
    processed_events: set[tuple[int, datetime]] = set()
    api = Ossapi(client_id, client_secret)
    logger.debug("API connected")
    userid = api.user(username, key=UserLookupKey.USERNAME).id
    logger.debug(f"Searching for user {username} ({userid})")
    for event in get_new_events(api, userid, processed_events):
        processed_events.add((event.id, event.created_at))
    while True:
        sleep(20)
        purge_processed_events(processed_events)
        events = get_new_events(api, userid, processed_events)
        for event in events:
            process_event(event, ntfy_topic)
            processed_events.add((event.id, event.created_at))
