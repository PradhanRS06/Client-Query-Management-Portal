# ---------------------------------------------------------
# PASSWORD HASHING UTILITIES
# ---------------------------------------------------------

import hashlib
def hash_password(plain: str) -> str:
    return hashlib.sha256(plain.encode("utf-8")).hexdigest()
