"""A page in your own browser: drop PDFs, watch them convert, copy or save the result. Nothing listens outside this
computer. After the program stops, only what you saved is left, and the AI's answers in the reply cache."""
import io
import json
import re
import secrets
import signal
import sys
import tempfile
import threading
import webbrowser
import zipfile
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from urllib.parse import unquote

from . import overview, readers, trial
from .apps import stop
from .cli import plain_name, summary
from .convert import convert, files_of, save
from .layout import Layout
from .log import Log
from .pdf import PdfError

MAX_UPLOAD = 300 * 1024 * 1024
MAX_JOBS = 200
HERE = re.compile(r"http://127\.0\.0\.1:\d{2,5}/v1")
SECURITY = {"Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
                                       "img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
            "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"}
PAGES = {"/": ("page.html", "text/html"), "/page.js": ("page.js", "text/javascript"),
         "/papers.js": ("papers.js", "text/javascript"), "/page.css": ("page.css", "text/css")}


class Jobs:
    """Papers waiting, running and done. One worker: PDFium must stay on one thread, and the AI requests of a paper
    already run side by side."""

    def __init__(self, folder):
        self.folder, self.jobs, self.order = Path(folder), {}, []
        self.changed = threading.Condition()
        self.signing_in = {}
        threading.Thread(target=self._work, daemon=True).start()

    def add(self, name, data, reader, model, figures, has_log=False):
        key = secrets.token_hex(8)
        with self.changed:
            if len(self.jobs) >= MAX_JOBS:
                raise ValueError("Too many papers; restart the program")
            name = self._free_name(name)
            (self.folder / key).mkdir()
            (self.folder / key / name).write_bytes(data)
            self.jobs[key] = {"id": key, "name": name, "state": "waiting", "percent": 0, "message": "Waiting",
                              "reader": reader, "model": model, "figures": figures, "log": has_log, "cancel": threading.Event()}
            self.order.append(key)
            self.changed.notify()
        return key

    def _free_name(self, name):
        """Two papers called alike must both fit into one folder."""
        taken = {job["name"].casefold() for job in self.jobs.values()} | {f"{Path(overview.NAME).stem}.pdf".casefold()}
        stem, n = Path(name).stem, 2
        while name.casefold() in taken:
            name, n = f"{stem} ({n}).pdf", n + 1
        return name

    def show(self):
        with self.changed:
            return [{k: v for k, v in job.copy().items() if k not in ("reader", "figures", "cancel", "target", "finished")}
                    for job in self.jobs.values()]

    def again(self, key, has_log=False, **chosen):
        """Convert a paper once more: after signing in, with another reader and model, or with a log. What was read before
        is kept, so only the rest is asked."""
        with self.changed:
            job = self.jobs[key]
            if job["state"] in ("failed", "cancelled") or (job["state"] == "done" and has_log):
                job.update(state="waiting", percent=0, message="Waiting", log=job["log"] or has_log, cancel=threading.Event(),
                           **chosen)
                self.order.append(key)
                self.changed.notify()

    def sign_in(self, name):
        """Open the app's own sign-in; a second click while it waits changes nothing."""
        with self.changed:
            if name not in self.signing_in or self.signing_in[name].poll() is not None:
                self.signing_in[name] = readers.APPS[name].sign_in()

    def cancel(self, key):
        job = self.jobs[key]
        job["cancel"].set()
        with self.changed:
            if job["state"] == "waiting":
                _ended(job, "cancelled", "Cancelled")

    def stop(self):
        """Nothing more is sent to an AI once the program is told to stop."""
        for key in list(self.jobs):
            self.cancel(key)
        for process in self.signing_in.values():
            stop(process)

    def _work(self):
        layout = None
        while True:
            with self.changed:
                self.changed.wait_for(lambda: self.order)
                job = self.jobs[self.order.pop(0)]
                if job["state"] != "waiting":            # cancelled, or already done because it was in the line twice
                    continue
                job.update(state="running", message="Starting")
            try:
                layout = layout or Layout()
                self._run(job, layout)
            except readers.Cancelled:
                _ended(job, "cancelled", "Cancelled")
            except (PdfError, readers.ReaderError) as error:
                _ended(job, "failed", str(error))
            except Exception as error:                    # one bad paper must not stop the others
                _ended(job, "failed", f"Unexpected problem: {type(error).__name__}: {error}")

    def _run(self, job, layout):
        def progress(done, total, message):
            job.update(percent=100 * done // max(total, 1), message=message)

        source = self.folder / job["id"] / job["name"]
        reader = pick(job["reader"], job["model"], job["cancel"])
        history = Log() if job["log"] else None
        try:
            result = convert(source, reader, layout, progress, job["cancel"], history=history, figures=job["figures"])
        finally:
            if history:
                history.save(files_of(source.stem, source.parent / "result"))
                job.update(target=source.parent / "result" / f"{source.stem}.md")
        target = save(result, source.parent / "result")
        job.update(state="done", percent=100, target=target, finished=target,
                   message="\n".join([f"Read by {result.report['reader']}"] * bool(reader) + summary(result.report)))


def _ended(job, state, message):
    """A second run that did not finish leaves the result of the first one in place."""
    if "finished" in job:
        job.update(state="done", percent=100, target=job["finished"], message=f"{message}. The earlier result is kept")
    else:
        job.update(state=state, message=message)


def pick(reader, model, cancel=None):
    """The reader for a choice on the page: an app, "none", or a program on this computer by its address."""
    if HERE.fullmatch(reader):
        return readers.choose("auto", model, reader, cancel)
    return readers.choose(reader, model, cancel=cancel)


def _zipped(targets):
    """The files of these papers in one folder; with several papers also the list that tells an AI where to begin."""
    data, folders = io.BytesIO(), list(dict.fromkeys(target.parent for target in targets))
    listed = overview.text(path for folder in folders for path in folder.glob("files/*/report.json"))
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as archive:
        if listed:
            archive.writestr(overview.NAME, listed)
        for folder in folders:
            for path in sorted(p for p in folder.rglob("*") if p.is_file()):
                archive.write(path, path.relative_to(folder))
    return data.getvalue()


def safe_name(name):
    """The file name of an upload, without anything that could lead out of its folder."""
    name = re.sub(r'[\x00-\x1f<>:"/\\|?*]', "_", unquote(name)).strip(" .")
    stem = plain_name(re.sub(r"\.pdf$", "", name, flags=re.I)[:120])
    return f"{stem or 'paper'}.pdf"


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def __init__(self, jobs, key, *args):
        self.jobs, self.key = jobs, key
        super().__init__(*args)

    def log_message(self, *_):
        pass

    def _send(self, status, body, kind="application/json", name=""):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8" if kind.startswith("text/") else kind)
        self.send_header("Content-Length", str(len(body)))
        for key, value in SECURITY.items():
            self.send_header(key, value)
        if name:
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
        self.end_headers()
        self.wfile.write(body)

    def _refuse(self, status, message):
        self.close_connection = True                      # an unread upload must not be taken for the next request
        self._send(status, {"error": message})

    def _is_local(self):
        """Nobody else may use this server. Other web pages: the address must be ours, and changes need our header. Other
        people and programs on this computer: every path starts with a secret that only the opened page knows."""
        host = self.headers.get("Host", "")
        port = self.server.server_address[1]
        if host not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            return False
        start, _, rest = self.path[1:].partition("/")
        if not secrets.compare_digest(start.encode(), self.key.encode()):
            return False
        self.path = f"/{rest}"
        return self.command == "GET" or self.headers.get("X-Paper2AI") == "1"

    def do_GET(self):
        if not self._is_local():
            return self._refuse(HTTPStatus.FORBIDDEN, "Open the whole address shown in the terminal")
        if self.path == "/" and not self.requestline.split()[1].endswith("/"):
            return self._refuse(HTTPStatus.NOT_FOUND, "The address must end with /")
        if self.path in PAGES:
            name, kind = PAGES[self.path]
            return self._send(HTTPStatus.OK, files(__package__).joinpath("web", name).read_bytes(), kind)
        if self.path == "/api/readers":
            return self._send(HTTPStatus.OK, readers.offers())
        if self.path == "/api/jobs":
            return self._send(HTTPStatus.OK, self.jobs.show())
        return self._send_result()

    def _send_result(self):
        """The text of one paper, its files, or the files of all papers that are ready."""
        jobs = self.jobs.jobs.copy()
        if self.path == "/api/zip" and (done := [job["target"] for job in jobs.values() if job["state"] == "done"]):
            return self._send(HTTPStatus.OK, _zipped(done), "application/zip", "papers.zip")
        match = re.fullmatch(r"/api/jobs/([0-9a-f]{16})/(text|zip)", self.path)
        job = jobs.get(match[1]) if match else None
        is_log_of_failure = job and job["state"] == "failed" and "target" in job and match[2] == "zip"
        if not job or (job["state"] != "done" and not is_log_of_failure):
            return self._refuse(HTTPStatus.NOT_FOUND, "Not found")
        if match[2] == "text":
            return self._send(HTTPStatus.OK, job["target"].read_bytes(), "text/plain")
        return self._send(HTTPStatus.OK, _zipped([job["target"]]), "application/zip", "paper2ai.zip")

    def do_POST(self):
        if not self._is_local():
            return self._refuse(HTTPStatus.FORBIDDEN, "Open the whole address shown in the terminal")
        try:
            if match := re.fullmatch(r"/api/jobs/([0-9a-f]{16})/(cancel|again)", self.path):
                return self._change(*match.groups())
            if self.path == "/api/jobs":
                return self._upload()
            if self.path == "/api/try":
                return self._try()
            match = re.fullmatch(r"/api/readers/(\w+)/sign-in", self.path)
            if match and match[1] in readers.APPS:
                self.jobs.sign_in(match[1])
                return self._send(HTTPStatus.OK, {})
        except readers.ReaderError as error:
            return self._refuse(HTTPStatus.BAD_REQUEST, str(error))
        return self._refuse(HTTPStatus.NOT_FOUND, "Not found")

    def _change(self, key, action):
        if key not in self.jobs.jobs:
            return self._refuse(HTTPStatus.NOT_FOUND, "Not found")
        if action == "cancel":
            self.jobs.cancel(key)
        else:
            chosen = dict(zip(("reader", "model"), self._choice())) if "X-Reader" in self.headers else {}
            self.jobs.again(key, self.headers.get("X-Log") == "1", **chosen)
        return self._send(HTTPStatus.OK, {})

    def _choice(self):
        """(reader, model) as chosen on the page. Raises ReaderError for anything that is not on offer."""
        chosen = self.headers.get("X-Reader", "none"), self.headers.get("X-Model", "")
        return *chosen, pick(*chosen)

    def _try(self):
        reader = self._choice()[2]
        if reader is None:
            raise readers.ReaderError("There is no AI to try")
        return self._send(HTTPStatus.OK, trial.run(reader))

    def _upload(self):
        length = self.headers.get("Content-Length", "")
        if not length.isdigit() or not 0 < int(length) <= MAX_UPLOAD:
            return self._refuse(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "The file is empty or larger than 300 MB")
        reader, model, _ = self._choice()
        data = self.rfile.read(int(length))
        if b"%PDF-" not in data[:1024]:
            return self._refuse(HTTPStatus.BAD_REQUEST, "This is not a PDF file")
        try:
            key = self.jobs.add(safe_name(self.headers.get("X-Name", "")), data, reader, model,
                                self.headers.get("X-Figures") != "0", self.headers.get("X-Log") == "1")
        except ValueError as error:
            return self._refuse(HTTPStatus.TOO_MANY_REQUESTS, str(error))
        return self._send(HTTPStatus.CREATED, {"id": key})


def make_server(folder, port):
    """The server, its jobs, and the address of the page."""
    jobs, key = Jobs(folder), secrets.token_urlsafe(16)
    server = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, jobs, key))
    return server, jobs, f"http://127.0.0.1:{server.server_address[1]}/{key}/"


def serve(port):
    with tempfile.TemporaryDirectory(prefix="paper2ai-app-") as folder:
        try:
            server, jobs, address = make_server(folder, port)
        except OSError as error:
            raise OSError(f"Port {port} is in use, perhaps by another `paper2ai app`. Try --port {port + 1}") from error
        for name in ("SIGTERM", "SIGHUP"):                          # so that the uploaded papers are removed then too
            if hasattr(signal, name):                               # Windows has no SIGHUP, a closed terminal
                signal.signal(getattr(signal, name), lambda *_: sys.exit())
        print(f"Open {address} in your browser. Press Ctrl+C here to stop.", flush=True)
        webbrowser.open(address)
        try:
            server.serve_forever()
        finally:
            jobs.stop()
            server.server_close()
