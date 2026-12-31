from random import choice

from errbot import BotPlugin, botcmd

try:
    from .imagebot import extract_rss_urls
except ImportError:
    from imagebot import extract_rss_urls


class Cartoons(BotPlugin):
    @botcmd(template="showme")
    def xkcd(self, mess, args):
        """Display random XKCD from RSS feed from https://xkcd.com"""
        urls = extract_rss_urls("https://xkcd.com/rss.xml")
        if not urls:
            return "Could not find any XKCD cartoons right now."
        return {"content": "Random XKCD", "url": choice(urls)}
