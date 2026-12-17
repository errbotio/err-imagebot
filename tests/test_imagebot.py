import importlib.metadata
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
import requests
from errbot.utils import entry_point_plugins, find_roots

from imagebot.imagebot import FACEPALM_URLS, GOOGLE_IMAGE_URL, extract_rss_urls
from imagebot.posters import get_random_url_from_feed

pytest_plugins = ["errbot.backends.test"]


class TestPackaging:
    @pytest.mark.parametrize(
        ("entry_point_name", "expected_class"),
        [
            ("imagebot", "ImageBot"),
            ("cartoons", "Cartoons"),
            ("posters", "Posters"),
        ],
    )
    def test_entry_points_registered(self, entry_point_name, expected_class):
        eps = importlib.metadata.entry_points(group="errbot.plugins")
        names = [ep.name for ep in eps]
        assert entry_point_name in names

        ep = next(ep for ep in eps if ep.name == entry_point_name)
        plugin_cls = ep.load()
        assert plugin_cls.__name__ == expected_class

    @pytest.mark.parametrize("plug_filename", ["imagebot.plug", "cartoons.plug", "posters.plug"])
    def test_entry_point_discovers_plug_files(self, plug_filename):
        paths = entry_point_plugins("errbot.plugins")
        plug_files = [Path(p) / plug_filename for p in paths if (Path(p) / plug_filename).exists()]
        assert plug_files, f"Expected {plug_filename} to be discoverable via errbot.plugins entry point"

    def test_entry_point_includes_templates(self):
        paths = entry_point_plugins("errbot.plugins")
        templates = [
            Path(p) / "templates" / "showme.md" for p in paths if (Path(p) / "templates" / "showme.md").exists()
        ]
        assert templates, "Expected templates/showme.md to be packaged with imagebot"

    def test_repo_root_discovers_plug_dir(self):
        repo_root = Path(__file__).resolve().parent.parent
        roots = find_roots(str(repo_root))
        expected = str(repo_root / "src" / "imagebot")
        assert expected in roots


class TestHelpers:
    def test_extract_rss_urls(self):
        fake_feed = SimpleNamespace(
            entries=[
                SimpleNamespace(link="https://example.com/1"),
                SimpleNamespace(title="missing link"),
                SimpleNamespace(link="https://example.com/2"),
            ]
        )
        with patch("feedparser.parse", return_value=fake_feed) as mock_parse:
            urls = extract_rss_urls("https://example.com/rss")

        mock_parse.assert_called_once_with("https://example.com/rss")
        assert urls == ["https://example.com/1", "https://example.com/2"]

    def test_get_random_url_from_feed_extracts_image(self):
        entry = SimpleNamespace(
            content=[
                SimpleNamespace(
                    value="<p><img class='event-item-lol-image' src='https://example.com/img.jpg' id='123'/></p>"
                )
            ]
        )
        with patch("feedparser.parse", return_value={"entries": [entry]}):
            url = get_random_url_from_feed("https://example.com/feed")
        assert url == "https://example.com/img.jpg"

    def test_get_random_url_from_feed_no_match_returns_404(self):
        entry = SimpleNamespace(content=[SimpleNamespace(value="<p>No matching image tag</p>")])
        with patch("feedparser.parse", return_value={"entries": [entry]}):
            url = get_random_url_from_feed("https://example.com/feed")
        assert url == "http://404.com"

    def test_get_random_url_from_feed_empty_entries_returns_404(self):
        with patch("feedparser.parse", return_value={"entries": [SimpleNamespace()]}):
            url = get_random_url_from_feed("https://example.com/feed")
        assert url == "http://404.com"


class TestImageBotCommands:
    def test_all_plugins_load_and_show_in_status(self, testbot):
        testbot.push_message("!status plugins")
        response = testbot.pop_message()
        assert "ImageBot" in response
        assert "Cartoons" in response
        assert "Posters" in response

    def test_showme_unconfigured(self, testbot):
        plugin = testbot.bot.plugin_manager.plugins["ImageBot"]
        plugin.config = None

        testbot.push_message("!showme a monkey")
        response = testbot.pop_message()
        assert "!plugin config ImageBot" in response

    def test_showme_missing_args(self, testbot):
        plugin = testbot.bot.plugin_manager.plugins["ImageBot"]
        plugin.config = {"PROJECT_KEY": "test-key", "CX_ID": "test-cx"}

        testbot.push_message("!showme")
        response = testbot.pop_message()
        assert "Am I supposed to guess the image you want?..." in response

    def test_showme_success(self, testbot):
        plugin = testbot.bot.plugin_manager.plugins["ImageBot"]
        plugin.config = {"PROJECT_KEY": "test-key", "CX_ID": "test-cx"}

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "items": [
                {"htmlTitle": "Funny Monkey", "link": "https://example.com/monkey.jpg"},
            ]
        }
        with patch("requests.get", return_value=mock_response) as mock_get:
            testbot.push_message("!showme a monkey")
            response = testbot.pop_message()

        mock_get.assert_called_once_with(
            GOOGLE_IMAGE_URL,
            params={
                "key": "test-key",
                "cx": "test-cx",
                "q": "a monkey",
                "imgSize": "medium",
                "searchType": "image",
            },
            timeout=10,
        )
        assert "Funny Monkey" in response
        assert "https://example.com/monkey.jpg" in response

    def test_showme_no_results(self, testbot):
        plugin = testbot.bot.plugin_manager.plugins["ImageBot"]
        plugin.config = {"PROJECT_KEY": "test-key", "CX_ID": "test-cx"}

        mock_response = MagicMock()
        mock_response.json.return_value = {"items": []}
        with patch("requests.get", return_value=mock_response):
            testbot.push_message("!showme nonexistent")
            response = testbot.pop_message()

        assert "No images found for 'nonexistent'." in response

    def test_showme_request_error(self, testbot):
        plugin = testbot.bot.plugin_manager.plugins["ImageBot"]
        plugin.config = {"PROJECT_KEY": "test-key", "CX_ID": "test-cx"}

        with patch("requests.get", side_effect=requests.RequestException("network error")):
            testbot.push_message("!showme cats")
            response = testbot.pop_message()

        assert "Failed to fetch image results" in response

    def test_stockphoto_success(self, testbot):
        fake_feed = SimpleNamespace(entries=[SimpleNamespace(link="https://awkwardstockphotos.com/photo1.jpg")])
        with patch("feedparser.parse", return_value=fake_feed) as mock_parse:
            testbot.push_message("!stockphoto")
            response = testbot.pop_message()

        mock_parse.assert_called_once_with("http://awkwardstockphotos.com/rss")
        assert "Random StockPhoto" in response
        assert "https://awkwardstockphotos.com/photo1.jpg" in response

    def test_stockphoto_empty_feed(self, testbot):
        fake_feed = SimpleNamespace(entries=[])
        with patch("feedparser.parse", return_value=fake_feed):
            testbot.push_message("!stockphoto")
            response = testbot.pop_message()

        assert "Could not find any stock photos right now." in response

    @pytest.mark.parametrize("cmd", ["!facepalm", "!fp"])
    def test_facepalm_commands(self, testbot, cmd):
        testbot.push_message(cmd)
        response = testbot.pop_message()
        assert "Random Facepalm" in response
        assert any(url in response for url in FACEPALM_URLS)

    def test_animals_success(self, testbot):
        html = b"""
        <html><body>
            <div class="entry">
                <p><img src="https://example.com/animal.gif" /></p>
                <p>Sneaky cat</p>
            </div>
        </body></html>
        """
        mock_response = MagicMock(content=html)
        with patch("requests.get", return_value=mock_response) as mock_get:
            testbot.push_message("!animals")
            response = testbot.pop_message()

        mock_get.assert_called_once_with("http://animalsbeingdicks.com/random", timeout=10)
        assert "Sneaky cat" in response
        assert "https://example.com/animal.gif" in response

    def test_animals_missing_entry(self, testbot):
        mock_response = MagicMock(content=b"<html><body><p>Empty</p></body></html>")
        with patch("requests.get", return_value=mock_response):
            testbot.push_message("!animals")
            response = testbot.pop_message()

        assert "Could not find an animal image right now." in response

    def test_animals_request_error(self, testbot):
        with patch("requests.get", side_effect=requests.RequestException("timeout")):
            testbot.push_message("!animals")
            response = testbot.pop_message()

        assert "Failed to fetch animal image" in response


class TestCartoonsCommands:
    def test_dilbert_success(self, testbot):
        popular = SimpleNamespace(entries=[SimpleNamespace(link="https://dilbert.com/strip/1")])
        daily = SimpleNamespace(entries=[SimpleNamespace(link="https://dilbert.com/strip/2")])
        with patch("feedparser.parse", side_effect=[popular, daily]) as mock_parse:
            testbot.push_message("!dilbert")
            response = testbot.pop_message()

        assert mock_parse.call_count == 2
        assert "Random Dilbert" in response
        assert any(url in response for url in ("https://dilbert.com/strip/1", "https://dilbert.com/strip/2"))

    def test_dilbert_empty_feeds(self, testbot):
        empty = SimpleNamespace(entries=[])
        with patch("feedparser.parse", side_effect=[empty, empty]):
            testbot.push_message("!dilbert")
            response = testbot.pop_message()

        assert "Could not find any Dilbert cartoons right now." in response

    def test_xkcd_success(self, testbot):
        fake_feed = SimpleNamespace(entries=[SimpleNamespace(link="https://xkcd.com/353/")])
        with patch("feedparser.parse", return_value=fake_feed) as mock_parse:
            testbot.push_message("!xkcd")
            response = testbot.pop_message()

        mock_parse.assert_called_once_with("https://xkcd.com/rss.xml")
        assert "Random XKCD" in response
        assert "https://xkcd.com/353/" in response

    def test_xkcd_empty_feed(self, testbot):
        fake_feed = SimpleNamespace(entries=[])
        with patch("feedparser.parse", return_value=fake_feed):
            testbot.push_message("!xkcd")
            response = testbot.pop_message()

        assert "Could not find any XKCD cartoons right now." in response


class TestPostersCommands:
    def test_fixor_success(self, testbot):
        entry = SimpleNamespace(
            content=[
                SimpleNamespace(value="<img class='event-item-lol-image' src='https://example.com/fixor.jpg' id='p1'/>")
            ]
        )
        with patch("feedparser.parse", return_value={"entries": [entry]}) as mock_parse:
            testbot.push_message("!fixor")
            response = testbot.pop_message()

        mock_parse.assert_called_once_with("http://feeds.feedburner.com/ThereIFixedIt")
        assert "There I fixed it !" in response
        assert "https://example.com/fixor.jpg" in response

    def test_wtf_success(self, testbot):
        entry = SimpleNamespace(
            content=[
                SimpleNamespace(value="<img class='event-item-lol-image' src='https://example.com/wtf.jpg' id='p2'/>")
            ]
        )
        with patch("feedparser.parse", return_value={"entries": [entry]}) as mock_parse:
            testbot.push_message("!wtf")
            response = testbot.pop_message()

        mock_parse.assert_called_once_with("http://feeds.feedburner.com/VeryDemotivational")
        assert "Very demotivational !" in response
        assert "https://example.com/wtf.jpg" in response

    def test_wtf_fallback_404(self, testbot):
        with patch("feedparser.parse", return_value={"entries": []}):
            testbot.push_message("!wtf")
            response = testbot.pop_message()

        assert "Very demotivational !" in response
        assert "http://404.com" in response
