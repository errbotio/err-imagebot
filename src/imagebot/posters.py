import re
from random import choice

import feedparser
from errbot import BotPlugin, botcmd


def get_random_url_from_feed(feed_url: str) -> str:
    feeds = feedparser.parse(feed_url).get("entries", [])
    contents = [feed.content[0].value for feed in feeds if getattr(feed, "content", None)]
    if not contents:
        return "http://404.com"

    html = choice(contents)
    found = re.search(r"<img class='event-item-lol-image' src='([^']*)' id=", html)
    if not found:
        return "http://404.com"
    return found.group(1)


class Posters(BotPlugin):
    @botcmd(template="showme")
    def fixor(self, mess, args):
        """There ! I fixed it !
        from http://thereifixedit.files.wordpress.com/
        """
        return {
            "content": "There I fixed it !",
            "url": get_random_url_from_feed("http://feeds.feedburner.com/ThereIFixedIt"),
        }

    @botcmd(template="showme")
    def wtf(self, mess, args):
        """(De)motivates you
        from VeryDemotivational
        """
        return {
            "content": "Very demotivational !",
            "url": get_random_url_from_feed("http://feeds.feedburner.com/VeryDemotivational"),
        }
