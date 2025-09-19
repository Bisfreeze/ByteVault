CONFIG = {
    "APP_NAME": "ByteVault",
    "APP_VERSION": "1.0.0",
    "VAULT_FILE": "bytevault.v1.jsonenc",
    "CLIPBOARD_CLEAR_DELAY_MS": 30 * 1000,
    "AUTO_LOCK_DELAY_MS": 5 * 60 * 1000,
    "HIBP_API_URL": "https://api.pwnedpasswords.com/range/",
    "PASSWORD_HISTORY_LIMIT": 5,
    "ARGON2_ITERATIONS": 3,
    "ARGON2_MEMORY_COST": 65536, 
    "ARGON2_LANES": 4,
    "ARGON2_SALT_BYTES": 16,
    "ARGON2_HASH_LEN": 32,
}

ICONS = {
    "add": "➕", "edit": "✏️", "delete": "🗑️", "lock": "🔒", "unlock": "🔓",
    "copy": "📋", "pwned": "🔥", "share": "🤝", "generate": "⚙️", "visible": "👁️",
    "hidden": "👁‍🗨", "detect": "🎯", "audit": "🛡️", "history": "📜", "ok": "✔️",
    "warning": "⚠️", "critical": "❌"
}