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

    def search(self, key):
        """Return the title, link, authors and year of the matching articles, the most relevant first."""
        response = self._get({"search": key, "filter": "type:article", "per_page": self.RESULTS_PER_SEARCH,
                              "select": "id,display_name,doi,primary_location,authorships,publication_year"})
        articles = [self.__to_article(work) for work in response["results"]]
        return [article for article in articles if article["title"]]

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

    @classmethod
    def __to_article(cls, work):
        link = work["doi"] or (work["primary_location"] or {}).get("landing_page_url") or work["id"]
        authors = [authorship["author"]["display_name"] for authorship in work["authorships"]]
        return {
            "title": cls.__clean_title(work["display_name"] or ""),
            # Links come from third parties: anything else, such as "javascript:", is not safe to open.
            "link": link if link.startswith(("http://", "https://")) else work["id"],
            "authors": [author for author in authors if author],
            "year": work["publication_year"]
        }

    @staticmethod
    def __clean_title(title):
        # Titles may have markup, such as <i>, and HTML entities.
        title = re.sub(r"</?[a-zA-Z][^<>]*>", "", title)
        return " ".join(html.unescape(title).split())
