"""Use the dependency versions of the released sources for this experiment."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
root = Path(__file__).resolve().parent
sys.path.insert(0,str(root / "portable"))
import ci
app = sys.argv[1]
os.chdir(root / app)
for name, sha in json.loads(Path("tools/portable/pins.json").read_bytes()).items():
    ci.PINS[name] = ("BackendCat/" + name, sha)
# v0.1.0 did not ship examples/history.bundle. Test the installed --version.
if app == "git-verify-range":
    run = ci.script
    def script(file,*args,**kw):
        if file != "probes.py":
            return run(file,*args,**kw)
        subprocess.run([args[1] / app,"--version"],check=True)
    ci.script = script
with tempfile.TemporaryDirectory() as work:
    ci.run(app,root / "reference",root / "publicanswers" / app,os.environ["TARGET"],
           Path(work) / "out", Path(work))
