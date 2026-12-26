"""Compare stable cases from unpacked archives on native runners."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


def collect(project, stage):
    results = []

    def run(program, want, *words, data=b""):
        p = subprocess.run([stage / program, *words], input=data, capture_output=True, timeout=20)
        if p.returncode != want:
            raise SystemExit(f"{program} {words}: expected {want}, got {p.returncode}, {p.stderr[:200]}")
        results.append([p.returncode, p.stdout.hex(), p.stderr.hex()])

    if project == "claimloss":
        run("claimloss", 0, "--version")
        run("claimloss", 2, "--inventory", stage / "monitoring.json", "namespace", "monitoring")
        run("kubectl-claimloss", 2, "--inventory", stage / "monitoring.json", "namespace", "monitoring")
        Path("duplicate").write_bytes(b'{"x":1,"x":2}')
        run("claimloss", 3, "--inventory", "duplicate", "namespace", "monitoring")
        run("claimloss-core", 64, b"\xff")
        run("claimloss-core", 64)
    elif project == "keepmounts":
        run("keepmounts", 0, "--demo")
        if not (stage / "locations").exists():
            with zipfile.ZipFile(stage / project) as app:
                (stage / "locations").write_bytes(app.read("locations"))
            (stage / "locations").chmod(0o755)
        run("locations", 0, "metadata", data=b'{"x":[42,true,null]}')
        run("locations", 2, "metadata", data=b'{"x":1,"x":2}')
        run("locations", 2, b"\xff", data=b'null')
        for depth in (128, 129):
            run("locations", 0 if depth == 128 else 2, "metadata", data=b"["*depth+b"0"+b"]"*depth)
        rows = [[[], ["x", "y"]]]
        for after in (rows, [[[], ["x", "z"]]]):
            raw = json.dumps(dict(roots=[[[], []]]*256, before=rows, after=after)).encode()
            run("locations", int(after != rows), "trees", data=raw)
    elif project == "runewarn":
        run(project, 0, "--version")
        Path("plain").write_bytes(b"clean\n")
        Path("mark").write_bytes("a\u200bb\n".encode())
        Path("link").symlink_to("mark")
        os.mkfifo("pipe")
        run(project, 0, "--strict", "plain")
        for flag in ("--json", "--sarif", "--github", "--all"):
            run(project, 1, flag, "mark")
        run(project, 2, "--json", "link", "pipe", "missing")
        run(project, 1, "--files0", data=b"mark\0")
        run(project, 0, "--lines0", data=b"mark\x002-2\x00")
        run(project, 2, "--files0", data=b"plain")
    else:
        raise ValueError(project)
    return results


if __name__ == "__main__":
    project, stage, expected = sys.argv[1:]
    stage = Path(stage).resolve()
    original = Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        got = collect(project, stage)
        os.chdir(original)
    if expected == "-":
        print(json.dumps(got))
    elif got != json.loads(Path(expected).read_text()):
        sys.exit("exit status, stdout or stderr differs from Rattle build")
    else:
        print(len(got), "matching calls")
