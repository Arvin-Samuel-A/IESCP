import os
import re
import time
from hashlib import sha256, sha512

from sqlalchemy import text

from app import app
from orm import Admin, Industry, Influencer, Login, Sponsor, db

MAX_RETRIES = int(os.getenv("DB_INIT_MAX_RETRIES", "30"))
RETRY_DELAY_SECONDS = int(os.getenv("DB_INIT_RETRY_DELAY", "2"))
DB_SCHEMA = os.getenv("DB_SCHEMA", "").strip()
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin").strip()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
ADMIN_NAME = os.getenv("ADMIN_NAME", "Platform Admin").strip()


def _wait_for_database() -> None:
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            db.session.execute(text("SELECT 1"))
            db.session.commit()
            print("Database connection established.")
            return
        except Exception as exc:
            db.session.rollback()
            if attempt >= MAX_RETRIES:
                raise RuntimeError("Database did not become ready in time.") from exc
            print(
                f"Database not ready (attempt {attempt}/{MAX_RETRIES}): {exc}. "
                f"Retrying in {RETRY_DELAY_SECONDS}s..."
            )
            time.sleep(RETRY_DELAY_SECONDS)


def _create_schema_if_needed() -> None:
    if not DB_SCHEMA or DB_SCHEMA == "public":
        return

    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", DB_SCHEMA) is None:
        raise ValueError(f"Invalid DB_SCHEMA value: {DB_SCHEMA}")

    db.session.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{DB_SCHEMA}"'))
    db.session.commit()
    print(f"Schema '{DB_SCHEMA}' is ready.")


def _hash_credentials(username: str, password: str) -> str:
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


def _seed_single_fashion_industry() -> None:
    industries = Industry.query.order_by(Industry.industry_id.asc()).all()
    fashion_industry = next(
        (industry for industry in industries if industry.name.strip().lower() == "fashion"),
        None,
    )

    if fashion_industry is None:
        fashion_industry = Industry(name="fashion")
        db.session.add(fashion_industry)
        db.session.flush()

    fashion_id = fashion_industry.industry_id

    # Keep referential integrity while collapsing all industries into one.
    Sponsor.query.filter(Sponsor.industry_id != fashion_id).update(
        {Sponsor.industry_id: fashion_id}, synchronize_session=False
    )
    Influencer.query.filter(Influencer.industry_id != fashion_id).update(
        {Influencer.industry_id: fashion_id}, synchronize_session=False
    )
    Industry.query.filter(Industry.industry_id != fashion_id).delete(
        synchronize_session=False
    )

    fashion_industry.name = "fashion"
    db.session.commit()
    print("Industry seed complete: only 'fashion' is present.")


def _seed_admin_user() -> None:
    if not ADMIN_USERNAME:
        raise ValueError("ADMIN_USERNAME cannot be empty")

    password_hash = _hash_credentials(ADMIN_USERNAME, ADMIN_PASSWORD)
    login = Login.query.filter_by(username=ADMIN_USERNAME).first()

    if login is not None and login.role != "admin":
        raise ValueError(
            "ADMIN_USERNAME belongs to a non-admin user. Choose a different ADMIN_USERNAME."
        )

    if login is None:
        admin = Admin(name=ADMIN_NAME or "Platform Admin")
        db.session.add(admin)
        db.session.flush()

        login = Login(
            username=ADMIN_USERNAME,
            hash=password_hash,
            id=admin.admin_id,
            role="admin",
        )
        db.session.add(login)
        db.session.commit()
        print(f"Admin user created: {ADMIN_USERNAME}")
        return

    admin = Admin.query.filter_by(admin_id=login.id).first()
    if admin is None:
        admin = Admin(admin_id=login.id, name=ADMIN_NAME or "Platform Admin")
        db.session.add(admin)
    else:
        admin.name = ADMIN_NAME or admin.name

    login.hash = password_hash
    login.role = "admin"
    db.session.commit()
    print(f"Admin user updated: {ADMIN_USERNAME}")


def initialize_database() -> None:
    with app.app_context():
        _wait_for_database()
        _create_schema_if_needed()
        db.create_all()
        _seed_single_fashion_industry()
        _seed_admin_user()
        print("Database tables are ready.")


if __name__ == "__main__":
    initialize_database()
