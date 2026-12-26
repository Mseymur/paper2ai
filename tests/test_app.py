import http.client
import io
import json
import threading
import time
import zipfile

import pytest
from conftest import FakeLayout, pdf_bytes, put

from paper2ai import app, readers

OURS = {"X-Paper2AI": "1", "X-Reader": "none"}


@pytest.fixture
def ask(tmp_path, monkeypatch):
    monkeypatch.setattr(readers, "offers", lambda: [{"id": "agy", "state": "signed out"}])
    monkeypatch.setattr(app, "Layout", lambda: FakeLayout(*[[("text", (0, 0, 600, 700))]] * 9))
    server, _, address = app.make_server(tmp_path, 0)
    key = address.split("/")[3]
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def send(method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
        connection.request(method, f"/{key}{path}", body, headers or {})
        reply = connection.getresponse()
        data = reply.read()
        connection.close()
        return reply.status, data, reply.headers
    yield send
    server.shutdown()
    server.server_close()


def finished(ask, key):
    for _ in range(200):
        job = next(j for j in json.loads(ask("GET", "/api/jobs")[1]) if j["id"] == key)
        if job["state"] not in ("waiting", "running"):
            return job
        time.sleep(0.02)
    raise AssertionError("the job did not finish")


def test_a_paper_is_converted_and_can_be_fetched(ask):
    paper = pdf_bytes(put("Hello.", 50, 100))
    status, data, _ = ask("POST", "/api/jobs", paper, {**OURS, "X-Name": "..%2FMy%20paper.pdf"})
    key = json.loads(data)["id"]
    job = finished(ask, key)
    assert status == 201 and job["state"] == "done" and job["name"] == "_My paper.pdf"
    assert b"Hello." in ask("GET", f"/api/jobs/{key}/text")[1]
    names = zipfile.ZipFile(io.BytesIO(ask("GET", f"/api/jobs/{key}/zip")[1])).namelist()
    assert "_My paper.md" in names and "files/_My paper/report.json" in names


def test_all_papers_can_be_saved_in_one_folder_that_an_ai_can_use(ask):
    assert ask("GET", "/api/zip")[0] == 404
    for word in ("One.", "Two."):
        finished(ask, json.loads(ask("POST", "/api/jobs", pdf_bytes(put(word, 50, 100)), {**OURS, "X-Name": "paper.pdf"})[1])["id"])
    archive = zipfile.ZipFile(io.BytesIO(ask("GET", "/api/zip")[1]))
    assert {"00-START-HERE.md", "paper.md", "paper (2).md", "files/paper (2)/report.json"} <= set(archive.namelist())
    assert b"| paper (2).md |" in archive.read("00-START-HERE.md") and b"Two." in archive.read("paper (2).md")


def test_one_name_written_in_two_ways_gives_two_papers():
    assert app.safe_name("Mu%CC%88ller.pdf") == app.safe_name("M%C3%BCller.pdf") == "Müller.pdf"


def test_a_broken_paper_fails_alone(ask):
    key = json.loads(ask("POST", "/api/jobs", b"%PDF-1.7 broken", OURS)[1])["id"]
    assert finished(ask, key)["state"] == "failed" and ask("GET", f"/api/jobs/{key}/text")[0] == 404
    key = json.loads(ask("POST", "/api/jobs", pdf_bytes(put("Fine.", 50, 100)), OURS)[1])["id"]
    assert finished(ask, key)["state"] == "done"


def test_the_page_is_served_with_strict_rules(ask):
    for path in ("/", "/page.js", "/papers.js", "/page.css", "/api/readers"):
        status, data, headers = ask("GET", path)
        assert status == 200 and data and "default-src 'none'" in headers["Content-Security-Policy"]


@pytest.mark.parametrize(("method", "path", "body", "headers", "status"), [
    ("GET", "/api/jobs", None, {"Host": "evil.example"}, 403),                     # another site's name pointing here
    ("POST", "/api/jobs", b"%PDF-", {"X-Reader": "none"}, 403),                    # a form on another site
    ("POST", "/api/jobs", b"hello", OURS, 400), ("POST", "/api/jobs", b"", OURS, 413),
    ("POST", "/api/jobs", b"%PDF-", {**OURS, "X-Reader": "sh"}, 400),
    ("POST", "/api/jobs", b"%PDF-", {**OURS, "X-Reader": "http://evil.example/v1", "X-Model": "m"}, 400),
    ("POST", "/api/jobs", b"%PDF-", {**OURS, "X-Reader": "claude", "X-Model": "--x"}, 400),
    ("POST", "/api/try", b"", OURS, 400), ("POST", "/api/readers/sh/sign-in", b"", OURS, 404),
    ("POST", "/api/readers/agy/sign-in", b"", {}, 403), ("POST", "/api/other", b"", OURS, 404),
    ("POST", "/api/jobs/0123456789abcdef/cancel", b"", OURS, 404), ("GET", "/../cli.py", None, {}, 404)])
def test_everything_else_is_refused(ask, method, path, body, headers, status):
    assert ask(method, path, body, headers)[0] == status


def test_a_waiting_paper_can_be_cancelled(tmp_path, monkeypatch):
    monkeypatch.setattr(app.threading.Thread, "start", lambda self: None)
    jobs = app.Jobs(tmp_path)
    key = jobs.add("a.pdf", b"x", "none", "", True)
    jobs.cancel(key)
    assert jobs.show()[0]["state"] == "cancelled"


def test_a_program_without_the_address_gets_nothing(tmp_path):
    server, _, address = app.make_server(tmp_path, 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    for path in ("/", "/api/jobs", "/wrong/api/jobs"):
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
        connection.request("GET", path)
        assert connection.getresponse().status == 403
        connection.close()
    server.shutdown()
    server.server_close()


def test_stopping_the_program_cancels_every_paper(tmp_path, monkeypatch):
    monkeypatch.setattr(app.threading.Thread, "start", lambda self: None)
    jobs = app.Jobs(tmp_path)
    jobs.add("a.pdf", b"x", "none", "", True)
    jobs.stop()
    assert all(job["cancel"].is_set() for job in jobs.jobs.values())


def test_signing_in_starts_the_app_once(ask, monkeypatch):
    started = []

    class Waiting:
        def poll(self):
            return None

    monkeypatch.setattr(readers.APPS["agy"], "sign_in", classmethod(lambda cls: started.append(cls.program) or Waiting()))
    for _ in range(2):
        assert ask("POST", "/api/readers/agy/sign-in", b"", OURS)[0] == 200
    assert started == ["agy"]


def test_a_paper_that_failed_can_be_tried_again(ask, monkeypatch):
    real, tries = app.convert, []

    def convert(*arguments, **options):
        tries.append(1)
        if len(tries) == 1:
            raise readers.ReaderError("The usage limit is reached", stop=True)
        return real(*arguments, **options)

    monkeypatch.setattr(app, "convert", convert)
    key = json.loads(ask("POST", "/api/jobs", pdf_bytes(put("Hello.", 50, 100)), {**OURS, "X-Log": "1"})[1])["id"]
    assert finished(ask, key)["message"] == "The usage limit is reached"
    assert zipfile.ZipFile(io.BytesIO(ask("GET", f"/api/jobs/{key}/zip")[1])).namelist() == ["files/paper/log.jsonl", "files/paper/log.md"]
    assert ask("POST", f"/api/jobs/{key}/again", b"", {**OURS, "X-Reader": "sh"})[0] == 400
    assert ask("POST", f"/api/jobs/{key}/again", b"", OURS)[0] == 200 and finished(ask, key)["state"] == "done"


def test_a_finished_paper_can_be_run_again_with_a_log(ask):
    key = json.loads(ask("POST", "/api/jobs", pdf_bytes(put("Hello.", 50, 100)), OURS)[1])["id"]
    finished(ask, key)
    ask("POST", f"/api/jobs/{key}/again", b"", {"X-Paper2AI": "1", "X-Log": "1"})
    assert finished(ask, key)["log"]
    assert "files/paper/log.md" in zipfile.ZipFile(io.BytesIO(ask("GET", f"/api/jobs/{key}/zip")[1])).namelist()


def test_a_model_is_tried_on_a_test_table(ask, monkeypatch):
    monkeypatch.setattr(app.trial, "run", lambda reader: {"state": "good", "message": reader.model})
    reply = ask("POST", "/api/try", b"", {**OURS, "X-Reader": "claude", "X-Model": "opus:low"})
    assert json.loads(reply[1]) == {"state": "good", "message": "opus:low"}
    here = app.pick("http://127.0.0.1:11434/v1", "qwen3-vl:8b")
    assert here.is_here and here.model == "qwen3-vl:8b"
