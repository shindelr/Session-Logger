"""Client for each Station.api value."""

from collections.abc import Callable

import httpx

from clients import Client
from clients.coops import CoopsClient
from clients.ndbc import NdbcClient

CLIENTS: dict[str, Callable[[httpx.AsyncClient], Client]] = {"ndbc": NdbcClient, "coops": CoopsClient}


def build_clients(http: httpx.AsyncClient) -> dict[str, Client]:
    """Every client, sharing one HTTP client."""
    return {api: make(http) for api, make in CLIENTS.items()}
