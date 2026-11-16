from app.core.security import hash_password, verify_password


def test_password_is_not_stored_as_is() -> None:
    hashed = hash_password("correct-horse")

    assert hashed != "correct-horse"
    assert hashed.startswith("$argon2")


def test_verify_password_accepts_only_the_same_password() -> None:
    hashed = hash_password("correct-horse")

    assert verify_password("correct-horse", hashed)
    assert not verify_password("wrong-horse", hashed)
