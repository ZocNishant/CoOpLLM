import asyncio
import json

from fastapi import Depends, FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from sqlalchemy.orm import Session

from crypto_vault import CryptoVault
from database import APIKeyModel, SessionLocal, UserModel

app = FastAPI(title="CoOpLLM Full-Stack AI Gateway")
vault = CryptoVault()


# Database Dependency Injection
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ====================================================
# 1. NEW ENDPOINT: KEY REGISTRY MANAGEMENT
# ====================================================
@app.post("/v1/keys")
async def register_new_key(
    provider: str = Form(...), raw_key: str = Form(...), db: Session = Depends(get_db)
):
    """
    Accepts keys securely from the Web UI form, encrypts them, and appends them to the database pool.
    """
    if not raw_key.strip():
        raise HTTPException(status_code=400, detail="API key string cannot be empty.")

    try:
        # Securely encrypt the user's credential via AES-GCM
        encrypted_blob = vault.encrypt_api_key(raw_key.strip())

        # Default assignment to our master test tenant from Milestone 1
        default_user = db.query(UserModel).first()
        user_id = default_user.id if default_user else "system-tenant"

        new_key = APIKeyModel(
            user_id=user_id,
            provider=provider.lower(),
            encrypted_key_blob=encrypted_blob,
            key_status="ACTIVE",
        )
        db.add(new_key)
        db.commit()
        return {
            "status": "success",
            "message": f"Successfully registered encrypted {provider} key!",
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/v1/keys")
async def list_pooled_keys(db: Session = Depends(get_db)):
    """
    Returns metadata about keys currently active in the cluster (with masked strings for security).
    """
    keys = db.query(APIKeyModel).all()
    output = []
    for k in keys:
        output.append(
            {
                "id": k.id[-8:],  # Only expose last 8 characters of ID
                "provider": k.provider,
                "status": k.key_status,
                "created_at": k.created_at.strftime("%Y-%m-%d %H:%M"),
            }
        )
    return output


# ====================================================
# 2. CORE ENGINE: STREAMING PIPELINE
# ====================================================
async def mock_upstream_token_stream():
    """Simulates a live streaming text generation layer from an upstream AI."""
    mock_chunks = [
        "Connection established.\n",
        "Dynamically routing through healthiest available co-op key...\n\n",
        "Response: This is a live, token-by-token text stream payload served directly ",
        "by your secure CoOpLLM reverse proxy architecture running over asynchronous ",
        "FastAPI network sockets. Your multi-tenant key pool is operational.",
    ]
    for chunk in mock_chunks:
        # Format explicitly as standard Server-Sent Event chunks
        yield f"data: {json.dumps({'content': chunk})}\n\n".encode("utf-8")
        await asyncio.sleep(0.15)
    yield b"data: [DONE]\n\n"


@app.post("/v1/chat/completions")
async def routed_chat_completion(payload: dict, db: Session = Depends(get_db)):
    print("\n[Gateway]: Intercepting incoming chat request...")

    # Auto-reset keys to ACTIVE for local presentation testing flow
    keys = db.query(APIKeyModel).all()
    for k in keys:
        if k.key_status == "RATE_LIMITED":
            k.key_status = "ACTIVE"
    db.commit()

    active_keys = db.query(APIKeyModel).filter(APIKeyModel.key_status == "ACTIVE").all()
    if not active_keys:
        raise HTTPException(status_code=503, detail="No active keys in pool.")

    print(f"-> Selected active key ID: ...{active_keys[0].id[-8:]}")
    return StreamingResponse(
        mock_upstream_token_stream(), media_type="text/event-stream"
    )


# ====================================================
# 3. VISUAL INTERFACE: THE WEB FRONTEND DASHBOARD
# ====================================================
@app.get("/", response_class=HTMLResponse)
async def serve_dashboard_ui():
    """
    Returns a unified responsive administration panel built with Tailwind CSS.
    """
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>CoOpLLM Gateway Control Panel</title>
        <script src="https://cdn.tailwindcss.com"></script>
    </head>
    <body class="bg-gray-900 text-gray-100 min-h-screen font-sans">
        <div class="container mx-auto p-6 max-w-6xl">
            <header class="border-b border-gray-800 pb-4 mb-8">
                <h1 class="text-3xl font-bold text-indigo-400">⚡ CoOpLLM Dashboard</h1>
                <p class="text-sm text-gray-400">Secure Multi-Tenant BYOK API Key Rotation & Routing Engine</p>
            </header>

            <div class="grid grid-cols-1 md:grid-cols-3 gap-8">
                <div class="space-y-6 md:col-span-1">
                    <div class="bg-gray-800 p-6 rounded-lg border border-gray-700 shadow-md">
                        <h2 class="text-lg font-semibold text-gray-200 mb-4">Donate API Key to Pool</h2>
                        <form id="keyForm" class="space-y-4">
                            <div>
                                <label class="block text-xs font-medium text-gray-400 mb-1">Provider Network</label>
                                <select name="provider" class="w-full bg-gray-900 border border-gray-700 rounded p-2 text-sm text-gray-200 focus:outline-none focus:border-indigo-500">
                                    <option value="anthropic">Anthropic Claude</option>
                                    <option value="openai">OpenAI ChatGPT</option>
                                </select>
                            </div>
                            <div>
                                <label class="block text-xs font-medium text-gray-400 mb-1">Secret API Token</label>
                                <input type="password" name="raw_key" placeholder="sk-ant-..." class="w-full bg-gray-900 border border-gray-700 rounded p-2 text-sm text-gray-200 focus:outline-none focus:border-indigo-500">
                            </div>
                            <button type="button" onclick="submitKey()" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-medium py-2 rounded text-sm transition duration-200">
                                Encrypt & Register Key
                            </button>
                        </form>
                    </div>

                    <div class="bg-gray-800 p-6 rounded-lg border border-gray-700 shadow-md">
                        <div class="flex justify-between items-center mb-4">
                            <h2 class="text-lg font-semibold text-gray-200">Active Cluster Pool</h2>
                            <button onclick="refreshKeys()" class="text-xs text-indigo-400 hover:underline">Refresh</button>
                        </div>
                        <div id="poolMonitor" class="space-y-2 max-h-60 overflow-y-auto pr-1 text-sm">
                            <p class="text-gray-500 italic text-xs">Querying cluster inventory...</p>
                        </div>
                    </div>
                </div>

                <div class="md:col-span-2 flex flex-col bg-gray-800 border border-gray-700 rounded-lg shadow-md h-[550px]">
                    <div class="p-4 border-b border-gray-700 bg-gray-850 rounded-t-lg">
                        <h2 class="text-md font-semibold text-gray-200">High-Availability Streaming Console</h2>
                    </div>
                    <div id="chatOutput" class="flex-1 p-4 overflow-y-auto space-y-4 font-mono text-sm leading-relaxed bg-gray-950 text-emerald-400">
                        <div class="text-gray-500">// System initialized. Enter a prompt to test asynchronous stream routing across decrypted database tokens.</div>
                    </div>
                    <div class="p-4 border-t border-gray-700 bg-gray-850 rounded-b-lg flex gap-2">
                        <input type="text" id="promptInput" placeholder="Ask CoOpLLM something..." class="flex-1 bg-gray-900 border border-gray-700 rounded px-4 py-2 text-sm text-gray-200 focus:outline-none focus:border-indigo-500" onkeypress="if(event.key === 'Enter') sendPrompt()">
                        <button onclick="sendPrompt()" class="bg-emerald-600 hover:bg-emerald-500 text-white px-6 py-2 rounded text-sm font-medium transition duration-200">Run</button>
                    </div>
                </div>
            </div>
        </div>

        <script>
            async function refreshKeys() {
                const monitor = document.getElementById('poolMonitor');
                try {
                    const response = await fetch('/v1/keys');
                    const keys = await response.json();
                    if(keys.length === 0) {
                        monitor.innerHTML = `<p class="text-gray-500 italic text-xs">Pool is empty. Add a key above to initiate cluster operations.</p>`;
                        return;
                    }
                    monitor.innerHTML = keys.map(k => `
                        <div class="flex justify-between items-center bg-gray-900 p-2 rounded border border-gray-800">
                            <div>
                                <span class="font-bold text-gray-300 capitalize">${k.provider}</span>
                                <span class="text-xs text-gray-500 font-mono block">ID: ...${k.id}</span>
                            </div>
                            <span class="px-2 py-0.5 text-xs rounded-full font-semibold ${k.status === 'ACTIVE' ? 'bg-emerald-900/50 text-emerald-400' : 'bg-rose-900/50 text-rose-400'}">
                                ${k.status}
                            </span>
                        </div>
                    `).join('');
                } catch (err) {
                    monitor.innerHTML = `<p class="text-rose-400 text-xs">Failed to fetch cluster health matrix.</p>`;
                }
            }

            async function submitKey() {
                const form = document.getElementById('keyForm');
                const formData = new FormData(form);
                try {
                    const response = await fetch('/v1/keys', { method: 'POST', body: formData });
                    const res = await response.json();
                    alert(res.message || res.detail);
                    form.reset();
                    refreshKeys();
                } catch (err) {
                    alert("Error posting credential token payload mapping.");
                }
            }

            async function sendPrompt() {
                const input = document.getElementById('promptInput');
                const output = document.getElementById('chatOutput');
                const prompt = input.value.strip ? input.value.strip() : input.value;
                if(!prompt) return;

                input.value = '';
                output.innerHTML += `<div class="text-indigo-400 mt-2"><strong>👤 User:</strong> ${prompt}</div>`;
                output.innerHTML += `<div class="text-emerald-400 mt-2"><strong>🤖 CoOpLLM:</strong> <span id="currentResponse"></span></div>`;
                output.scrollTop = output.scrollHeight;

                const streamSpan = document.getElementById('currentResponse');

                try {
                    // Production-grade async HTTP stream reading via Fetch API body reader
                    const response = await fetch('/v1/chat/completions', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ model: 'coop-mesh', messages: [{role: 'user', content: prompt}], stream: true })
                    });

                    const reader = response.body.getReader();
                    const decoder = new TextDecoder();
                    let finished = false;

                    while (!finished) {
                        const { value, done } = await reader.read();
                        if (done) break;
                        
                        const textChunk = decoder.decode(value);
                        // Parse standard server-sent event lines
                        const lines = textChunk.split('\\n');
                        for (let line of lines) {
                            if (line.startsWith('data: ')) {
                                const dataStr = line.replace('data: ', '').trim();
                                if (dataStr === '[DONE]') {
                                    finished = true;
                                    break;
                                }
                                try {
                                    const parsed = JSON.parse(dataStr);
                                    streamSpan.innerHTML += parsed.content;
                                    output.scrollTop = output.scrollHeight;
                                } catch(e) {}
                            }
                        }
                    }
                    // Remove placeholder binding identifier tag once stream ends cleanly
                    streamSpan.removeAttribute('id');
                } catch (err) {
                    output.innerHTML += `<div class="text-rose-400 mt-1">// Network Stream Error encountered.</div>`;
                }
            }

            // Initialization execution hooks
            window.onload = refreshKeys;
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content, status_code=200)
