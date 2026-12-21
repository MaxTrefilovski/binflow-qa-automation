from concurrent.futures import ThreadPoolExecutor

import pytest
import requests


def stock(api):
    return api("stock").json()


def test_session_required(url, api):
    assert requests.post(url + "/stock", json={}, timeout=5).status_code == 401
    assert api("logout").ok
    assert api("stock").status_code == 401


def test_catalog(api):
    assert api("create", sku="AA", name="Bag").status_code == 200
    assert api("create", sku="AA", name="Other").status_code == 409
    assert stock(api)["items"]["AA"]["name"] == "Bag"
    assert api("rename", sku="AA", name="New").ok
    assert stock(api)["items"]["AA"] == {"name": "New", "A": 0, "B": 0}


@pytest.mark.parametrize("op,qty,dest,status", [
    ("receive", 0, "B", 400), ("ship", -1, "B", 400),
    ("move", 1, "A", 400), ("move", 33, "B", 409),
    ("ship", 33, "B", 409), ("count", -1, "B", 400),
    ("count", 1.5, "B", 400), ("receive", True, "B", 400),
    ("receive", "5", "B", 400), ("receive", 1000000, "B", 400),
])
def test_rejection_is_atomic(api, op, qty, dest, status):
    before = stock(api)
    assert api(op, sku="BX-01", bin="A", qty=qty, to=dest).status_code == status
    assert stock(api) == before


def test_transfer_conserves_total(api):
    assert api("move", sku="BX-01", bin="A", to="B", qty=32).ok
    item = stock(api)["items"]["BX-01"]
    assert (item["A"], item["B"]) == (0, 44)


def test_count_replaces_balance(api):
    for amount in (999999, 2, 0):
        assert api("count", sku="BX-01", bin="A", qty=amount).ok
        assert stock(api)["items"]["BX-01"]["A"] == amount


def test_two_shipments_compete_for_last_units(api):
    def ship(_):
        return api("ship", sku="TP-04", bin="A", qty=9).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(ship, range(2))) == [200, 409]
    state = stock(api)
    assert state["items"]["TP-04"]["A"] == 0
    assert len(state["log"]) == 1
