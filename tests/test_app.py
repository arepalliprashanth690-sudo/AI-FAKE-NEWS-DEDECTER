def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"AI Fake News Detector" in response.data


def test_registration_login_and_dashboard(client):
    response = client.post(
        "/register",
        data={"full_name": "Test User", "email": "test@example.com", "password": "password123"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Registration successful" in response.data
    response = client.post(
        "/login",
        data={"email": "test@example.com", "password": "password123"},
        follow_redirects=True,
    )
    assert b"Dashboard" in response.data


def test_protected_pages_require_login(client):
    assert client.get("/dashboard", follow_redirects=True).request.path == "/login"


def test_prediction_validation(logged_in_client):
    response = logged_in_client.post("/api/predict", json={"text": "short"})
    assert response.status_code == 400


def test_history_clear(logged_in_client):
    response = logged_in_client.post("/history/clear", follow_redirects=True)
    assert response.status_code == 200
    assert b"Detection history cleared" in response.data


def test_api_cors_allows_configured_frontend(client):
    response = client.options(
        "/api/health",
        headers={
            "Origin": "https://ai-fake-news-detector-qy9br0c33-techai8.vercel.app",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers["Access-Control-Allow-Origin"] == (
        "https://ai-fake-news-detector-qy9br0c33-techai8.vercel.app"
    )
