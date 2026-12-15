import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from django.conf import settings


class APIError(Exception):
    def __init__(self, status):
        self.status = status


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


# Service DNS inside Compose must not go through the executor proxy.
opener = build_opener(ProxyHandler({}), NoRedirect())


def request(path, *, query=None, data=None):
    url = f"{settings.BACKEND_URL}/api/v1/{path}"
    if query:
        url += f"?{urlencode(query)}"
    payload = json.dumps(data).encode() if data is not None else None
    headers = {"Accept": "application/json"}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    try:
        with opener.open(
            Request(url, data=payload, headers=headers), timeout=4
        ) as result:
            return json.load(result)
    except HTTPError as exc:
        exc.close()
        raise APIError(exc.code) from None
    except (URLError, OSError, ValueError):
        raise APIError(503) from None
