from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend.app.api.auth_dependencies import get_current_user
from backend.app.database.session import get_db
from backend.app.main import app


@pytest.mark.parametrize(
    ("method", "endpoint", "payload"),
    [
        ("get", "/api/v1/resolutions/", None),
        ("get", "/api/v1/resolutions/1", None),
        ("get", "/api/v1/resolutions/ticket/1", None),
        ("post", "/api/v1/resolutions/1/execute", None),
        ("post", "/api/v1/resolutions/1/retry", None),
        ("get", "/api/v1/approvals/", None),
        ("get", "/api/v1/approvals/1", None),
        ("post", "/api/v1/approvals/1/approve", {}),
        ("post", "/api/v1/approvals/1/reject", {}),
    ],
)
def test_customer_cannot_access_staff_only_endpoints(
    db_session,
    method,
    endpoint,
    payload,
):
    customer_user = SimpleNamespace(
        id=1001,
        role="customer",
        customer_id=1,
        full_name="Test Customer",
        is_active=True,
    )

    def override_get_db():
        yield db_session

    previous_db = app.dependency_overrides.get(get_db)
    previous_auth = app.dependency_overrides.get(get_current_user)

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: customer_user

    try:
        with TestClient(app) as client:
            if method == "get":
                response = client.get(endpoint)
            else:
                response = client.post(endpoint, json=payload)

        assert response.status_code == 403
        assert response.json()["detail"] == (
            "You do not have permission to perform this action."
        )

    finally:
        if previous_db is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_db

        if previous_auth is None:
            app.dependency_overrides.pop(get_current_user, None)
        else:
            app.dependency_overrides[get_current_user] = previous_auth
