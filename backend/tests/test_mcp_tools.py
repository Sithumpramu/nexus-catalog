"""The stock and price tools, called through MCP the same way the chat agent does."""

import json

import pytest

from app.db.session import SessionLocal
from app.models.product import Product
from app.services.mcp_tools import call_tool, list_tools


@pytest.fixture(autouse=True)
def products(clean_state):
    with SessionLocal() as db:
        db.add_all(
            [
                Product(name="Wired Keyboard", price=20.0, quantity=10),
                Product(name="Mechanical Keyboard", price=89.99, quantity=0),
                Product(name="USB Mouse", price=15.0, quantity=5),
            ]
        )
        db.commit()


def run(tool, name):
    return json.loads(call_tool(tool, {"product_name": name}))["result"]


def test_both_tools_are_offered():
    assert [tool["function"]["name"] for tool in list_tools()] == ["get_stock", "get_price"]


def test_get_stock_matches_part_of_a_name_in_any_case():
    assert run("get_stock", "KEYBOARD") == [
        {"name": "Mechanical Keyboard", "quantity": 0},
        {"name": "Wired Keyboard", "quantity": 10},
    ]


def test_get_price():
    assert run("get_price", "mouse") == [{"name": "USB Mouse", "price": 15.0}]


@pytest.mark.parametrize("name", ["", "   ", "%", "_", "monitor"])
def test_blank_wildcard_and_unknown_names_match_nothing(name):
    assert run("get_stock", name) == []
