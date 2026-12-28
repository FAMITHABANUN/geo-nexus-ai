
from getpass import getpass

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from pydantic import EmailStr, TypeAdapter, ValidationError

from backend.auth.database import engine, SessionLocal
from backend.auth.db_migrations import apply_migrations
from backend.auth.models import User, UserRole
from backend.auth.security import hash_password, normalize_email


def create_admin():

    # Additive migrations; the ORM model needs users.token_version.
    apply_migrations(engine)

    db = SessionLocal()

    try:
        existing_admin = db.query(User).filter(
            User.role == UserRole.ADMINISTRATOR
        ).first()

        if existing_admin:
            print("An Administrator account already exists.")
            return

        print("\n===== GEO NEXUS AI =====")
        print("Administrator Account Setup\n")

        full_name = input("Enter administrator name: ").strip()
        email = input("Enter administrator email: ")

        password = getpass("Create administrator password: ")
        confirm_password = getpass("Confirm password: ")

        if not 2 <= len(full_name) <= 150:
            print("Name must contain between 2 and 150 characters.")
            return

        try:
            email = normalize_email(
                str(TypeAdapter(EmailStr).validate_python(email.strip()))
            )
        except ValidationError:
            print("Please enter a valid email address.")
            return

        if not 8 <= len(password) <= 128:
            print("Password must contain between 8 and 128 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        existing_user = db.query(User).filter(
            User.email == email
        ).first()

        if existing_user:
            print("This email already belongs to an account.")
            return

        administrator = User(
            full_name=full_name,
            email=email,
            password_hash=hash_password(password),
            role=UserRole.ADMINISTRATOR,
            is_active=True,
            is_verified=True
        )

        db.add(administrator)
        db.commit()

        print("\nAdministrator account created successfully!")

    except IntegrityError:
        db.rollback()
        print(
            "Administrator creation failed because the account "
            "already exists or conflicts with existing data."
        )

    except SQLAlchemyError:
        db.rollback()
        print("Administrator creation failed due to a database error.")

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()
