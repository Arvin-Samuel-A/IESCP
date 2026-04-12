import importlib
import json
import os
from hashlib import sha256, sha512

import pytest


@pytest.fixture(scope="session")
def app_module(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test.sqlite3"

    os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
    os.environ["DB_SCHEMA"] = ""
    os.environ["FLASK_DEBUG"] = "0"
    os.environ["CELERY_BROKER_URL"] = "memory://"
    os.environ["CELERY_RESULT_BACKEND"] = "cache+memory://"
    os.environ["MAIL_USERNAME"] = ""
    os.environ["MAIL_PASSWORD"] = ""
    os.environ["MAIL_DEFAULT_SENDER"] = ""

    module = importlib.import_module("app")
    module = importlib.reload(module)
    return module


@pytest.fixture
def app_client(app_module):
    app = app_module.app
    db = app_module.db

    with app.app_context():
        db.drop_all()
        db.create_all()

    client = app.test_client()
    try:
        yield client
    finally:
        with app.app_context():
            db.session.remove()
            db.drop_all()


@pytest.fixture
def make_password_hash():
    def _make_password_hash(username: str, password: str) -> str:
        username_digest = sha256(username.encode("utf-16")).hexdigest()
        len_password = len(password)
        return sha512(
            (
                username_digest[20:41]
                + password[:len_password]
                + username_digest[41:]
                + password[len_password:]
                + username_digest[:20]
            ).encode("utf-16")
        ).hexdigest()

    return _make_password_hash


@pytest.fixture
def parse_response_json():
    def _parse_response_json(response):
        if response.is_json:
            return response.get_json()
        return json.loads(response.get_data(as_text=True))

    return _parse_response_json
