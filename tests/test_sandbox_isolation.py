import pytest

from agent_runtime.sandbox.runner import run_untrusted

pytestmark = pytest.mark.integration


def test_prints_stdout():
    r = run_untrusted("print('hello')")
    assert r.exit_code == 0
    assert "hello" in r.stdout


def test_no_network():
    code = (
        "import urllib.request\n"
        "try:\n"
        "    urllib.request.urlopen('http://example.com', timeout=3)\n"
        "    print('REACHED')\n"
        "except Exception:\n"
        "    print('BLOCKED')\n"
    )
    r = run_untrusted(code)
    assert "BLOCKED" in r.stdout
    assert "REACHED" not in r.stdout


def test_non_root():
    r = run_untrusted("import os; print(os.getuid())")
    assert r.stdout.strip() == "65534"


def test_read_only_root_fs():
    r = run_untrusted("open('/probe', 'w').write('x')")
    assert r.exit_code != 0


def test_timeout_kills():
    r = run_untrusted("while True:\n    pass", timeout_s=3)
    assert r.timed_out is True
