from pathlib import Path
import os, sys, threading, json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
if (
    ROOT == Path("/workspace/linguaswitch")
    and (ROOT.parent / "scratch" / "py").is_dir()
):
    sys.path.insert(0, str(ROOT.parent / "scratch" / "py"))
import torch
from engine import Engine, meta, LANG

torch.set_num_threads(1)
engine = Engine()
lock = threading.Lock()
static = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
    "/font.woff2": ("font.woff2", "font/woff2"),
    "/icons.js": ("icons.js", "text/javascript"),
}


class Handler(BaseHTTPRequestHandler):
    def send(self, code, data, content="application/json"):
        body = (
            data
            if isinstance(data, bytes)
            else json.dumps(data, ensure_ascii=False).encode()
        )
        self.send_response(code)
        for field, value in [
            ("Content-Length", len(body)),
            ("Content-Type", content),
            ("Cache-Control", "no-store"),
            ("X-Content-Type-Options", "nosniff"),
            (
                "Content-Security-Policy",
                "default-src 'self'; object-src 'none'; base-uri 'none'",
            ),
        ]:
            self.send_header(field, str(value))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        url = urlsplit(self.path).path
        if url in static:
            f, mime = static[url]
            return self.send(200, (ROOT / "public" / f).read_bytes(), mime)
        if url == "/model":
            return self.send(
                200,
                {
                    "pretrained": False,
                    "languages": LANG,
                    "word_model": meta("word_report"),
                    "conversation": meta("chat"),
                    "hindi_english": meta("news"),
                },
            )
        self.send(404, {"error": "Not found"})

    do_HEAD = do_GET

    def do_POST(self):
        if self.path != "/translate":
            return self.send(404, {"error": "Not found"})
        if self.headers.get_content_type() != "application/json":
            return self.send(415, {"error": "Use JSON."})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 8192:
                return self.send(413, {"error": "Invalid request size."})
            obj = json.loads(self.rfile.read(n))
            if not isinstance(obj, dict) or not isinstance(obj.get("text"), str):
                raise ValueError("Enter some text.")
            if not lock.acquire(timeout=3):
                return self.send(429, {"error": "Model busy. Try again shortly."})
            try:
                answer = engine.translate(obj["text"], obj.get("target"))
            finally:
                lock.release()
            self.send(200, answer)
        except ValueError as e:
            self.send(400, {"error": str(e)})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            self.send(500, {"error": "Unable to translate this message."})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(
        ("0.0.0.0", int(os.getenv("PORT", "3000"))), Handler
    ).serve_forever()
