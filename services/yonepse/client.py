import requests
from django.conf import settings


def fetch_json(path):
    response = requests.get(settings.YONEPSE_BASE_URL + path, timeout=15)
    response.raise_for_status()
    return response.json()
