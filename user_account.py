import re

# Import the function that connects to the CityRide database.
from db_connection import get_connection

# Import functions that protect and check passwords.
from password import hash_password, verify_password


def register_user(full_name, username, password, phone, email, role):
    # Only customers and drivers are allowed to register themselves.
    if role not in ("customer", "driver"):
        return False, "Only customer and driver self-registration is allowed."

    # Check that none of the required fields are empty.
    if not all([full_name.strip(), username.strip(), password, phone.strip(), email.strip()]):
        return False, "Please complete all fields."

    # Remove spaces around the username before checking it.
    clean_username = username.strip()

    # Username must start with a letter and then contain 3-20 characters.
    # The remaining characters can be letters, numbers or underscores.
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{2,19}", clean_username):
        return False, "Username must start with a letter and contain 3-20 letters, numbers or underscores."

    # Remove spaces around the email address.
    clean_email = email.strip()

    # Email must start with a letter and end with @gmail.com.
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9._%+-]*@gmail\.com", clean_email, re.IGNORECASE):
        return False, "Enter a valid Gmail address starting with a letter and ending in @gmail.com."

    # Check the password length.
    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    # Require at least one uppercase letter (A-Z).
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."

    # Require at least one lowercase letter (a-z).
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."

    # Require at least one digit (0-9).
    if not re.search(r"[0-9]", password):
        return False, "Password must contain at least one number."

    # Require at least one character that is not a letter or number.
    if not re.search(r"[^A-Za-z0-9]", password):
        return False, "Password must contain at least one symbol, such as @, # or !."

    # Connect to MySQL after the input has passed validation.
    connection = get_connection()
    cursor = connection.cursor()

    try:
        # Insert the new user. %s placeholders safely pass the values
        # separately from the SQL command (parameterised query).
        cursor.execute(
            """INSERT INTO users
               (full_name, username, password_hash, phone, email, role)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (full_name.strip(), clean_username, hash_password(password),
             phone.strip(), clean_email, role)
        )

        # Save the new account in the database.
        connection.commit()
        return True, "Account created successfully. You can now log in."

    except Exception as error:
        # MySQL error 1062 means a UNIQUE value (username) already exists.
        if getattr(error, "errno", None) == 1062 or "Duplicate entry" in str(error):
            return False, "That username is already taken. Please choose another one."

        # Return any other error so the GUI can show it to the user.
        return False, f"Could not create account: {error}"

    finally:
        # Always close the cursor and database connection.
        cursor.close()
        connection.close()


def login_user(username, password):
    # Open a database connection and request results as dictionaries.
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        # Find the account with this username.
        cursor.execute(
            "SELECT * FROM users WHERE username = %s",
            (username.strip(),)
        )

        # fetchone() returns one matching row, or None if not found.
        user = cursor.fetchone()

        # Verify the typed password against the stored password hash.
        if user and verify_password(password, user["password_hash"]):
            return user

        # Return None when username/password is incorrect.
        return None

    finally:
        # Close database resources whether login succeeds or fails.
        cursor.close()
        connection.close()



def admin_account_exists():
    """Return True when an administrator account is already registered."""
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT user_id FROM users WHERE role='admin' LIMIT 1")
        return cursor.fetchone() is not None
    finally:
        cursor.close()
        connection.close()


def create_admin_account(full_name, username, password):
    """Create the first admin account from the application's GUI."""
    full_name = full_name.strip()
    username = username.strip()

    if not full_name or not username or not password:
        return False, "Please complete all fields."

    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{2,19}", username):
        return False, "Username must start with a letter and contain 3-20 letters, numbers or underscores."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain an uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain a lowercase letter."
    if not re.search(r"[0-9]", password):
        return False, "Password must contain a number."
    if not re.search(r"[^A-Za-z0-9]", password):
        return False, "Password must contain a symbol."

    connection = get_connection()
    cursor = connection.cursor()
    try:
        # Only the first admin can be created through this setup screen.
        cursor.execute("SELECT user_id FROM users WHERE role='admin' LIMIT 1")
        if cursor.fetchone():
            return False, "An admin account already exists. Please sign in."

        cursor.execute("""
            INSERT INTO users (full_name, username, password_hash, role)
            VALUES (%s, %s, %s, 'admin')
        """, (full_name, username, hash_password(password)))
        connection.commit()
        return True, "Admin account created. You can now sign in through CityRide."

    except Exception as error:
        if getattr(error, "errno", None) == 1062:
            return False, "That username is already taken. Choose another one."
        return False, f"Could not create admin account: {error}"
    finally:
        cursor.close()
        connection.close()
