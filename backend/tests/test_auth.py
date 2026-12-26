"""Signup, login and Google sign-in. Google's token check is faked."""

import pytest

ACCOUNT = {"email": "user@example.com", "password": "a-test-password"}


@pytest.fixture
def google_says(monkeypatch):
    """Make Google's token check return whatever the test asks for."""

    def use(email, verified=True):
        monkeypatch.setattr(
            "app.api.auth.id_token.verify_oauth2_token",
            lambda *args: {"email": email, "email_verified": verified, "sub": f"google-{email}"},
        )

    return use


def google_sign_in(client):
    return client.post("/auth/google", json={"credential": "fake-token"})


def test_signup_creates_a_customer_without_returning_the_password(client):
    response = client.post("/auth/signup", json=ACCOUNT)

    assert response.status_code == 201
    assert response.json()["role"] == "customer"
    assert "password" not in response.text


def test_signup_with_the_admin_email_is_still_a_customer(client):
    # A password signup does not prove who owns the email
    response = client.post("/auth/signup", json={**ACCOUNT, "email": "admin@example.com"})

    assert response.json()["role"] == "customer"


def test_duplicate_signup_is_rejected(client):
    client.post("/auth/signup", json=ACCOUNT)

    assert client.post("/auth/signup", json=ACCOUNT).status_code == 400


def test_login_returns_a_token(client):
    client.post("/auth/signup", json=ACCOUNT)

    response = client.post("/auth/login", json=ACCOUNT)

    assert response.status_code == 200
    assert response.json()["access_token"]


def test_login_with_a_wrong_password_fails(client):
    client.post("/auth/signup", json=ACCOUNT)

    response = client.post("/auth/login", json={**ACCOUNT, "password": "wrong"})

    assert response.status_code == 401


def test_google_sign_in_with_the_admin_email_is_admin(client, google_says):
    google_says("admin@example.com")

    assert google_sign_in(client).json()["role"] == "admin"


def test_google_sign_in_with_another_email_is_a_customer(client, google_says):
    google_says("someone@example.com")

    assert google_sign_in(client).json()["role"] == "customer"


def test_unverified_google_email_is_rejected(client, google_says):
    google_says("admin@example.com", verified=False)

    assert google_sign_in(client).status_code == 400


def test_google_sign_in_removes_a_password_someone_else_set(client, google_says):
    # Someone registers the admin email with their own password before the owner signs in
    squatter = {"email": "admin@example.com", "password": "squatter-password"}
    client.post("/auth/signup", json=squatter)
    google_says("admin@example.com")

    assert google_sign_in(client).json()["role"] == "admin"
    assert client.post("/auth/login", json=squatter).status_code == 401
