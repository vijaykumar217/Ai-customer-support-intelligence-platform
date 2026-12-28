
import pytest
from pydantic import ValidationError

from backend.app.schemas.customer import CustomerCreate


def test_invalid_email_is_rejected():
    with pytest.raises(ValidationError):
        CustomerCreate(
            name="Test Customer",
            email="invalid-email",
        )
