"""Create the signing key for the IsmaVibe Android app.

Run once on your own PC:
    python -m pip install cryptography
    python scripts/make_signing_key.py

It asks you for a password (typed, never shown or saved), creates
vibedeck-signing.p12 and vibedeck-signing.b64.txt next to this script, and
tells you what to paste into GitHub Secrets.

KEEP vibedeck-signing.p12 AND ITS PASSWORD SAFE (e.g. a password manager and a
backup drive). Every future update must be signed with this same key; if it is
lost, users would have to uninstall the app to get updates.
"""

import base64
import datetime
import getpass
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

ALIAS = "vibedeck"
HERE = Path(__file__).resolve().parent


def main():
    out = HERE / "vibedeck-signing.p12"
    if out.exists():
        print(f"{out} already exists - not overwriting it.")
        return
    pw = getpass.getpass("Choose a password for the signing key: ")
    if len(pw) < 8 or pw != getpass.getpass("Type it again: "):
        print("Passwords don't match or are shorter than 8 characters. Nothing was created.")
        return

    key = rsa.generate_private_key(public_exponent=65537, key_size=4096)
    name = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, "latchdrift"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "latchdrift"),
    ])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder()
            .subject_name(name).issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=365 * 30))
            .sign(key, hashes.SHA256()))

    data = pkcs12.serialize_key_and_certificates(
        ALIAS.encode(), key, cert, None,
        serialization.BestAvailableEncryption(pw.encode()))
    out.write_bytes(data)
    b64 = HERE / "vibedeck-signing.b64.txt"
    b64.write_text(base64.b64encode(data).decode())

    print(f"\nCreated {out.name} and {b64.name}\n")
    print("Now in GitHub: repo → Settings → Secrets and variables → Actions → New repository secret")
    print(f"  VD_KEYSTORE_B64       = the whole content of {b64.name}")
    print("  VD_KEYSTORE_PASSWORD  = the password you just chose")
    print(f"  VD_KEY_ALIAS          = {ALIAS}")
    print(f"\nThen delete {b64.name}, and back up {out.name} somewhere safe (NOT in the repo).")


if __name__ == "__main__":
    main()
