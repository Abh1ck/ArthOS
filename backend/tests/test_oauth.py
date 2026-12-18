from urllib.parse import parse_qs, urlsplit
from types import SimpleNamespace
from datetime import timedelta

import httpx
from google.oauth2 import id_token
from pydantic import SecretStr
from app.api.v1.accounts import attempts
from app.db.base import utc_now
from app.models.workspace import oauth
from tests.test_api_v1 import api_client, _auth


def test_authentication_flows(api_client, monkeypatch):
    client, _, _, demo = api_client
    settings = client.app.state.settings
    base = "/api/v1/"
    auth = base + "auth/"
    origin = "http://127.0.0.1:5173"
    callback = origin + "/oauth/callback"
    monkeypatch.setattr(settings, "google_client_id", "test.apps.googleusercontent.com")
    monkeypatch.setattr(settings, "google_client_secret", SecretStr("test-only"))
    monkeypatch.setattr(settings, "google_redirect_uri", callback)
    config = client.get(auth + "google", headers={"Origin": origin})
    assert config.json() == {"enabled": True}
    assert config.headers["access-control-allow-origin"] == origin
    assert "access-control-allow-origin" not in client.get(
        auth + "google", headers={"Origin": "https://example.org"}).headers

    def post(path, **body):
        attempts.clear()
        return client.post(auth + path, json=body)

    def profile(token):
        return client.get(base + "profile", headers=_auth(token))

    creds = dict(email="Owner@example.org", password="sample password")
    fields = dict(name="Test Owner", shop="Shop", phone="+919999999999", city="Test",
                  nature="Shop", category="Retail", address="Test street", language="Hindi")
    for field, value in [("name", " "), ("phone", "123"), ("shop", ""), ("language", "Other")]:
        assert post("register", **creds, profile={**fields, field: value}).status_code == 422
    for field, value in [("email", "no"), ("password", "short"), ("password", " " * 10)]:
        assert post("register", **{**creds, field: value}, profile=fields).status_code == 422
    owner = post("register", **creds, profile=fields).json()["access_token"]
    assert profile(owner).json()["language"] == "Hindi"
    duplicate = post("register", **creds, profile=fields)
    assert duplicate.status_code == 409 and "already registered" in duplicate.text
    assert client.post(auth + "logout", headers=_auth(owner)).is_success
    assert profile(owner).status_code == 401
    assert profile(post("login", **creds).json()["access_token"]).json()["shop"] == "Shop"

    claims = dict(sub="test-sub", email_verified=True, email="new@example.org")
    exchanges = []

    def start():
        data = post("google/start").json()
        url = urlsplit(data["url"])
        query = parse_qs(url.query)
        assert url.hostname == "accounts.google.com"
        assert query["redirect_uri"] == [callback] and query["code_challenge_method"] == ["S256"]
        assert query["state"] == [data["state"]] and query["prompt"] == ["select_account"]
        claims["nonce"] = query["nonce"][0]
        return dict(code="sample", state=data["state"], proof=data["proof"], language="Kannada")

    def exchange(url, data, timeout):
        assert url == "https://oauth2.googleapis.com/token" and data["redirect_uri"] == callback
        assert data["grant_type"] == "authorization_code" and data["code_verifier"]
        exchanges.append(True)
        return httpx.Response(200, request=httpx.Request("POST", url), json={"id_token": "test"})

    def verify(token, request, audience):
        assert token == "test" and audience == settings.google_client_id
        return claims

    monkeypatch.setattr(httpx, "post", exchange)
    monkeypatch.setattr(id_token, "verify_oauth2_token", verify)
    def finish(body):
        return post("google/finish", **body)

    body = start()
    for field in ("state", "proof"):
        assert finish({**body, field: "wrong"}).status_code == 400
    with client.app.state.session_factory.begin() as db:
        db.execute(oauth.update().values(expires=utc_now() - timedelta(seconds=10)))
    assert finish(body).status_code == 400 and not exchanges
    for key, bad in [("nonce", "wrong"), ("email_verified", False), ("email", "owner@arthos-demo.invalid")]:
        body = start()
        old = claims[key]
        claims[key] = bad
        assert finish(body).status_code == 401
        claims[key] = old
        assert finish(body).status_code == 400

    body = start()
    first = finish(body).json()
    assert first["onboarding"] and profile(first["access_token"]).json()["language"] == "Kannada"
    assert finish(body).status_code == 400
    assert client.post(auth + "logout", headers=_auth(first["access_token"])).is_success
    again = finish(start()).json()
    assert "onboarding" not in again and profile(again["access_token"]).json()["shop"] == "My business"
    claims.update(sub="different", email=creds["email"])
    challenge = finish(start()).json()
    assert "access_token" not in challenge
    link = dict(**creds, ticket=challenge["link_ticket"])
    assert post("google/link", **{**link, "password": "wrong password"}).status_code == 401
    assert post("google/link", **{**link, "ticket": "x"*64}).status_code == 400
    linked = post("google/link", **link).json()
    assert profile(linked["access_token"]).json()["shop"] == "Shop"
    assert post("google/link", **link).status_code == 400
    assert profile(finish(start()).json()["access_token"]).json()["shop"] == "Shop"
    claims.update(sub="unrelated")
    assert finish(start()).status_code == 409
    assert profile(demo).json()["demo"]
    attempts.clear()
