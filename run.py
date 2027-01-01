"""One command: set everything up the first time, then open the assistant in your browser."""
import atexit
import hashlib
import http.client
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Python 3.10 or newer is needed. Get it from https://www.python.org/downloads/")

from assistant import CHAT_MODEL, EMBED_MODEL, INDEX, OLLAMA, OPTIONS, PDF, ROOT, Assistant, ollama

PDF_URL = "https://aicte.gov.in/sites/default/files/CS%20(AIDS).pdf"
PDF_SHA256 = "2b60b80659a47056f5465ae55fa525b6d7447fbcd3981f4d28a72b6675d83dcc"
PORT = os.environ.get("PORT", "8000")
if not PORT.isdecimal() or not 1024 <= int(PORT) <= 65535:
    sys.exit("PORT must be a number from 1024 to 65535.")
PORT = int(PORT)


def ollama_up():
    try:
        urllib.request.urlopen(OLLAMA + "version", timeout=3).read()
        return True
    except OSError:
        return False


def start_ollama():
    """Run a private Ollama. The shared one stores about 150 MB per past question, up to 8 GB; ours has that switched off."""
    if ollama_up():
        return
    places = [Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Ollama/ollama.exe", Path("/usr/local/bin/ollama"),
              Path("/opt/homebrew/bin/ollama"), Path("/Applications/Ollama.app/Contents/Resources/ollama")]
    exe = shutil.which("ollama") or next((str(p) for p in places if p.is_file()), None)
    if not exe:
        sys.exit("Ollama is not installed. Install it from https://ollama.com/download, then run this again.")
    print("Starting Ollama...")
    address = OLLAMA.split("/")[2]
    server = subprocess.Popen([exe, "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              env={**os.environ, "OLLAMA_HOST": address, "LLAMA_ARG_CACHE_RAM": "0",
                                   "OLLAMA_NO_CLOUD": "1"})
    atexit.register(stop_ollama, server)
    for _ in range(60):
        if ollama_up():
            return
        time.sleep(1)
    sys.exit("Ollama did not start. Restart your computer, then run this again.")


def stop_ollama(server):
    for model in (CHAT_MODEL, EMBED_MODEL):      # unload first, or the model process outlives the server
        try:
            ollama("generate", model=model, keep_alive=0)
        except OSError:
            pass
    server.terminate()


def pull(model):
    have = json.load(urllib.request.urlopen(OLLAMA + "tags", timeout=30))["models"]
    if any(m["name"] in (model, model + ":latest") for m in have):
        return
    print(f"Downloading {model} (first time only)")
    req = urllib.request.Request(OLLAMA + "pull", json.dumps({"model": model}).encode())
    status, error = "", "the connection was cut"
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            for line in r:
                s = json.loads(line)
                status, error = s.get("status", ""), s.get("error", error)
                if s.get("total"):
                    print(f"\r  {s.get('completed', 0) / 1e6:6.0f} of {s['total'] / 1e6:.0f} MB", end="", flush=True)
    except urllib.error.HTTPError as e:
        error = e.read().decode(errors="replace")
    except (OSError, ValueError, http.client.HTTPException) as e:
        error = e
    print()
    if status != "success":
        sys.exit(f"Could not download {model}: {error}\nRun this again to continue the download. "
                 "If it mentions a newer version, update Ollama from https://ollama.com/download first.")


def valid_pdf():
    return PDF.exists() and hashlib.sha256(PDF.read_bytes()).hexdigest() == PDF_SHA256


def get_document():
    if valid_pdf():
        return
    print("Downloading the AICTE curriculum...")
    PDF.parent.mkdir(exist_ok=True)
    try:
        with urllib.request.urlopen(PDF_URL, timeout=120) as r:
            PDF.write_bytes(r.read())
    except (OSError, http.client.HTTPException) as e:
        # Some Python installs on Macs lack certificates; curl uses the system's own.
        if shutil.which("curl"):
            subprocess.run(["curl", "-fsSL", "--max-time", "120", "-o", str(PDF), PDF_URL])
        if valid_pdf():
            return
        sys.exit(f"Could not download it ({e}).\nOpen {PDF_URL} in a browser, save it as {PDF}, then run this again.")
    if not valid_pdf():
        PDF.unlink()
        sys.exit("AICTE's file is not the version this project was tested on, so setup stopped. See README.")


def build_index():
    if INDEX.exists():
        return
    packages = ROOT / ".packages"
    print("Reading the document and building the search index...")
    if not importlib.util.find_spec("pip"):
        sys.exit("This Python has no pip. Install Python from https://www.python.org/downloads/ "
                 "(on Debian or Ubuntu: sudo apt install python3-pip), then run this again.")
    done = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "--upgrade",
                           "--target", str(packages), "-r", str(ROOT / "requirements.txt")])
    if done.returncode:
        sys.exit("Could not install the PDF reader. Check your internet connection, then run this again.")
    sys.path.insert(0, str(packages))
    import ingest
    ingest.main()


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"      # on Windows this would let two copies share one port


class Handler(BaseHTTPRequestHandler):
    def parse_request(self):
        # Only answer to this machine's own name, so another website cannot pose as this page.
        if not super().parse_request():
            return False
        if self.headers.get("Host") not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
            self.send_error(403)
            return False
        return True

    def reply(self, code, body, kind="application/json"):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self.reply(200, (ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/document.pdf":
            self.reply(200, PDF.read_bytes(), "application/pdf")
        else:
            self.reply(404, {"error": "Not found"})

    def do_POST(self):
        # Requiring JSON stops other websites from posting here through the browser.
        if self.path != "/ask" or self.headers.get("Content-Type") != "application/json":
            return self.reply(404, {"error": "Not found"})
        try:
            size = max(0, int(self.headers.get("Content-Length", 0)))
            question = json.loads(self.rfile.read(min(size, 10_000)))["question"]
            question = question.strip()[:500] if isinstance(question, str) and re.search(r"\w", question) else ""
        except (ValueError, KeyError, TypeError, RecursionError):
            question = ""
        if not question:
            return self.reply(400, {"error": "Type a question first."})
        started = time.perf_counter()
        try:
            result = self.server.assistant.ask(question)
        except (OSError, KeyError) as e:
            print("Error:", e)
            return self.reply(503, {"error": "The model did not respond. Check that Ollama is running, then try again."})
        self.reply(200, {**result, "seconds": round(time.perf_counter() - started, 1)})

    def log_message(self, *args):
        pass


def main():
    start_ollama()
    pull(CHAT_MODEL)
    pull(EMBED_MODEL)
    get_document()
    build_index()
    assistant = Assistant()
    print("Loading the model...")
    try:
        ollama("chat", model=CHAT_MODEL, messages=[], keep_alive="30m", options=OPTIONS)
    except urllib.error.HTTPError as e:
        sys.exit(f"The model could not load: {e.read().decode()}\nClose other apps to free memory, then run this again.")
    try:
        server = Server(("127.0.0.1", PORT), Handler)
    except OSError:
        sys.exit(f"Port {PORT} is busy. Close the other copy, or set the PORT variable to another number.")
    server.assistant = assistant
    url = f"http://127.0.0.1:{PORT}"
    print(f"\nReady: {url}\nPress Ctrl+C to stop.")
    if "--no-browser" not in sys.argv:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
