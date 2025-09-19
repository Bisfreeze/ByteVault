class VaultError(Exception):
    """Base exception for all vault-related errors."""
    pass

class DecryptionError(VaultError):
    """Raised when decryption fails, typically due to a wrong password."""
    pass

class VaultCorruptedError(VaultError):
    """Raised when the vault file is malformed or unreadable."""
    pass

class HIBPError(VaultError):
    """Raised for errors when contacting the HIBP API."""
    pass

class AtomicWriteError(VaultError):
    """Raised when the secure file-saving process fails."""
    pass