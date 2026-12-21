from random import choice

import feedparser
import requests
from errbot import BotPlugin, botcmd

GOOGLE_IMAGE_URL = "https://www.googleapis.com/customsearch/v1"
STOCKPHOTO_RSS_URL = "https://awkwardstockphotos.com/rss"
REQUEST_TIMEOUT = 10

ANIMAL_APIS = (
    ("Random Dog", "https://dog.ceo/api/breeds/image/random", lambda data: data.get("message")),
    ("Random Cat", "https://api.thecatapi.com/v1/images/search", lambda data: data[0].get("url") if data else None),
    ("Random Fox", "https://randomfox.ca/floof/", lambda data: data.get("image")),
)

FACEPALM_URLS = (
    "https://i.imgur.com/FSjAzgr.gif",
    "https://i.imgur.com/QtFZ0PR.gif",
    "https://i.imgur.com/xgjt5AI.gif",
    "https://i.imgur.com/e6327Nd.gif",
    "https://i.imgur.com/SOATEDJ.gif",
    "https://i.imgur.com/uDNqsKs.gif",
    "https://i.imgur.com/iYxCSIx.gif",
    "https://i.imgur.com/m6jAMAE.gif",
    "https://i.imgur.com/CMYo71o.gif",
    "https://i.imgur.com/kvtwvtz.gif",
    "https://i.imgur.com/Oeelidy.gif",
    "https://i.imgur.com/NYOyGqw.gif",
    "https://i.imgur.com/X4WIDWW.gif",
    "https://i.imgur.com/GTxRRuv.gif",
    "https://i.imgur.com/GS5MDQo.jpg",
)


def extract_rss_urls(feed_url: str) -> list[str]:
    rss = feedparser.parse(feed_url)
    return [entry.link for entry in rss.entries if hasattr(entry, "link")]


class ImageBot(BotPlugin):
    def get_configuration_template(self):
        return {
            "PROJECT_KEY": "YOUR_PROJECT_KEY",
            "CX_ID": "YOUR_CX_ID",
        }

    @botcmd(template="showme")
    def showme(self, _, args):
        """Shows you an image based on the arguments.
        Example: !showme a monkey
        """
        if self.config is None:
            return (
                "This plugin needs to be configured with `!plugin config ImageBot` with a Google project.\n"
                "Get your own PROJECT_KEY and CX_ID from:\n"
                "https://stackoverflow.com/questions/34035422/google-image-search-says-api-no-longer-available"
                " for details."
            )
        if not args:
            return "Am I supposed to guess the image you want?..."

        params = {
            "key": self.config["PROJECT_KEY"],
            "cx": self.config["CX_ID"],
            "q": args,
            "imgSize": "medium",
            "searchType": "image",
        }
        try:
            response = requests.get(GOOGLE_IMAGE_URL, params=params, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            results = response.json()
        except (requests.RequestException, ValueError) as exc:
            return f"Failed to fetch image results: {exc}"

        items = results.get("items")
        if not items:
            return f"No images found for '{args}'."

        lucky_result = choice(items)
        return {"content": lucky_result["htmlTitle"], "url": lucky_result["link"]}

    @botcmd(template="showme")
    def stockphoto(self, mess, args):
        """Display dubious pictures from https://awkwardstockphotos.com/"""
        urls = extract_rss_urls(STOCKPHOTO_RSS_URL)
        if not urls:
            return "Could not find any stock photos right now."
        return {"content": "Random StockPhoto", "url": choice(urls)}

    @botcmd(template="showme")
    def facepalm(self, mess, args):
        """To use in case of real stupid mistake..."""
        return {"content": "Random Facepalm", "url": choice(FACEPALM_URLS)}

    @botcmd(template="showme")
    def fp(self, mess, args):
        """Alias on !facepalm"""
        return self.facepalm(mess, args)

    @botcmd(template="showme")
    def animals(self, mess, args):
        """Display a random animal picture (dog, cat, or fox)."""
        label, api_url, extractor = choice(ANIMAL_APIS)
        try:
            response = requests.get(api_url, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            image_url = extractor(response.json())
        except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as exc:
            return f"Failed to fetch animal image: {exc}"

        if not image_url:
            return "Could not find an animal image right now."

        return {"content": label, "url": image_url}
