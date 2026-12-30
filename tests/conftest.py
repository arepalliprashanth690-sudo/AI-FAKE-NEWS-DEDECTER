import os
import tempfile

import pytest

import app as application


@pytest.fixture
def app(tmp_path):
    application.app.config.update(
        TESTING=True,
        MONGODB_URI="mongodb://test",
        MONGODB_DATABASE="test",
        SECRET_KEY="test",
        WTF_CSRF_ENABLED=False,
        MODEL_PATH=str(application.app.config["MODEL_PATH"]),
    )
    application.mongo_client = None
    application.mongo_db = None
    application.init_db()
    yield application.app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def logged_in_client(client):
    client.post("/register", data={"full_name": "Test User", "email": "test@example.com", "password": "password123"})
    client.post("/login", data={"email": "test@example.com", "password": "password123"})
    return client
