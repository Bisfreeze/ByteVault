import os
import base64
from typing import Dict, Any
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
from .config import CONFIG
from .exceptions import DecryptionError, VaultCorruptedError

class CryptoManager:
    @staticmethod
    def _derive_key(master_password_bytes: bytes, salt: bytes, params: Dict[str, Any]) -> bytes:
        kdf = Argon2id(
            salt=salt,
            length=params.get("hash_len", CONFIG["ARGON2_HASH_LEN"]),
            iterations=params.get("iterations", CONFIG["ARGON2_ITERATIONS"]),
            memory_cost=params.get("memory_cost", CONFIG["ARGON2_MEMORY_COST"]),
            lanes=params.get("lanes", CONFIG["ARGON2_LANES"])
        )
        return kdf.derive(master_password_bytes)

    @staticmethod
    def encrypt(master_password_bytes: bytes, salt: bytes, plaintext_data_str: str) -> Dict[str, Any]:
        kdf_params = {
            "iterations": CONFIG["ARGON2_ITERATIONS"],
            "memory_cost": CONFIG["ARGON2_MEMORY_COST"],
            "lanes": CONFIG["ARGON2_LANES"],
            "hash_len": CONFIG["ARGON2_HASH_LEN"],
        }
        key = CryptoManager._derive_key(master_password_bytes, salt, kdf_params)
        
        aesgcm = AESGCM(key)
        nonce = os.urandom(12)
        ciphertext = aesgcm.encrypt(nonce, plaintext_data_str.encode('utf-8'), None)

        return {
            "salt": base64.b64encode(salt).decode('utf-8'),
            "nonce": base64.b64encode(nonce).decode('utf-8'),
            "ciphertext": base64.b64encode(ciphertext).decode('utf-8'),
            "kdf": "argon2id",
            "kdf_params": kdf_params
        }

    @staticmethod
    def decrypt(master_password_bytes: bytes, vault_data: Dict[str, Any]) -> str:
        try:
            salt = base64.b64decode(vault_data["salt"])
            nonce = base64.b64decode(vault_data["nonce"])
            ciphertext = base64.b64decode(vault_data["ciphertext"])
            params = vault_data.get("kdf_params", {})

            key = CryptoManager._derive_key(master_password_bytes, salt, params)
            aesgcm = AESGCM(key)
            plaintext_bytes = aesgcm.decrypt(nonce, ciphertext, None)
            return plaintext_bytes.decode('utf-8')
        except (KeyError, TypeError) as e:
            raise VaultCorruptedError(f"Vault data is missing required fields or is malformed: {e}")
        except Exception:
            raise DecryptionError("Failed to decrypt vault. Incorrect master password or corrupted file.")