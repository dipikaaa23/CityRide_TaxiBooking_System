import hashlib
# hmac provides a safe way to compare hash values.
import hmac
# os provides random bytes used to create a unique salt.
import os

def hash_password(password):
    # Generate 16 random bytes. A salt makes identical passwords
    # produce different stored hash values.
    salt = os.urandom(16)

    # Convert the password into bytes and hash it using PBKDF2-HMAC.
    # SHA-256 is the hashing algorithm; 200,000 is the iteration count.
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, 200_000
    )

    # Store the salt and hash as hexadecimal text separated by "$".
    return salt.hex() + "$" + digest.hex()


def verify_password(password, stored_value):
    try:
        # Split the stored text into its salt part and hash part.
        salt_hex, digest_hex = stored_value.split("$", 1)

        # Convert the hexadecimal salt/hash back into bytes.
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)

        # Hash the password entered at login using the same salt/settings.
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, 200_000
        )

        # Compare the calculated hash with the saved hash.
        # compare_digest helps avoid timing-based comparison leaks.
        return hmac.compare_digest(actual, expected)

    # If the stored value is damaged or in the wrong format, login fails.
    except (ValueError, TypeError):
        return False
