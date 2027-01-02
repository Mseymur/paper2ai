"""A page in your own browser: choose an AI, drop PDFs, and have them saved in a folder of yours. Nothing listens outside this
computer. What was made is listed by `library`, also the next time; the PDFs you dropped are gone when the program stops."""
import hashlib
import io
import json
import os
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

from . import desktop, keys, launcher, library, overview, readers, together, trial
from .apps import stop
from .cli import PAPERS_AT_ONCE, names_for, plain_name, summary
from .convert import convert, files_of, save
from .layout import Layout, model_path
from .log import Log
from .pdf import PdfError

MAX_UPLOAD = 300 * 1024 * 1024
MAX_JOBS = 200
PRIVATE = {"reader", "figures", "cheaper", "cancel", "target", "finished"}      # of a job, not sent to the page
SIDE_BY_SIDE = {"none", *readers.APPS}      # several papers at the same time
HERE = re.compile(r"http://127\.0\.0\.1:\d{2,5}/v1")
SECURITY = {"Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
                                       "img-src 'self' data:; font-src 'self'; base-uri 'none'; form-action 'none'; "
                                       "frame-ancestors 'none'",
            "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"}
KINDS = {"html": "text/html", "js": "text/javascript", "css": "text/css", "woff2": "font/woff2", "webp": "image/webp"}
PARTS = ("page.html", "page.js", "steps.js", "papers.js", "guide.js", "below.js", "page.css", "font-latin.woff2",
         "font-latin-ext.woff2", "example-table.webp", "example-text.webp")
PAGES = {"/": "page.html", **{f"/{name}": name for name in PARTS[1:]}}
LONGEST_BODY = 5000          # of a folder's path or a key
ID = "([0-9a-f]{16})"
ACTIONS = ((f"/api/jobs/{ID}/(cancel|again|forget)", "_change"), ("/api/jobs", "_upload"), ("/api/try", "_try"),
           (r"/api/readers/([\w-]+)/(sign-in|key|forget-key)", "_connect"), (f"/api/papers/{ID}/(show|remove|restore)", "_paper"),
           (f"/api/folders/{ID}/(show|forget|find)", "_folder"), ("/api/place", "_settle"), ("/api/place/choose", "_choose"),
           ("/api/search/(on|off)", "_search"), ("/api/door", "_door"), ("/api/icon", "_icon"), ("/api/quit", "_quit"))


class Jobs:
    """Papers waiting, running and done. `at_once` papers are read at the same time, each in a process of its own, because
    PDFium must stay on one thread; with 1, in this process."""

    def __init__(self, folder, at_once=1):
        self.folder, self.jobs, self.order, self.at_once = Path(folder), {}, [], at_once
        self._download = threading.Lock()
        self.changed = threading.Condition()
        self.signing_in = {}
        for _ in range(at_once):
            threading.Thread(target=self._work, daemon=True).start()

    def add(self, name, data, reader, model, figures=True, **ways):
        key = secrets.token_hex(8)
        with self.changed:
            if len(self.jobs) >= MAX_JOBS:
                raise ValueError("Too many papers; restart the program")
            (self.folder / key).mkdir()
            (self.folder / key / name).write_bytes(data)
            self.jobs[key] = {"id": key, "name": name, "state": "waiting", "percent": 0, "message": "Waiting",
                              "paper": hashlib.sha256(data).hexdigest()[:16], "reader": reader, "model": model,
                              "figures": figures, "log": False, "cheaper": False, **ways,
                              "cancel": threading.Event()}
            self.order.append(key)
            self.changed.notify_all()
        return key

    def show(self):
        with self.changed:
            return [{k: v for k, v in job.copy().items() if k not in PRIVATE}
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
                self.changed.notify_all()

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

    def forget(self, key):
        """Take a run that failed or was stopped off the page."""
        with self.changed:
            if self.jobs[key]["state"] in ("failed", "cancelled"):
                del self.jobs[key]
                self.order = [waiting for waiting in self.order if waiting != key]

    def stop(self):
        """Nothing more is sent to an AI once the program is told to stop."""
        for key in list(self.jobs):
            self.cancel(key)
        for process in self.signing_in.values():
            stop(process)

    def _next(self):
        """The first paper in the line that may begin. A key or a model on this computer gets one paper at a time.
        Those cancelled, or in the line twice, leave it."""
        busy = {job["reader"] for job in self.jobs.values() if job["state"] == "running"}
        self.order = [key for key in dict.fromkeys(self.order) if self.jobs[key]["state"] == "waiting"]
        for key in self.order:
            job = self.jobs[key]
            if job["reader"] in SIDE_BY_SIDE or job["reader"] not in busy:
                job.update(state="running", message="Starting")
                return job
        return None

    def _work(self):
        convert_one = self._in_process() if self.at_once > 1 else self._here()
        while True:
            with self.changed:
                job = self.changed.wait_for(self._next)
            try:
                self._run(job, convert_one)
            except readers.Cancelled:
                _ended(job, "cancelled", "Cancelled")
            except (PdfError, readers.ReaderError) as error:
                _ended(job, "failed", str(error))
            except Exception as error:                    # one bad paper must not stop the others
                _ended(job, "failed", f"Unexpected problem: {type(error).__name__}: {error}")
            with self.changed:                            # one with the same key may begin now
                self.changed.notify_all()

    def _here(self):
        made = []

        def convert_one(paper, cancel, progress):
            if not made:
                made.append(Layout())
            return _converted(made[0], cancel, progress, *paper)
        return convert_one

    def _in_process(self):
        aside = together.Aside(partial(_quiet_layout, self.at_once))

        def convert_one(paper, cancel, progress):
            with self._download:                          # the very first time: once, not in each process
                model_path()
            return aside.run(_converted, paper, cancel, progress)
        return convert_one

    def _run(self, job, convert_one):
        def progress(done, total, message):
            job.update(percent=100 * done // max(total, 1), message=message)

        source = self.folder / job["id"] / job["name"]
        paper = source, {name: job[name] for name in ("reader", "model", "figures", "cheaper", "log")}
        try:
            result, events = convert_one(paper, job["cancel"], progress)
        finally:
            if job["log"]:
                job.update(target=source.parent / "result" / f"{source.stem}.md")
        history = Log(events) if job["log"] else None
        with library.lock:                               # a folder chosen in this moment must not miss the paper
            target, trouble = _saved(result, source, history)
        who = [f"Read by {result.report['reader']}"] if job["reader"] != "none" else []
        job.update(state="done", percent=100, target=target, finished=target,
                   message="\n".join([trouble] * bool(trouble) + who + summary(result.report)))


def _quiet_layout(at_once):
    layout = Layout()
    layout.at_once = max(1, layout.at_once // at_once)
    return layout


def _converted(layout, cancel, progress, source, ways):
    """One paper: its result, and the steps of its log, which is also kept beside it when it fails."""
    reader, history = pick(ways["reader"], ways["model"], cancel), Log() if ways["log"] else None
    first = readers.beside(reader) if reader and ways["cheaper"] else None
    try:
        result = convert(source, reader, layout, progress, cancel, history=history, figures=ways["figures"], first=first)
    finally:
        if history:
            history.save(files_of(source.stem, source.parent / "result"))
    return result, [json.loads(line) for line in history.lines().split("\n") if line] if history else []      # plain facts


def _saved(result, source, history):
    """Save a paper where new ones go, or let it wait in our own folder. Returns its file, and what went wrong with the folder."""
    trouble = ""
    for folder in dict.fromkeys([library.place() or library.unsaved(), library.unsaved()]):
        try:
            folder.mkdir(parents=True, exist_ok=True)
            (name,) = names_for([source], folder)
            target = save(result, folder, name)
            if history:
                history.save(files_of(name, folder))
            if folder == library.unsaved():
                library.hide(folder, name, False)
                return target, trouble
            library.note(folder, [name])
        except OSError as error:
            trouble = f"It could not be saved in {library.label(folder)} ({error.strerror or error}). Choose another folder"
            continue
        try:
            library.list_all(folder)
        except OSError as error:
            trouble = f"The paper is saved, but {overview.NAME} beside it could not be written ({error.strerror or error})"
        return target, trouble
    raise OSError(trouble)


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


def _zipped(folder):
    """The log of a run that failed: it belongs to no saved paper, so the browser gets it as a download."""
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(p for p in folder.rglob("*") if p.is_file()):
            archive.write(path, path.relative_to(folder))
    return data.getvalue()


def _papers():
    """Everything the page shows of the papers made so far."""
    place = library.place()
    return {"place": library.label(place) if place else "", "place_id": library.name_id(place) if place else "",
            "suggested": library.label(library.suggested()), "groups": library.groups(),
            "has_search": library.has_search()}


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

    def _is_first_visit(self):
        """The browser is started with an address that works once and leads to the real one, because other people on this
        computer can see how a program was started."""
        with self.jobs.changed:
            first = self.server.first
            if not first or not secrets.compare_digest(self.path.encode(), f"/{first}/".encode()):
                return False
            self.server.first = ""
        return True

    def _answer(self, act):
        """One request. Whatever goes wrong is said on the page, which would else think that the program has ended."""
        if self.command == "GET" and self._is_first_visit():
            self.send_response(HTTPStatus.SEE_OTHER)
            self.send_header("Location", f"/{self.key}/")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        if not self._is_local():
            return self._refuse(HTTPStatus.FORBIDDEN, "Open the whole address shown in the terminal")
        try:
            return act()
        except readers.ReaderError as error:
            return self._refuse(HTTPStatus.BAD_REQUEST, str(error))
        except desktop.NoWindow as error:
            return self._refuse(HTTPStatus.NOT_IMPLEMENTED, str(error))
        except ConnectionError:                            # the page was closed meanwhile
            return None
        except OSError as error:
            return self._refuse(HTTPStatus.CONFLICT, f"That did not work: {error.strerror or error}")
        except Exception as error:                         # its words are left out: they could hold a key
            return self._refuse(HTTPStatus.INTERNAL_SERVER_ERROR, f"Unexpected problem: {type(error).__name__}")

    def do_GET(self):
        return self._answer(self._look)

    def do_POST(self):
        return self._answer(self._act)

    def _look(self):
        if self.path == "/" and not self.requestline.split()[1].endswith("/"):
            return self._refuse(HTTPStatus.NOT_FOUND, "The address must end with /")
        if self.path in PAGES:
            name = PAGES[self.path]
            kind = KINDS[name.rpartition(".")[2]]
            return self._send(HTTPStatus.OK, files(__package__).joinpath("web", name).read_bytes(), kind)
        if self.path == "/api/papers":
            return self._send(HTTPStatus.OK, _papers())
        if self.path == "/api/readers":
            return self._send(HTTPStatus.OK, readers.offers())
        if self.path == "/api/jobs":
            return self._send(HTTPStatus.OK, self.jobs.show())
        return self._send_result()

    def _send_result(self):
        """The text of one paper, or the log of a run that failed."""
        if match := re.fullmatch(f"/api/papers/{ID}/text", self.path):
            if found := library.paper_of(match[1]):
                return self._send(HTTPStatus.OK, (found[0] / f"{found[1]}.md").read_bytes(), "text/plain")
        elif match := re.fullmatch(f"/api/jobs/{ID}/log", self.path):
            job = self.jobs.jobs.get(match[1])
            if job and job["state"] == "failed" and "target" in job:
                return self._send(HTTPStatus.OK, _zipped(job["target"].parent), "application/zip", "paper2ai-log.zip")
        return self._refuse(HTTPStatus.NOT_FOUND, "Not found")

    def _act(self):
        for path, answer in ACTIONS:
            if match := re.fullmatch(path, self.path):
                return getattr(self, answer)(*match.groups())
        return self._refuse(HTTPStatus.NOT_FOUND, "Not found")

    def _body(self):
        """A short text sent with the request, such as a path or a key."""
        length = self.headers.get("Content-Length", "0")
        if not length.isdigit() or int(length) > LONGEST_BODY:
            return ""
        return self.rfile.read(int(length)).decode("utf-8", "replace").strip()

    def _connect(self, name, action):
        if name not in (readers.APPS if action == "sign-in" else readers.COMPANIES):
            return self._refuse(HTTPStatus.NOT_FOUND, "Not found")
        if action == "sign-in":
            self.jobs.sign_in(name)
        elif action == "forget-key":
            keys.forget(name)
        else:
            key = self._body()
            if not keys.is_plausible(key):
                raise readers.ReaderError("This does not look like a key. Copy it once more, without spaces")
            if not readers.COMPANIES[name].models(key):
                raise readers.ReaderError("The key works, but gives you no model that can read a picture")
            return self._send(HTTPStatus.OK, {"is_kept": keys.keep(name, key)})
        return self._send(HTTPStatus.OK, {})

    def _paper(self, identity, action):
        found = library.paper_of(identity)
        if not found:
            return self._refuse(HTTPStatus.NOT_FOUND, "The files of this paper are not there any more")
        folder, name = found
        if action == "show":
            return self._shown(folder / f"{name}.md")
        library.hide(folder, name, action == "remove")
        return self._send(HTTPStatus.OK, {})

    def _folder(self, identity, action):
        folder = library.folder_of(identity)
        if not folder:
            return self._refuse(HTTPStatus.NOT_FOUND, "Not found")
        if action == "show":
            return self._shown(folder)
        if action == "forget":
            library.forget(folder)
        elif (new := desktop.choose_folder(folder.parent)) and not library.found_again(folder, new):
            return self._refuse(HTTPStatus.CONFLICT, f"There are no papers of paper2ai in {library.label(new)}")
        return self._send(HTTPStatus.OK, {})

    def _shown(self, path):
        if not path.exists() or not desktop.show(path):
            return self._refuse(HTTPStatus.CONFLICT, f"{library.label(path)} could not be opened")
        return self._send(HTTPStatus.OK, {})

    def _choose(self):
        """Ask for a folder with the computer's own window."""
        folder = desktop.choose_folder(library.place())
        return self._send(HTTPStatus.OK, {"path": str(folder or ""), "label": library.label(folder) if folder else ""})

    def _settle(self):
        """New papers go to the folder named, by its path or as one of the list, and what waited goes there now."""
        wanted = self._body()
        folder = library.folder_of(wanted) or (Path(os.path.expanduser(wanted)) if wanted else library.suggested())
        is_of_others = re.match(r"~[^/\\]", wanted)          # Windows makes up a home for anybody
        if is_of_others or not folder.is_absolute() or (folder := Path(os.path.abspath(folder))).is_relative_to(library.home()):
            return self._refuse(HTTPStatus.BAD_REQUEST, "Give the whole path of a folder, such as /Users/you/Documents/Papers")
        return self._send(HTTPStatus.OK, {"moved": library.settle(folder), "label": library.label(folder)})

    def _search(self, state):
        library.set_search(state == "on")
        return self._send(HTTPStatus.OK, {})

    def _door(self):
        """A new address that works once, for a second double-click on the icon."""
        with self.jobs.changed:
            self.server.first = secrets.token_urlsafe(16)
            return self._send(HTTPStatus.OK, {"first": self.server.first})

    def _icon(self):
        icon = launcher.make_icon(on_desktop=True)[-1]
        desktop.show(icon.parent)
        return self._send(HTTPStatus.OK, {"label": library.label(icon)})

    def _quit(self):
        self._send(HTTPStatus.OK, {})
        threading.Thread(target=self.server.shutdown, daemon=True).start()      # it waits for this answer, so not from here

    def _change(self, key, action):
        if key not in self.jobs.jobs:
            return self._refuse(HTTPStatus.NOT_FOUND, "Not found")
        if action == "cancel":
            self.jobs.cancel(key)
        elif action == "forget":
            self.jobs.forget(key)
        else:
            chosen = {**dict(zip(("reader", "model"), self._choice())), **self._ways()} if "X-Reader" in self.headers else {}
            self.jobs.again(key, self.headers.get("X-Log") == "1", **chosen)
        return self._send(HTTPStatus.OK, {})

    def _choice(self):
        """(reader, model) as chosen on the page. Raises ReaderError for anything that is not on offer."""
        chosen = self.headers.get("X-Reader", "none"), self.headers.get("X-Model", "")
        return *chosen, pick(*chosen)

    def _ways(self):
        """How to read, as far as the page says it."""
        return {way: self.headers[name] == "1" for way, name in (("figures", "X-Figures"), ("cheaper", "X-Cheaper"))
                if name in self.headers}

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
                                log=self.headers.get("X-Log") == "1", **self._ways())
        except ValueError as error:
            return self._refuse(HTTPStatus.TOO_MANY_REQUESTS, str(error))
        return self._send(HTTPStatus.CREATED, {"id": key})


class _Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"                 # there it would let two programs share one port, and one be never heard


def make_server(folder, port, at_once=1):
    """The server, its jobs, and the address of the page."""
    jobs, key = Jobs(folder, at_once), secrets.token_urlsafe(16)
    server = _Server(("127.0.0.1", port), partial(Handler, jobs, key))
    server.first = secrets.token_urlsafe(16)
    return server, jobs, f"http://127.0.0.1:{server.server_address[1]}/{key}/"


def serve(port):
    if launcher.reopen():
        print("paper2ai is open already; its page is in your browser.")
        return
    with tempfile.TemporaryDirectory(prefix="paper2ai-app-") as folder:
        try:
            server, jobs, address = make_server(folder, port, PAPERS_AT_ONCE)
        except OSError as error:
            if launcher.BY_ICON not in os.environ:
                raise OSError(f"Port {port} is in use, perhaps by another `paper2ai app`. Try --port {port + 1}") from error
            server, jobs, address = make_server(folder, 0, PAPERS_AT_ONCE)       # nobody is there to choose another one
        launcher.remember(server.server_address[1], address.split("/")[3])
        library.tidy()
        library.settle_first()
        for name in ("SIGTERM", "SIGHUP"):                          # so that the uploaded papers are removed then too
            if hasattr(signal, name):                               # Windows has no SIGHUP, a closed terminal
                signal.signal(getattr(signal, name), lambda *_: sys.exit())
        print(f"Open {address} in your browser. Press Ctrl+C here to stop.", flush=True)
        webbrowser.open(f"http://127.0.0.1:{server.server_address[1]}/{server.first}/")
        try:
            server.serve_forever()
        finally:
            launcher.forget()
            jobs.stop()
            server.server_close()
