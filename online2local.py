import os, sys, json, getpass, uvicorn, httpx, ctypes, gc, secrets, html, re
from urllib.parse import urlparse
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, JSONResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
# NOW, IT IS THE BEGINNING OF A FANTASTIC STORY!
# LET'S MAKE A JOURNEY TO THE CAVE OF MONSTERS!
#                  ! GOOD LUCK !
def secure_linux_environment():
    if os.name != 'posix':
        return

    if os.geteuid() == 0:
        print("?RAN AS ROOT OR WITH SUDO      ERROR")
        sys.exit(1)

    import resource

    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    except Exception as e:
        print(f"?COULD NOT DISABLE CORE DUMPS {e}      ERROR")
    try:
        libc = ctypes.CDLL("libc.so.6", use_errno=True)
        libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
        libc.prctl.restype = ctypes.c_int
        libc.mlockall.argtypes = [ctypes.c_int]
        libc.mlockall.restype = ctypes.c_int
        result_prctl = libc.prctl(4, 0, 0, 0, 0)
        if result_prctl != 0:
            err = ctypes.get_errno()
            print(f"?PROCESS DUMPABLE RESTRICTION FAILED {err}     ERROR")

        _, hard = resource.getrlimit(resource.RLIMIT_MEMLOCK)
        resource.setrlimit(resource.RLIMIT_MEMLOCK, (hard, hard))
        result_mlock = libc.mlockall(3)
        if result_mlock != 0:
            err = ctypes.get_errno()
            print(f"?RAM LOCKING FAILED {err}      ERROR")

    except Exception as e:
        print(f"?SECURITY MODULES FAILED TO LOAD {e}       ERROR")

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "o2l.json")
uipat = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui.html")
ALLOWED_ORIGINS = ["http://127.0.0.1:8000", "http://localhost:8000"]

RAM_VAULT = {"api_key": None, "proxy_token": None}
config = {}
@asynccontextmanager
async def lifespan(app):
    app.state.http = httpx.AsyncClient()
    yield
    await app.state.http.aclose()

app = FastAPI(title="Online to Local", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["127.0.0.1", "localhost"],
)

def load_or_create_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    
    print("\nORIGINALLY CREATED BY  \nK\n.U\n..K\n...I\n..C\n.H\nA\n.N\n")
    url = input("PLEASE, WRITE THE PROVIDER URL: ").strip()
    
    config = {
        "url": url
    }
    
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=4)
    print(f"SETTS SAVED IN {CONFIG_FILE}\n")
    return config

def is_authorized(supplied: str) -> bool:
    token = RAM_VAULT["proxy_token"]
    if not token or not supplied:
        return False
    return secrets.compare_digest(supplied.encode(), token.encode())

def bearer_from(request: Request) -> str:
    auth = request.headers.get("authorization", "")
    if auth[:7].lower() == "bearer ":
        return auth[7:].strip()
    return ""

async def provider_get(url: str):
    headers = {"Authorization": f"Bearer {RAM_VAULT['api_key']}"}
    try:
        res = await app.state.http.get(url, headers=headers, timeout=15.0)
        return JSONResponse(status_code=res.status_code, content=res.json())
    except Exception as e:
        return JSONResponse(status_code=502, content={"error": f"PROVIDER REQUEST FAILED: {type(e).__name__}"})

@app.get("/")
async def serve_ui(request: Request):
    if not is_authorized(request.query_params.get("token", "")):
        return HTMLResponse(content="?UNAUTHORIZED      ERROR", status_code=401)

    token = RAM_VAULT["proxy_token"]
    provider_safe = html.escape(str(config.get('provider', '')), quote=True)
    url_safe = html.escape(str(config.get('url', '')), quote=True)
    model_safe = html.escape(str(config.get('model', '')), quote=True)
    reasoning_cur = config.get('reasoning', '')
    reasoning_opts = "".join(
        f'<label><input type="radio" name="reasoning" value="{v}"{" checked" if reasoning_cur == v else ""}><span>{label}</span></label>'
        for v, label in [
            ("", "DEFAULT"),
            ("none", "NULL"),
            ("minimal", "MIN"),
            ("low", "LOW"),
            ("medium", "MED"),
            ("high", "MAX"),
        ]
    )

    with open(uipat, "r", encoding="utf-8") as f:
        template = f.read()
    values = {
        "TOKEN": token,
        "PROVIDER": provider_safe,
        "URL": url_safe,
        "MODEL": model_safe,
        "REASONING_OPTS": reasoning_opts,
    }

    html_content = re.sub(
        r"__(TOKEN|PROVIDER|URL|MODEL|REASONING_OPTS)__",
        lambda m: values[m.group(1)],
        template,
    )

    return HTMLResponse(
        content=html_content,
        headers={
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "X-Frame-Options": "DENY",
            "X-Content-Type-Options": "nosniff",
        },
    )

@app.get("/api/models")
async def get_models(request: Request):
    if not is_authorized(bearer_from(request)):
        return JSONResponse(status_code=401, content={"error": "Unauthorized."})
    if not RAM_VAULT["api_key"]:
        return JSONResponse(status_code=500, content={"error": "?API KEY WASN'T FOUND       ERROR"})

    models_url = config["url"].replace("/chat/completions", "/models")
    return await provider_get(models_url)

@app.get("/api/providers")
async def get_providers(request: Request):
    if not is_authorized(bearer_from(request)):
        return JSONResponse(status_code=401, content={"error": "Unauthorized."})
    if not RAM_VAULT["api_key"]:
        return JSONResponse(status_code=500, content={"error": "?API KEY WASN'T FOUND       ERROR"})

    model = request.query_params.get("model", "").strip()
    base_model = model.split(":")[0]

    if ".." in base_model or not re.fullmatch(r"[a-zA-Z0-9._-]+/[a-zA-Z0-9._-]+", base_model):
        return JSONResponse(status_code=400, content={"error": "Invalid model format."})

    endpoints_url = config["url"].replace("/chat/completions", f"/models/{base_model}/endpoints")
    return await provider_get(endpoints_url)

@app.post("/api/save")
async def save_config(request: Request):
    if not is_authorized(bearer_from(request)):
        return JSONResponse(status_code=401, content={"error": "Unauthorized."})

    try:
        data = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"error": "?INVALID JSON PAYLOAD       ERROR"})

    model = data.get("model") if isinstance(data, dict) else None
    provider = data.get("provider", "") if isinstance(data, dict) else None
    if not isinstance(model, str) or len(model) > 200:
        return JSONResponse(status_code=400, content={"error": "?INVALID MODEL        ERROR"})
    if not isinstance(provider, str) or len(provider) > 100:
        return JSONResponse(status_code=400, content={"error": "?INVALID PROVIDER       ERROR"})
    reasoning = data.get("reasoning", "") if isinstance(data, dict) else None
    if reasoning not in ("", "none", "minimal", "low", "medium", "high"):
        return JSONResponse(status_code=400, content={"error": "?INVALID REAS. INPUT     ERROR"})

    config["model"] = model.strip()
    config["provider"] = provider.strip()
    config["reasoning"] = reasoning
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=4)
    return {"status": "success"}

@app.post("/v1/chat/completions")
async def proxy_completions(request: Request):
    origin = request.headers.get("origin")
    if origin and origin not in ALLOWED_ORIGINS:
        return JSONResponse(status_code=403, content={"error": "?BLOCKED ORIGIN      ERROR"})
    if not RAM_VAULT["api_key"]:
        return JSONResponse(status_code=500, content={"error": "?API KEY WASN'T FOUND       ERROR"})
    content_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if content_type != "application/json":
        return JSONResponse(status_code=415, content={"error": "?UNSUPPORTED MEDIA TYPE      ERROR"})
    try:
        payload = await request.json()
        if not isinstance(payload, dict):
            raise ValueError
    except Exception:
        return JSONResponse(status_code=400, content={"error": "?INVALID JSON PAYLOAD       ERROR"})
    if "model" in config and config["model"]:
        payload["model"] = config["model"]
        
    print(f"\n[INPUT]\n{json.dumps(payload, indent=2)}\n")

    headers = {
        "Authorization": f"Bearer {RAM_VAULT['api_key']}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    if "openrouter" in config["url"].lower():
        headers["HTTP-Referer"] = "http://127.0.0.1:8000"
        headers["X-Title"] = "Online to Local"

        prov = config.get("provider", "").strip()
        if prov and prov.lower() not in ("auto", "openrouter"):
            payload["provider"] = {"order": [prov]}
        reas = config.get("reasoning", "")
        if reas in ("none", "minimal", "low", "medium", "high"):
            payload["reasoning"] = {"effort": reas}

    is_stream = payload.get("stream", False)

    async def stream_generator():
        print("\n[Stream Output]")
        buffer = ""
        async with app.state.http.stream("POST", config["url"], json=payload, headers=headers, timeout=120.0) as response:
            if response.status_code != 200:
                error_msg = f"?PROVIDER RETURNED {response.status_code}        ERROR\n\n"
                print(error_msg)
                yield error_msg.encode("utf-8")
                return
            async for chunk in response.aiter_bytes():
                yield chunk
                buffer += chunk.decode("utf-8", errors="replace")
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if line.startswith("data: ") and line.strip() != "data: [DONE]":
                        try:
                            data = json.loads(line[6:])
                            delta = data.get("choices", [{}])[0].get("delta", {})
                            
                            text_to_print = (delta.get("reasoning") or delta.get("reasoning_content") or "") + (delta.get("content") or "")
                            if text_to_print:
                                sys.stdout.write(re.sub(r"[^\x20-\x7e\n]", lambda m: m.group(0).encode("unicode_escape").decode("ascii"), text_to_print))
                                sys.stdout.flush()
                        except Exception:
                            pass # damn you indentation
        print()

    if is_stream:
        return StreamingResponse(stream_generator(), media_type="text/event-stream")
    else:
        try:
            response = await app.state.http.post(config["url"], json=payload, headers=headers, timeout=120.0)
        except httpx.HTTPError as e:
            return JSONResponse(status_code=502, content={"error": f"PROVIDER REQUEST FAILED: {type(e).__name__}"})
        try:
            res_json = response.json()
            print(f"\n[OUTPUT]\n{json.dumps(res_json, indent=2)}\n")
            return JSONResponse(status_code=response.status_code, content=res_json)
        except ValueError:
            return JSONResponse(status_code=502, content={"error": f"PROVIDER RETURNED A NON-JSON RESPONSE ({response.status_code})."})

def main():
    secure_linux_environment()
    
    config_data = load_or_create_config()
    config.update(config_data)
    parsed_url = urlparse(str(config.get("url", "")))
    if parsed_url.scheme != "https" or not parsed_url.hostname:
        print(f"?INVALID PROVIDER URL {config.get('url')}       ERROR")
        sys.exit(1)
    print(f"TARGET URL: {config['url']}")
    RAM_VAULT["api_key"] = getpass.getpass(prompt="PASTE API KEY NOW: ").strip()

    os.system('clear' if os.name == 'posix' else 'cls')
    
    print("RECEIVED API KEY")
    RAM_VAULT["proxy_token"] = secrets.token_urlsafe(32)
    print("STARTING LOCAL GATEWAY, PLEASE WAIT FOR A WHILE\n")
    print(f"SETTINGS PAGE:    http://127.0.0.1:5000/?token={RAM_VAULT['proxy_token']}")
    
    uvicorn.run(app, host="127.0.0.1", port=5000, log_level="info", access_log=False)

if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        RAM_VAULT["api_key"] = None
        RAM_VAULT["proxy_token"] = None
        gc.collect()
    print("\n?BREAK     ERROR") # oshimaii