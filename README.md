# CoOpLLM: Secure Multi-Tenant BYOK AI Gateway

CoOpLLM is a high-performance, asynchronous reverse proxy gateway designed to solve the problem of individual API rate limits (HTTP 429) through a secure, decentralized Bring-Your-Own-Key (BYOK) pooling mechanism.

Instead of routing application traffic directly to isolated upstream AI providers, users interact with this centralized gateway interface. The system securely decrypts pooled tenant credentials on the fly within RAM, routes payloads through the healthiest available token stream, and safely handles failovers seamlessly.

---

## 🚀 Architectural Core & Technical Achievements

- **Multi-Tenant Key Pooling (BYOK):** Implemented a Bring-Your-Own-Key data layer allowing separate users to securely upload their personal API keys, which are aggregated into a high-availability collective processing pool.
- **Authenticated Envelope Encryption:** Developed a bulletproof security layer utilizing **AES-256-GCM** authenticated encryption via `cryptography.hazmat`. Plaintext keys are never stored on disk; they exist only as encrypted base64 blobs and are decrypted safely in RAM right before network dispatch.
- **Asynchronous Non-Blocking Routing Engine:** Built on top of **FastAPI** and **SQLAlchemy 2.0**, the engine utilizes Python's ASGI architecture to process concurrent requests without blocking execution threads.
- **Server-Sent Events (SSE) Streaming:** Engineered a live, token-by-token stream generator pipe. The gateway maintains open client connections and asynchronously pumps streamed payloads back to the front-end browser terminal with sub-millisecond network latency.
- **Responsive Control Dashboard:** Built an integrated single-page user interface using HTML5, Tailwind CSS, and async JavaScript Body Readers to manage live database registrations and monitor cluster pool health visually.

---

## 🛠️ Tech Stack Matrix

| Architectural Layer       | Component                 | Technology Used                            |
| :------------------------ | :------------------------ | :----------------------------------------- |
| **API & Routing Core**    | Web Server / Framework    | FastAPI + Uvicorn (ASGI)                   |
| **Database ORM**          | Data Persistence Layer    | SQLAlchemy 2.0 (SQLite Local Development)  |
| **Security/Cryptography** | Credential Isolation      | AES-256-GCM (Authenticated Encryption)     |
| **Networking Client**     | Async I/O Connection Pool | HTTPX Client                               |
| **UI Presentation Layer** | Frontend Suite            | Tailwind CSS + Native Streaming JavaScript |

---

## 🧬 Data Model Architecture (PostgreSQL/SQLite Native)

The underlying relational schema isolates tenant boundaries while allowing the gateway router to perform pool load balancing:

- **`users` Table:** Manages core system tenant accounts and tracking scopes.
- **`api_keys` Table:** Houses the encrypted credentials (`encrypted_key_blob`), vendor tracking (`provider`), and live cluster status tracking flags (`ACTIVE`, `RATE_LIMITED`).

---

## ⚙️ Installation & Local Execution

### 1. Clone and Install Dependencies

Navigate to your repository and install the verified core technical libraries:

```bash
pip install fastapi uvicorn sqlalchemy cryptography httpx pydantic
```
