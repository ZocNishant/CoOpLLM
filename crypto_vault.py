import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class CryptoVault:
    def __init__(self):
        # FIX: Provide a stable, static 32-byte Base64 encoded fallback key for local dev
        # This ensures encryption and decryption keys match across process restarts.
        DEV_FALLBACK_KEK = "Y29vcGxsbS1zZWN1cmUtZGV2LW1hc3Rlci1rZXktMzI="  # "coopllm-secure-dev-master-key-32"

        self.master_kek_b64 = os.getenv("MASTER_SYSTEM_KEK", DEV_FALLBACK_KEK)
        self.master_key = base64.b64decode(self.master_kek_b64)

    def encrypt_api_key(self, plaintext_key: str) -> str:
        """
        Encrypts a raw API key using AES-256-GCM authenticated encryption.
        Returns a single web-safe combined string payload.
        """
        aesgcm = AESGCM(self.master_key)
        nonce = os.urandom(12)  # 96-bit unique nonce required per GCM execution

        # Encrypt the plaintext string converted to bytes
        ciphertext = aesgcm.encrypt(nonce, plaintext_key.encode("utf-8"), None)

        # Package nonce + ciphertext together into a single safe database string via Base64
        combined_payload = nonce + ciphertext
        return base64.b64encode(combined_payload).decode("utf-8")

    def decrypt_api_key(self, encrypted_blob: str) -> str:
        """
        Decrypts the stored blob back into a clean usable RAM string.
        """
        combined_payload = base64.b64decode(encrypted_blob.encode("utf-8"))

        # Extract the structural elements using slicing
        nonce = combined_payload[:12]
        ciphertext = combined_payload[12:]

        aesgcm = AESGCM(self.master_key)
        decrypted_bytes = aesgcm.decrypt(nonce, ciphertext, None)
        return decrypted_bytes.decode("utf-8")
