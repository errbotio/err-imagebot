import re
from random import choice

import feedparser
from errbot import BotPlugin, botcmd

THERE_I_FIXED_IT_FEED = "https://feeds.feedburner.com/ThereIFixedIt"
VERY_DEMOTIVATIONAL_FEED = "https://feeds.feedburner.com/VeryDemotivational"


def _extract_entry_url(entry) -> str | None:
    thumbnails = getattr(entry, "media_thumbnail", None) or (
        entry.get("media_thumbnail") if isinstance(entry, dict) else None
    )
    if thumbnails and isinstance(thumbnails, list):
        thumb_url = thumbnails[0].get("url") if isinstance(thumbnails[0], dict) else getattr(thumbnails[0], "url", None)
        if thumb_url:
            return thumb_url

    contents = getattr(entry, "content", None) or (entry.get("content") if isinstance(entry, dict) else None)
    if contents:
        first = contents[0]
        html = first.get("value") if isinstance(first, dict) else getattr(first, "value", "")
        if html:
            found = re.search(r"<img[^>]+src=['\"]([^'\"]+)['\"]", html)
            if found:
                return found.group(1)

    link = getattr(entry, "link", None) or (entry.get("link") if isinstance(entry, dict) else None)
    return link or None


def get_random_url_from_feed(feed_url: str) -> str | None:
    entries = feedparser.parse(feed_url).get("entries", [])
    urls = [url for entry in entries if (url := _extract_entry_url(entry))]
    if not urls:
        return None
    return choice(urls)


class Posters(BotPlugin):
    @botcmd(template="showme")
    def fixor(self, mess, args):
        """There ! I fixed it !
        from https://feeds.feedburner.com/ThereIFixedIt
        """
        url = get_random_url_from_feed(THERE_I_FIXED_IT_FEED)
        if not url:
            return "Could not find any posters right now."
        return {"content": "There I fixed it !", "url": url}

    @botcmd(template="showme")
    def wtf(self, mess, args):
        """(De)motivates you
        from https://feeds.feedburner.com/VeryDemotivational
        """
        url = get_random_url_from_feed(VERY_DEMOTIVATIONAL_FEED)
        if not url:
            return "Could not find any posters right now."
        return {"content": "Very demotivational !", "url": url}
