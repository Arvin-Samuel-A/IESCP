import pytest


@pytest.mark.mutation
def test_hash_credentials_is_deterministic():
    from hashing import generate_password_hash

    assert generate_password_hash("admin", "pass123") == generate_password_hash("admin", "pass123")


@pytest.mark.mutation
def test_hash_credentials_changes_with_inputs():
    from hashing import generate_password_hash

    base_hash = generate_password_hash("admin", "pass123")

    assert base_hash != generate_password_hash("admin2", "pass123")
    assert base_hash != generate_password_hash("admin", "pass124")
    assert len(base_hash) == 128
