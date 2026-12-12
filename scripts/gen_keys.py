#!/usr/bin/env python3
"""Buat rahasia server sekali saja (jalankan DI SERVER, jangan commit hasilnya).

    python scripts/gen_keys.py secrets/
Menulis secrets/ed25519.key (kunci privat, chmod 600) dan mencetak nilai JWT_SECRET, FERNET_KEY,
POSTGRES_PASSWORD acak untuk ditempel ke .env.
"""
import base64
import os
import secrets
import sys
from pathlib import Path

from cryptography.fernet import Fernet
from nacl.signing import SigningKey

out = Path(sys.argv[1] if len(sys.argv) > 1 else "secrets")
out.mkdir(parents=True, exist_ok=True)
key_path = out / "ed25519.key"
if key_path.exists():
    print(f"{key_path} sudah ada, tidak ditimpa.")
else:
    sk = SigningKey.generate()
    key_path.write_text(base64.b64encode(bytes(sk)).decode())
    os.chmod(key_path, 0o600)
    print(f"Kunci privat ditulis ke {key_path}")
    print(f"Kunci publik (untuk README): {base64.b64encode(bytes(sk.verify_key)).decode()}")
print("\nTempel ke .env server:")
print(f"JWT_SECRET={secrets.token_urlsafe(48)}")
print(f"FERNET_KEY={Fernet.generate_key().decode()}")
print(f"POSTGRES_PASSWORD={secrets.token_urlsafe(24)}")
print(f"SEED_DEMO_PASSWORD={secrets.token_urlsafe(12)}")
print(f"MQTT_PASSWORD={secrets.token_urlsafe(24)}")
