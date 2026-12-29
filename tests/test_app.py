import http.client
import io
import json
import threading
import time
import zipfile

import pytest
from conftest import FakeLayout, pdf_bytes, put

from paper2ai import app, keys, library, readers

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


def add(ask, text="Hello.", name="paper.pdf", **headers):
    """Convert one page with this text; returns the finished job."""
    status, data, _ = ask("POST", "/api/jobs", pdf_bytes(put(text, 50, 100)), {**OURS, "X-Name": name, **headers})
    assert status == 201
    return finished(ask, json.loads(data)["id"])


def papers(ask):
    """{folder: [paper]} as the page sees them; "" are those without a folder."""
    return {group["name"]: group["papers"] for group in json.loads(ask("GET", "/api/papers")[1])["groups"]}


def post(ask, path, body=b"", headers=None):
    status, data, _ = ask("POST", path, body, headers or OURS)
    return status, json.loads(data)


def test_a_paper_waits_until_a_folder_is_chosen(ask, tmp_path):
    job = add(ask, name="..%2FMy%20paper.pdf")
    assert job["state"] == "done" and job["name"] == "_My paper.pdf"
    (paper,) = papers(ask)[""]
    assert paper["name"] == "_My paper" and paper["sha"] == job["paper"]
    assert b"Hello." in ask("GET", f"/api/papers/{paper['id']}/text")[1]
    folder = tmp_path / "Thesis"
    assert post(ask, "/api/place", str(folder).encode()) == (200, {"moved": 1, "label": library.label(folder)})
    assert (folder / "_My paper.md").exists() and (folder / "files/_My paper/report.json").exists()
    assert list(papers(ask)) == ["Thesis"]


def test_later_papers_go_to_the_folder_by_themselves(ask, tmp_path):
    post(ask, "/api/place", str(tmp_path / "Thesis").encode())
    add(ask, "One."), add(ask, "Two."), add(ask, "Two.")
    found = tmp_path / "Thesis"
    assert sorted(p.name for p in found.glob("*.md")) == ["00-START-HERE.md", "AGENTS.md", "CLAUDE.md", "paper (2).md", "paper.md"]
    assert "| paper (2).md |" in (found / "00-START-HERE.md").read_text() and "Two." in (found / "paper (2).md").read_text()
    assert len(papers(ask)["Thesis"]) == 2


def test_a_folder_that_refuses_does_not_lose_the_paper(ask, tmp_path, monkeypatch):
    folder = tmp_path / "Thesis"
    post(ask, "/api/place", str(folder).encode())
    real = app.save
    monkeypatch.setattr(app, "save", lambda result, to, name: real(result, to, name) if to != folder else (_ for _ in ()).throw(
        PermissionError(13, "Permission denied")))
    job = add(ask)
    assert job["state"] == "done" and "could not be saved in" in job["message"] and "Permission denied" in job["message"]
    assert len(papers(ask)[""]) == 1


def test_a_folder_that_was_moved_is_said_and_found(ask, tmp_path, monkeypatch):
    post(ask, "/api/place", str(tmp_path / "Old").encode())
    add(ask)
    (tmp_path / "Old").rename(tmp_path / "New")
    (group,) = json.loads(ask("GET", "/api/papers")[1])["groups"]
    assert group["is_lost"] and group["name"] == "Old"
    monkeypatch.setattr(app.desktop, "choose_folder", lambda start: tmp_path / "New")
    assert post(ask, f"/api/folders/{group['id']}/find")[0] == 200
    assert len(papers(ask)["New"]) == 1
    group = json.loads(ask("GET", "/api/papers")[1])["groups"][0]
    assert post(ask, f"/api/folders/{group['id']}/forget")[0] == 200
    assert papers(ask) == {} and (tmp_path / "New/paper.md").exists()


def test_a_paper_is_shown_and_taken_off_the_page(ask, tmp_path, monkeypatch):
    shown = []
    monkeypatch.setattr(app.desktop, "show", lambda path: shown.append(path) or True)
    post(ask, "/api/place", str(tmp_path / "Thesis").encode())
    add(ask)
    (group,) = json.loads(ask("GET", "/api/papers")[1])["groups"]
    paper = group["papers"][0]["id"]
    assert post(ask, f"/api/papers/{paper}/show")[0] == 200 and post(ask, f"/api/folders/{group['id']}/show")[0] == 200
    assert shown == [tmp_path / "Thesis/paper.md", tmp_path / "Thesis"]
    assert post(ask, f"/api/papers/{paper}/remove")[0] == 200 and papers(ask) == {}
    assert (tmp_path / "Thesis/paper.md").exists()
    assert post(ask, f"/api/papers/{paper}/restore")[0] == 200 and len(papers(ask)["Thesis"]) == 1
    (tmp_path / "Thesis/paper.md").unlink()
    assert post(ask, f"/api/papers/{paper}/show")[0] == 404


def test_the_window_of_the_computer_chooses_the_folder(ask, tmp_path, monkeypatch):
    monkeypatch.setattr(app.desktop, "choose_folder", lambda start: tmp_path)
    assert post(ask, "/api/place/choose") == (200, {"path": str(tmp_path), "label": library.label(tmp_path)})
    monkeypatch.setattr(app.desktop, "choose_folder", lambda start: None)
    assert post(ask, "/api/place/choose") == (200, {"path": "", "label": ""})

    def missing(start):
        raise app.desktop.NoWindow("none here")
    monkeypatch.setattr(app.desktop, "choose_folder", missing)
    assert post(ask, "/api/place/choose") == (501, {"error": "none here"})
    monkeypatch.setattr(library, "suggested", lambda: tmp_path / "paper2ai")
    assert post(ask, "/api/place")[0] == 200 and library.place() == tmp_path / "paper2ai"
    assert post(ask, "/api/place", b"Documents/here")[0] == 400
    assert post(ask, "/api/place", str(library.unsaved()).encode())[0] == 400


def test_a_key_is_tried_before_it_is_kept(ask, monkeypatch):
    def models(key=""):
        if key != "right":
            raise readers.ReaderError("Google did not accept this key", stop=True)
        return [("gemini-helium:low", "Gemini Helium, low effort")]
    monkeypatch.setattr(readers.COMPANIES["google-key"], "models", models)
    assert post(ask, "/api/readers/google-key/key", b"wrong") == (400, {"error": "Google did not accept this key"})
    assert keys.get("google-key") == ""
    assert post(ask, "/api/readers/google-key/key", b" right\n") == (200, {"is_kept": True}) and keys.get("google-key") == "right"
    assert post(ask, "/api/readers/google-key/key", b"two words")[0] == 400 and keys.get("google-key") == "right"
    assert post(ask, "/api/readers/google-key/forget-key")[0] == 200 and keys.get("google-key") == ""
    assert post(ask, "/api/readers/claude/key", b"right")[0] == 404 and post(ask, "/api/readers/google-key/sign-in")[0] == 404


def test_one_name_written_in_two_ways_gives_two_papers():
    assert app.safe_name("Mu%CC%88ller.pdf") == app.safe_name("M%C3%BCller.pdf") == "Müller.pdf"


def test_a_broken_paper_fails_alone(ask):
    key = json.loads(ask("POST", "/api/jobs", b"%PDF-1.7 broken", OURS)[1])["id"]
    assert finished(ask, key)["state"] == "failed" and papers(ask) == {}
    assert add(ask, "Fine.")["state"] == "done"


def test_the_page_is_served_with_strict_rules(ask):
    for path in (*app.PAGES, "/api/readers", "/api/papers"):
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
    assert zipfile.ZipFile(io.BytesIO(ask("GET", f"/api/jobs/{key}/log")[1])).namelist() == ["files/paper/log.jsonl", "files/paper/log.md"]
    assert ask("POST", f"/api/jobs/{key}/again", b"", {**OURS, "X-Reader": "sh"})[0] == 400
    assert ask("POST", f"/api/jobs/{key}/again", b"", OURS)[0] == 200 and finished(ask, key)["state"] == "done"


def test_a_finished_paper_can_be_run_again_with_a_log(ask, tmp_path):
    post(ask, "/api/place", str(tmp_path / "Thesis").encode())
    key = add(ask)["id"]
    ask("POST", f"/api/jobs/{key}/again", b"", {"X-Paper2AI": "1", "X-Log": "1"})
    assert finished(ask, key)["log"]
    assert (tmp_path / "Thesis/files/paper/log.md").exists() and len(papers(ask)["Thesis"]) == 1


def test_a_model_is_tried_on_a_test_table(ask, monkeypatch):
    monkeypatch.setattr(app.trial, "run", lambda reader: {"state": "good", "message": reader.model})
    reply = ask("POST", "/api/try", b"", {**OURS, "X-Reader": "claude", "X-Model": "opus:low"})
    assert json.loads(reply[1]) == {"state": "good", "message": "opus:low"}
    here = app.pick("http://127.0.0.1:11434/v1", "qwen3-vl:8b")
    assert here.is_here and here.model == "qwen3-vl:8b"


def test_a_problem_with_the_list_is_said_and_does_not_end_the_connection(ask, monkeypatch):
    def broken():
        raise RuntimeError("the key store is locked")
    monkeypatch.setattr(readers, "offers", broken)
    status, data, _ = ask("GET", "/api/readers")
    assert status == 500 and "RuntimeError" in json.loads(data)["error"]


def test_the_home_of_an_unknown_person_is_no_folder(ask):
    assert post(ask, "/api/place", b"~nobody-of-this-name/papers")[0] == 400
    assert post(ask, "/api/place", f"{library.home()}/x/../unsaved".encode())[0] == 400
    assert post(ask, "/api/place", f"{library.home().parent}/x/../home/unsaved".encode())[0] == 400


def test_a_paper_is_saved_once_when_only_the_list_beside_it_fails(ask, tmp_path, monkeypatch):
    library.settle(tmp_path / "Thesis")

    def refuse(folder):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr(app.overview, "write", refuse)
    job = add(ask)
    assert job["state"] == "done" and "00-START-HERE.md" in job["message"]
    assert list(papers(ask)) == ["Thesis"]


def test_the_wrong_folder_is_refused_when_one_was_moved(ask, tmp_path, monkeypatch):
    library.note(tmp_path / "Old")
    (tmp_path / "Wrong").mkdir()
    monkeypatch.setattr(app.desktop, "choose_folder", lambda start: tmp_path / "Wrong")
    (group,) = json.loads(ask("GET", "/api/papers")[1])["groups"]
    status, answer = post(ask, f"/api/folders/{group['id']}/find")
    assert status == 409 and "Wrong" in answer["error"]


def test_the_address_the_browser_is_started_with_works_once(tmp_path):
    server, _, address = app.make_server(tmp_path, 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        assert server.first not in address
        seen = []
        for _ in range(2):
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            connection.request("GET", f"/{server.first or 'used'}/")
            reply = connection.getresponse()
            seen.append((reply.status, reply.headers.get("Location")))
            connection.close()
        assert seen == [(303, "/" + address.split("/", 3)[3]), (403, None)]
    finally:
        server.shutdown()
        server.server_close()


def test_a_start_that_fails_throws_nothing_away(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "tidy", lambda: pytest.fail("tidied"))
    server, *_ = app.make_server(tmp_path, 0)
    with pytest.raises(OSError, match="in use"):
        app.serve(server.server_port)
    server.server_close()


def test_trying_again_takes_the_choices_made_since(ask, monkeypatch):
    used = []

    def convert(*_, **ways):
        used.append(ways["figures"])
        raise readers.ReaderError("no")
    monkeypatch.setattr(app, "convert", convert)
    key = add(ask)["id"]
    ask("POST", f"/api/jobs/{key}/again", b"", {**OURS, "X-Figures": "0"})
    finished(ask, key)
    assert used == [True, False]
