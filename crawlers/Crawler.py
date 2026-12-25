import re
import ssl
import urllib.request as request
from urllib.parse import quote_plus

import certifi
from bs4 import BeautifulSoup


class Crawler:
    TIMEOUT_SECONDS = 15
    HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; SmartPaper/1.0)"}

    def __init__(self, original_url):
        self.__original_target = original_url
        self.__target = self.__original_target

    def get_original_target(self):
        return self.__original_target

    def get_target(self):
        return self.__target

    def set_target(self, target):
        self.__target = target

    def reset_target(self):
        self.set_target(self.get_original_target())

    def set_main_key(self, new_key):
        self._fill_placeholder("main_key", new_key)

    def send_request(self):
        context = ssl.create_default_context()
        context.load_verify_locations(certifi.where())
        req = request.Request(self.get_target(), headers=self.HEADERS)
        with request.urlopen(req, context=context, timeout=self.TIMEOUT_SECONDS) as response:
            return response.read()

    def parse(self):
        return BeautifulSoup(self.send_request(), 'html5lib')

    def search(self, args):
        self._clean_url()
        if isinstance(args, dict):
            return self.parse().find_all(attrs=args)
        return self.parse().find_all(args)

    def search_by_tag_and_class(self, tag, value):
        self._clean_url()
        return self.parse().find_all(tag, class_=value)

    def _fill_placeholder(self, name, value):
        self.set_target(self.get_target().replace("{{" + name + "}}", quote_plus(value)))

    def _clean_url(self):
        self.set_target(re.sub(r"{{\w+}}", "", self.get_target()))
