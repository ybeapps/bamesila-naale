#!/usr/bin/env python3
"""מצפין את summaries.js לקובץ summaries.enc שהאתר הציבורי מגיש.

הקוד ציבורי, התוכן מוגן: AES-GCM-256, מפתח נגזר בסיסמת מנהל
(PBKDF2-SHA256). הסיסמה נקראת ממשתנה הסביבה BAMESILA_ADMIN_PASSWORD
ולעולם לא נכתבת לקובץ או לקוד.

שימוש:
  python3 tools/build-summaries.py        # יוצר summaries.js (מקומי בלבד)
  BAMESILA_ADMIN_PASSWORD=... python3 tools/encrypt-summaries.py

דורש: pip install cryptography
"""
import base64
import gzip
import json
import os
import re
import sys
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ROOT = Path(__file__).resolve().parent.parent
ITERATIONS = 310_000


def main() -> int:
    password = os.environ.get("BAMESILA_ADMIN_PASSWORD")
    if not password:
        print("חסר משתנה סביבה BAMESILA_ADMIN_PASSWORD", file=sys.stderr)
        return 1

    src = (ROOT / "summaries.js").read_text(encoding="utf-8")
    m = re.search(r"window\.BAMESILA_SUMMARIES\s*=\s*(\[.*\])\s*;?\s*$", src, re.S)
    if not m:
        print("לא נמצא מערך הסיכומים ב-summaries.js", file=sys.stderr)
        return 1
    lessons = json.loads(m.group(1))
    plaintext = gzip.compress(
        json.dumps(lessons, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
        compresslevel=9,
    )

    salt = os.urandom(16)
    iv = os.urandom(12)
    kdf = PBKDF2HMAC(algorithm=SHA256(), length=32, salt=salt, iterations=ITERATIONS)
    key = kdf.derive(password.encode("utf-8"))
    ciphertext = AESGCM(key).encrypt(iv, plaintext, None)

    payload = {
        "v": 1,
        "kdf": "PBKDF2-SHA256",
        "iterations": ITERATIONS,
        "compression": "gzip",
        "salt": base64.b64encode(salt).decode(),
        "iv": base64.b64encode(iv).decode(),
        "data": base64.b64encode(ciphertext).decode(),
    }
    out = ROOT / "summaries.enc"
    out.write_text(json.dumps(payload), encoding="utf-8")
    print(f"נכתב {out.name}: {out.stat().st_size} בתים, {len(lessons)} שיעורים")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
