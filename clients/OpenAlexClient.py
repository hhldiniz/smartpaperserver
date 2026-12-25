import html
import json
import os
import re
import ssl
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import certifi


class OpenAlexClient:
    """Searches articles in OpenAlex (https://developers.openalex.org)."""

    URL = "https://api.openalex.org/works"
    RESULTS_PER_SEARCH = 25
    TIMEOUT_SECONDS = 15

    def search_titles(self, key):
        """Return the titles of the articles that match the key, the most relevant first."""
        response = self._get({"search": key, "filter": "type:article", "select": "display_name",
                              "per_page": self.RESULTS_PER_SEARCH})
        titles = [self.__clean_title(work["display_name"] or "") for work in response["results"]]
        return [title for title in titles if title]

    def _get(self, params):
        request = Request(f"{self.URL}?{urlencode(params)}")
        api_key = os.environ.get("OPENALEX_API_KEY")
        if api_key:
            # Sent as a header, and not in the URL, to keep it out of logs.
            request.add_header("Authorization", f"Bearer {api_key}")
        context = ssl.create_default_context()
        context.load_verify_locations(certifi.where())
        with urlopen(request, context=context, timeout=self.TIMEOUT_SECONDS) as response:
            return json.load(response)

    @staticmethod
    def __clean_title(title):
        # Titles may have markup, such as <i>, and HTML entities.
        title = re.sub(r"</?[a-zA-Z][^<>]*>", "", title)
        return " ".join(html.unescape(title).split())
