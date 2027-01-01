"""Execution sandbox. Mock mode never runs generated code on the host."""

import ast
import ctypes
import json
import os
import resource
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager

MAX_OUTPUT = 64 * 1024 * 1024
MARK = "FACTORY_RUN_MARK"

# The tests and a one-time word arrive on stdin, before any generated code loads.
# So the code can't swap the test files or print its own "passed" line.
_TEST_RUNNER = r"""
import json, os, sys, types, unittest
given = json.load(sys.stdin)
sys.path.append(os.getcwd())
parts = (unittest.TestCase, unittest.TestResult, unittest.TestSuite,
         unittest.TextTestResult, unittest.TextTestRunner)
before = [dict(vars(c)) for c in parts]
def untouched():
    return all(dict(vars(c)) == old for c, old in zip(parts, before))
compiled = [(n, compile(src, n, "exec")) for n, src in sorted(given["tests"].items())]
suite = unittest.TestSuite()
for name, code in compiled:
    module = types.ModuleType(name[:-3])
    sys.modules[name[:-3]] = module
    exec(code, module.__dict__)
    suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
clean = untouched()
result = unittest.TextTestRunner(stream=sys.stderr, verbosity=1).run(suite)
clean = clean and untouched()
if not clean:
    print("the code changed the test tools", file=sys.stderr)
left_out = len(result.skipped) + len(result.expectedFailures)
if left_out:
    print("tests were skipped or expected to fail", file=sys.stderr)
ok = clean and not left_out and result.testsRun > 0 and result.wasSuccessful()
print("\n" + given["word"] + json.dumps({"tests_run": result.testsRun, "ok": ok}), flush=True)
sys.exit(0 if ok else 1)
"""


def _tests_problem(tests: dict) -> str:
    """Every test has to check something. A test that can't fail proves nothing."""
    found = 0
    for name, text in tests.items():
        try:
            tree = ast.parse(text, name)
        except (SyntaxError, ValueError) as exc:
            return "test file can't be read: %s" % exc
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) or not node.name.startswith("test"):
                continue
            found += 1
            checks = []
            for part in ast.walk(node):
                if isinstance(part, ast.Assert):
                    checks.append([part.test])
                elif (isinstance(part, ast.Call) and isinstance(part.func, ast.Attribute)
                      and part.func.attr.startswith("assert")):
                    checks.append([*part.args, *(k.value for k in part.keywords)])
            if not any(isinstance(x, (ast.Name, ast.Call)) for c in checks for arg in c for x in ast.walk(arg)):
                return "%s checks nothing" % node.name
    return "" if found else "no tests in the test files"


@contextmanager
def _workdir():
    """An empty folder. Behind the lock another user may leave files we can't delete; that must not stop the job."""
    path = tempfile.mkdtemp(prefix="factory-")
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def _libc():
    try:
        return ctypes.CDLL(None, use_errno=True)
    except OSError:
        return None


def _is_plain_filename(name: str) -> bool:
    if not isinstance(name, str) or not name:
        return False
    if "/" in name or "\\" in name or "\x00" in name:
        return False
    if name in (".", "..") or ".." in name:
        return False
    return True


class Sandbox:
    def __init__(
        self,
        allow_host_exec: bool,
        max_seconds: int,
        max_memory_mb: int,
        command_prefix=None,
    ):
        self._allowed = allow_host_exec
        self._seconds = max_seconds
        self._memory_mb = max_memory_mb
        self._command_prefix = list(command_prefix) if command_prefix else []

    def _clean_env(self, workdir: str, mark: str) -> dict:
        return {
            "PATH": "/usr/bin:/bin",
            "HOME": workdir,
            "TMPDIR": workdir,
            "LANG": "C.UTF-8",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONNOUSERSITE": "1",
            MARK: mark,
        }

    @staticmethod
    def _stop_leftovers(mark: str) -> None:
        """Stop every program the run started, also those that left its group."""
        needle = (MARK + "=" + mark).encode()
        for _ in range(20):
            found = False
            for pid in filter(str.isdigit, os.listdir("/proc") if os.path.isdir("/proc") else ()):
                try:
                    with open("/proc/%s/environ" % pid, "rb") as handle:
                        if needle not in handle.read().split(b"\0"):
                            continue
                    os.kill(int(pid), signal.SIGKILL)
                    found = True
                except OSError:
                    continue
            if not found:
                return
            time.sleep(0.02)

    def _run_subprocess(self, cmd: list, workdir: str, stdin_text: str = "") -> tuple:
        libc = _libc()
        if libc is not None:
            libc.prctl(4, 0, 0, 0, 0)  # code under the same user can't read our keys through /proc
        mark = secrets.token_hex(16)
        env = self._clean_env(workdir, mark)
        wait = self._seconds
        if self._command_prefix:
            # The lock runs as another user: it stops the run itself, and needs the settings handed over.
            os.chmod(workdir, 0o777)
            lock = [part.replace("{seconds}", str(self._seconds)) for part in self._command_prefix]
            # sudo puts the limits back to normal, so they are set again inside the lock.
            lock += ["prlimit", "--as=%d" % (self._memory_mb * 1024 * 1024), "--cpu=%d" % self._seconds,
                     "--fsize=%d" % MAX_OUTPUT, "--nproc=64", "--core=0"]
            cmd = lock + ["env", "-i"] + ["%s=%s" % item for item in env.items()] + cmd
            wait += 5
        # Files, not pipes: a leftover program can't keep us waiting, and size is limited.
        with tempfile.TemporaryFile() as given, tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            given.write(stdin_text.encode("utf-8"))
            given.seek(0)
            proc = subprocess.Popen(
                cmd,
                cwd=workdir,
                env=env,
                stdin=given,
                stdout=out,
                stderr=err,
                start_new_session=True,
                preexec_fn=lambda: self._limits(libc),
            )
            timed_out = False
            try:
                proc.wait(timeout=wait)
            except subprocess.TimeoutExpired:
                timed_out = True
            finally:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except OSError:
                    pass
                self._stop_leftovers(mark)
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    timed_out = True
            if timed_out or (self._command_prefix and proc.returncode in (137, -9)):
                return -1, "", "sandbox timeout", True
            texts = []
            for stream in (out, err):
                size = stream.seek(0, os.SEEK_END)
                stream.seek(max(0, size - 65536))
                texts.append(stream.read().decode("utf-8", "replace"))
            return proc.returncode, texts[0], texts[1], False

    def run_checks(self, code: str) -> dict:
        """Deterministic proof checks. In mock mode, checks are static and
        cheap; with allow_host_exec the code runs under resource limits.
        """
        if not self._allowed:
            ok = (
                "def solved" in code
                and "return" in code
                and "raise" not in code
            )
            error = ""
            if not ok:
                raise_line = next(
                    (
                        line.strip()
                        for line in code.splitlines()
                        if "raise " in line
                    ),
                    "",
                )
                error = (
                    "static check: " + raise_line
                    if raise_line
                    else "static check: code raises or incomplete"
                )
            return {
                "ok": ok,
                "error": error,
            }

        with _workdir() as workdir:
            rc, _out, err, timed_out = self._run_subprocess(
                [
                    sys.executable,
                    "-I", "-B",
                    "-c",
                    code + "\nassert solved() is not None",
                ],
                workdir,
            )
            if timed_out:
                return {"ok": False, "error": "sandbox timeout"}
            ok = rc == 0
            return {
                "ok": ok,
                "error": err.strip()[-400:] if not ok else "",
            }

    def run_project(self, files: dict, tests: dict) -> dict:
        """Run real unittest tests against generated project files in an empty
        temporary folder with a clean environment and resource limits.
        Zero tests run is always not ok.
        """
        if not self._allowed:
            return {
                "ok": False,
                "error": "host execution disabled",
                "tests_run": 0,
            }
        if not isinstance(files, dict) or not isinstance(tests, dict) or not tests:
            return {
                "ok": False,
                "error": "no tests provided",
                "tests_run": 0,
            }

        def refuse(reason):
            return {"ok": False, "error": reason, "tests_run": 0}

        for name, content in list(files.items()) + list(tests.items()):
            if not _is_plain_filename(name) or not isinstance(content, str):
                return refuse(f"invalid filename or content: {name!r}")
        if not files:
            return refuse("no files to test")
        for name in tests:
            if not (name.startswith("test_") and name.endswith(".py") and name[:-3].isidentifier()):
                return refuse(f"not a test file name: {name!r}")
        for name in files:
            if name in tests or (name.startswith("test_") and name.endswith(".py")):
                return refuse(f"the code may not bring its own tests: {name!r}")
            if name.endswith(".py") and name[:-3] in sys.stdlib_module_names:
                return refuse(f"name belongs to Python itself: {name!r}")
        problem = _tests_problem(tests)
        if problem:
            return refuse(problem)

        # With nothing built, the tests must fail. If they pass, they prove nothing.
        empty = self._run_tests({}, tests)
        if empty["ok"]:
            return refuse("the tests pass with nothing built, so they prove nothing")
        if empty["error"] == "sandbox timeout":
            return refuse("sandbox timeout")
        return self._run_tests(files, tests)

    def _run_tests(self, files: dict, tests: dict) -> dict:
        with _workdir() as workdir:
            for name, content in files.items():
                with open(os.path.join(workdir, name), "w", encoding="utf-8") as handle:
                    handle.write(content)
            word = "FACTORY_" + secrets.token_hex(16) + ":"
            rc, out, err, timed_out = self._run_subprocess(
                [sys.executable, "-I", "-B", "-c", _TEST_RUNNER],
                workdir,
                json.dumps({"word": word, "tests": tests}),
            )
            if timed_out:
                return {
                    "ok": False,
                    "error": "sandbox timeout",
                    "tests_run": 0,
                }

            tests_run = 0
            summary_ok = False
            for line in reversed(out.splitlines()):
                if line.startswith(word):
                    try:
                        data = json.loads(line[len(word):])
                        tests_run = int(data.get("tests_run", 0))
                        summary_ok = bool(data.get("ok", False))
                    except (ValueError, TypeError):
                        pass
                    break

            if tests_run < 1:
                return {
                    "ok": False,
                    "error": (err.strip() or "zero tests run")[-400:],
                    "tests_run": 0,
                }

            ok = rc == 0 and summary_ok and tests_run > 0
            return {
                "ok": ok,
                "error": err.strip()[-400:] if not ok else "",
                "tests_run": tests_run,
            }

    def _limits(self, libc=None):
        # Child process only.
        memory_limit = self._memory_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (memory_limit, memory_limit))
        resource.setrlimit(resource.RLIMIT_CPU, (self._seconds, self._seconds))
        resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_OUTPUT, MAX_OUTPUT))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        if libc is not None and not self._command_prefix:
            libc.prctl(38, 1, 0, 0, 0)  # no sudo. A command prefix has to do this itself
