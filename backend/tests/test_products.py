"""Product routes and who is allowed to use them. Embeddings are faked."""

import pytest

PRODUCT = {"name": "Wired Keyboard", "price": 20.0, "quantity": 10}
SPEC = {"markdown_content": "# Keyboard\n\n## Warranty\nTwo years."}


class FakeEmbedder:
    def embed_documents(self, texts, **kwargs):
        return [[0.1] * 768 for _ in texts]


def add_product(client, headers):
    return client.post("/products/", json=PRODUCT, headers=headers).json()["id"]


ADMIN_ONLY = [
    ("post", "/products/", PRODUCT),
    ("put", "/products/1", PRODUCT),
    ("delete", "/products/1", None),
    ("post", "/products/1/document", SPEC),
    ("put", "/products/1/document", SPEC),
    ("get", "/users/", None),
    ("patch", "/users/1/role", {"role": "admin"}),
]


@pytest.mark.parametrize("method, url, body", ADMIN_ONLY)
def test_visitor_without_a_login_gets_401(client, method, url, body):
    response = client.request(method, url, json=body)

    assert response.status_code == 401


@pytest.mark.parametrize("method, url, body", ADMIN_ONLY)
def test_customer_gets_403(client, customer_headers, method, url, body):
    response = client.request(method, url, json=body, headers=customer_headers)

    assert response.status_code == 403


def test_admin_can_create_update_and_delete(client, admin_headers):
    product_id = add_product(client, admin_headers)

    changed = {**PRODUCT, "quantity": 3}
    client.put(f"/products/{product_id}", json=changed, headers=admin_headers)
    assert client.get(f"/products/{product_id}").json()["quantity"] == 3

    assert client.delete(f"/products/{product_id}", headers=admin_headers).status_code == 204
    assert client.get(f"/products/{product_id}").status_code == 404


def test_anyone_can_list_products(client, admin_headers):
    add_product(client, admin_headers)

    response = client.get("/products/")

    assert response.status_code == 200
    assert [item["name"] for item in response.json()] == ["Wired Keyboard"]


def test_admin_can_add_a_spec_sheet(client, admin_headers, monkeypatch):
    monkeypatch.setattr("app.services.rag_ingestion.get_embedding_model", lambda: FakeEmbedder())
    product_id = add_product(client, admin_headers)

    response = client.post(f"/products/{product_id}/document", json=SPEC, headers=admin_headers)

    assert response.status_code == 201
    assert response.json()["chunk_count"] >= 1


def test_embedding_failure_does_not_show_the_raw_error(client, admin_headers, monkeypatch):
    def broken():
        raise RuntimeError("internal-detail-12345")

    monkeypatch.setattr("app.services.rag_ingestion.get_embedding_model", broken)
    product_id = add_product(client, admin_headers)

    response = client.post(f"/products/{product_id}/document", json=SPEC, headers=admin_headers)

    assert response.status_code == 502
    assert "internal-detail-12345" not in response.text
