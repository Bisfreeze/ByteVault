import os
import json
import time
import base64
import random
import string
import hashlib
from typing import Dict, List, Any, Tuple, Optional

import requests

from .config import CONFIG
from .crypto import CryptoManager
from .exceptions import VaultError, DecryptionError, VaultCorruptedError, HIBPError, AtomicWriteError

class VaultLogic:
    def __init__(self):
        self.master_password_bytes: Optional[bytearray] = None
        self.salt: Optional[bytes] = None
        self.vault_entries: List[Dict[str, Any]] = []

    def is_locked(self) -> bool:
        return self.master_password_bytes is None

    def unlock_vault(self, master_password_str: str) -> str:
        if not master_password_str:
            raise VaultError("Master password cannot be empty.")

        temp_password_bytes = bytearray(master_password_str.encode('utf-8'))
        
        try:
            if not os.path.exists(CONFIG['VAULT_FILE']):
                self.salt = os.urandom(CONFIG["ARGON2_SALT_BYTES"])
                self.master_password_bytes = temp_password_bytes
                self.vault_entries = []
                self.save_vault_data()
                return "new_vault_created"

            with open(CONFIG['VAULT_FILE'], 'r', encoding='utf-8') as f:
                encrypted_blob = json.load(f)

            decrypted_content = CryptoManager.decrypt(temp_password_bytes, encrypted_blob)
            self.vault_entries = json.loads(decrypted_content)
            self.salt = base64.b64decode(encrypted_blob['salt'])
            self.master_password_bytes = temp_password_bytes
            return "unlocked"

        except json.JSONDecodeError:
            raise VaultCorruptedError("Vault file is corrupted (not valid JSON).")
        except (VaultError, DecryptionError, VaultCorruptedError) as e:
            raise e 
        finally:
            if self.master_password_bytes is not temp_password_bytes:
                temp_password_bytes[:] = b'\x00' * len(temp_password_bytes)

    def lock(self):
        self.vault_entries.clear()
        if self.master_password_bytes:
            self.master_password_bytes[:] = b'\x00' * len(self.master_password_bytes)
        self.master_password_bytes = None
        self.salt = None

    def save_vault_data(self):
        if self.is_locked() or not self.master_password_bytes or not self.salt:
            raise VaultError("Vault is locked. Cannot save.")
        
        temp_file = CONFIG['VAULT_FILE'] + '.tmp'
        try:
            plaintext_data = json.dumps(self.vault_entries)
            encrypted_blob = CryptoManager.encrypt(self.master_password_bytes, self.salt, plaintext_data)
            
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(encrypted_blob, f, indent=2)

            os.replace(temp_file, CONFIG['VAULT_FILE'])
        except Exception as e:
            if os.path.exists(temp_file):
                os.remove(temp_file)
            raise AtomicWriteError(f"Failed to save vault data securely: {e}")

    def add_entry(self, entry_data: Dict[str, Any]):
        if self.is_locked(): raise VaultError("Vault is locked.")
        entry_data['history'] = []
        self.vault_entries.append(entry_data)
        self.save_vault_data()

    def update_entry(self, index: int, new_data: Dict[str, Any]):
        if self.is_locked(): raise VaultError("Vault is locked.")
        if not (0 <= index < len(self.vault_entries)):
            raise IndexError("Entry index out of bounds.")
            
        old_entry = self.vault_entries[index]
        if old_entry.get('password') != new_data.get('password'):
            history = old_entry.get('history', [])
            history.insert(0, {"password": old_entry.get('password'), "timestamp": time.time()})
            new_data['history'] = history[:CONFIG["PASSWORD_HISTORY_LIMIT"]]
        else:
            new_data['history'] = old_entry.get('history', [])

        self.vault_entries[index] = new_data
        self.save_vault_data()

    def delete_entry(self, index: int):
        if self.is_locked(): raise VaultError("Vault is locked.")
        if not (0 <= index < len(self.vault_entries)):
            raise IndexError("Entry index out of bounds.")
        del self.vault_entries[index]
        self.save_vault_data()
    
    def get_all_entries(self) -> List[Dict[str, Any]]:
        return list(self.vault_entries)

    def get_entry(self, index: int) -> Optional[Dict[str, Any]]:
        if self.is_locked(): return None
        if 0 <= index < len(self.vault_entries):
            return self.vault_entries[index].copy()
        return None
        
    def get_filtered_entries(self, filter_text: str) -> List[Dict[str, Any]]:
        if self.is_locked(): return []
        if not filter_text: return self.get_all_entries()
        filter_lower = filter_text.lower()
        return [
            e for e in self.vault_entries if
            filter_lower in e.get("name", "").lower() or
            filter_lower in e.get("username", "").lower() or
            filter_lower in e.get("url", "").lower()
        ]

    @staticmethod
    def generate_password(length: int, use_upper: bool, use_lower: bool, use_digits: bool, use_symbols: bool) -> str:
        char_sets, password_chars = [], []

        if use_upper: char_sets.append(string.ascii_uppercase)
        if use_lower: char_sets.append(string.ascii_lowercase)
        if use_digits: char_sets.append(string.digits)
        if use_symbols: char_sets.append(string.punctuation)

        if not char_sets: return ""

        for char_set in char_sets:
            password_chars.append(random.choice(char_set))
        
        all_selected_chars = "".join(char_sets)
        if not all_selected_chars or len(password_chars) > length:
            return "".join(password_chars)

        remaining_length = length - len(password_chars)
        password_chars.extend(random.choices(all_selected_chars, k=remaining_length))

        random.shuffle(password_chars)
        return "".join(password_chars)
        
    @staticmethod
    def calculate_password_strength(password: str) -> Tuple[int, str, str]:
        if not password: return 0, "Very Weak", "red"
        
        score = 0
        if len(password) >= 8: score += 1
        if len(password) >= 12: score += 1
        if len(password) >= 16: score += 1
        if any(c.islower() for c in password): score += 1
        if any(c.isupper() for c in password): score += 1
        if any(c.isdigit() for c in password): score += 1
        if any(c in string.punctuation for c in password): score += 1
        
        if len(password) < 8: score = max(0, score - 2)

        if score <= 2: return score, "Very Weak", "red"
        if score <= 3: return score, "Weak", "orange"
        if score <= 5: return score, "Moderate", "gold"
        if score <= 6: return score, "Strong", "limegreen"
        return score, "Very Strong", "green"

    @staticmethod
    def check_password_hibp(password: str) -> int:
        if not password: return 0
        try:
            sha1 = hashlib.sha1(password.encode('utf-8')).hexdigest().upper()
            prefix, suffix = sha1[:5], sha1[5:]
            response = requests.get(
                f"{CONFIG['HIBP_API_URL']}{prefix}", 
                timeout=10, 
                headers={'User-Agent': f'{CONFIG["APP_NAME"]}/{CONFIG["APP_VERSION"]}'}
            )
            response.raise_for_status()
            for line in response.text.splitlines():
                h, count = line.split(':')
                if h == suffix: return int(count)
            return 0
        except requests.exceptions.RequestException as e:
            raise HIBPError(f"Could not connect to HIBP API: {e}")