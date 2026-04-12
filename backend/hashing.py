from hashlib import sha256, sha512


def generate_password_hash(username: str, password: str) -> str:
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
