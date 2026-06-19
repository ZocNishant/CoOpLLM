import sys

from crypto_vault import CryptoVault
from database import APIKeyModel, SessionLocal, UserModel, initialize_database


def execute_milestone1_test():
    print("--- Milestone 1: Executing Infrastructure Pipeline ---")

    # Step 1: Boot up database tables
    initialize_database()
    print("[Success]: Local SQLite tables created and mapped via SQLAlchemy 2.0.")

    # Step 2: Spin up the Cryptographic Manager
    vault = CryptoVault()
    db = SessionLocal()

    try:
        # Step 3: Create a Mock Tenant (User)
        test_email = "nishant@usd.edu"
        existing_user = (
            db.query(UserModel).filter(UserModel.email == test_email).first()
        )

        if not existing_user:
            new_user = UserModel(
                email=test_email, password_hash="PBKDF2_simulated_secure_hash_XYZ"
            )
            db.add(new_user)
            db.commit()
            db.refresh(new_user)
            user = new_user
            print(
                f"[Success]: Created new tenant container profile: {user.email} (ID: {user.id})"
            )
        else:
            user = existing_user
            print(f"[Info]: Found existing tenant container profile: {user.email}")

        # Step 4: Encrypt a fake sensitive API key
        raw_key_input = "sk-ant-clf35-production-token-secret-alpha-99x"
        print(f"\n[Crypto Action]: Encrypting Raw Text Credential: '{raw_key_input}'")

        encrypted_string = vault.encrypt_api_key(raw_key_input)
        print(f"[Crypto Result]: Sealed Ciphertext Blob: {encrypted_string[:40]}...")

        # Step 5: Save the encrypted key object into the shared data pool
        new_key_entry = APIKeyModel(
            user_id=user.id, provider="anthropic", encrypted_key_blob=encrypted_string
        )
        db.add(new_key_entry)
        db.commit()
        print(
            "[Success]: Encrypted key record safely written to long-term storage table."
        )

        # Step 6: Verify reading back and decrypting on the fly
        print("\n--- Simulating Live Proxy Retrieval Loop ---")
        stored_key_record = (
            db.query(APIKeyModel).filter(APIKeyModel.user_id == user.id).first()
        )

        print(
            f"-> Pulled from DB table: {stored_key_record.encrypted_key_blob[:40]}..."
        )

        decrypted_plaintext = vault.decrypt_api_key(
            stored_key_record.encrypted_key_blob
        )
        print(f"-> Decrypted output in RAM: '{decrypted_plaintext}'")

        if decrypted_plaintext == raw_key_input:
            print(
                "\n================ INTEGRATION VERIFICATION: PASSED ================"
            )
            print(
                "Cryptographic mapping perfectly isolated across database boundaries."
            )
            print("==================================================================")
        else:
            print("\n[FAIL]: Decrypted plaintext does not match input.")

    except Exception as e:
        print(f"[Error running pipeline]: {str(e)}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    execute_milestone1_test()
