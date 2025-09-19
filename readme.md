<div align="center">

# 🛡️ ByteVault Password Manager 🛡️

**A secure, local-first password manager built with Python and Tkinter.**

</div>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.8+-blue.svg" alt="Python Version">
  <img src="https://img.shields.io/badge/status-active-brightgreen.svg" alt="Project Status">
</p>

---

ByteVault uses strong, modern cryptography (**Argon2id** + **AES-256-GCM**) to keep your most sensitive data locked down on your local machine. Your passwords are your own. your vault is never uploaded to any cloud.
<br> 

---

## ✨ Core Features

| Feature                 | Icon | Description                                                                                             |
| ----------------------- | :--: | ------------------------------------------------------------------------------------------------------- |
| **Rock-Solid Encryption** |  🔐  | Uses **AES-256-GCM** with keys derived by the password-hashing winner **Argon2id**.                       |
| **Local-First Storage**   |  💻  | Your encrypted vault file (`.jsonenc`) is always stored on your device and nowhere else.                |
| **Password Generator**    |  ⚙️  | Create strong, customizable passwords (length, uppercase, digits, symbols) right within the app.        |
| **Security Audit**        |  🔥  | Finds weak, reused, or pwned passwords using the 'Have I Been Pwned?' API (safely and anonymously).     |
| **Auto-Lock & Clear**     |  🗑️  | Automatically locks the vault after inactivity and clears copied passwords from the clipboard.          |
| **Visual Feedback**       |  🎨  | Entries are color-coded (red, yellow, green) based on their security status from the latest audit.      |

---

## 🏛️ How Your Security is Guaranteed

Your trust is paramount. It's crucial to understand *why* ByteVault is secure. Even if an attacker steals your `bytevault.v1.jsonenc` file, your data remains safe.

The vault file contains public "recipe" data, like the salt and encryption parameters. The security relies on the fact that the only way to open the vault is to guess your master password, and **Argon2id** makes that process prohibitively expensive and slow.

> **The Attacker's Challenge:**
>
> 1.  An attacker gets your vault file.
> 2.  They take a password guess (e.g., "password123").
> 3.  They must run that single guess through the slow, memory-hungry Argon2id algorithm using the `salt` from your file.
> 4.  This produces a key, which they use to try and decrypt the `ciphertext`.
> 5.  It fails. They must repeat from step 2.

A strong master password (e.g., `correct-horse-battery-staple`) combined with Argon2id's deliberate slowness means it would take an attacker **trillions of years** to brute-force your vault on modern hardware.

---

## 🚀 Getting Started

### Prerequisites

-   Python 3.8 or newer.
-   `pip` and `venv` for managing dependencies.

### Installation & Setup

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/ACylaa/ByteVault.git
    cd bytevault
    ```

2.  **Create and activate a virtual environment:**
    ```bash
    # For macOS/Linux
    python3 -m venv venv
    source venv/bin/activate

    # For Windows
    python -m venv venv
    .\venv\Scripts\activate
    ```

3.  **Install the required dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

## 🏃‍♂️ Running the Application

To start ByteVault, simply run the `main.py` script from the project's root directory:

```bash
python main.py