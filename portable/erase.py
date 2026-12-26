"""Build a disposable Cargo workspace from the reviewed Rattle sources.

This is a narrow release adapter. Never infer general equivalence from it.
Run from the project root. Review source changes before updating the digest.
"""
import argparse
import hashlib
from pathlib import Path
import re

COIL = {"coilson": ("third_party/coilson", ""), "strict": ("strict", "coilson")}
PROJECTS = {
    "claims": {**COIL, "claims": (".", ""), "grammar": ("grammar", ""),
               "document": ("document", "grammar"),
               "claimloss-core": ("cli", "claims coilson strict document")},
    "mounts": {**COIL, "mounts": (".", ""), "locations": ("cli", "mounts coilson strict")},
    "runewarn": {"runewarn": (".", ""), "scanner": ("cli", "runewarn")},
}

# Protect literals and comments even when they span lines. The supported
# clauses use AnTT identifiers with apostrophes, but no AnTT character literals.
TOKEN = re.compile(r'''//[^\n]*|/\*|(?:br|r)(\#*)"|"(?:[^"\\]|\\.)*"|'(?:[^'\\\n]|\\.)'|"''', re.S)


def mask(src):
    chars = list(src)
    at = 0
    while m := TOKEN.search(src, at):
        at = m.end()
        if m[0] == "/*":
            depth = 1
            while depth:
                opening = src.find("/*", at)
                close = src.find("*/", at)
                if close < 0:
                    raise ValueError("unterminated comment")
                if 0 <= opening < close:
                    depth += 1
                    at = opening + 2
                else:
                    depth -= 1
                    at = close + 2
        elif m[1] is not None:
            end = '"' + m[1]
            at = src.index(end, at) + len(end)
        elif m[0] == '"':
            raise ValueError("unterminated string")
        chars[m.start():at] = re.sub(r"[^\n]", "~", src[m.start():at])
    return "".join(chars)


CLAUSE = re.compile(r"(?m)^[ \t]*(?:(requires|ensures)(?:[ \t]+\w+)?|ghost(?:[ \t]+\w+[ \t]*=)?|prove!)[ \t]*\{")
ATTR = re.compile(r"(?m)^[ \t]*#!?\[(?:targets\(~+\)|dialect\(Rust\)|partial|total|derive\([\w, ]+\))\][ \t]*$")


def erase(src):
    code = mask(src)
    edits = []
    at = 0
    while m := CLAUSE.search(code, at):
        depth = 1
        for i in range(m.end(), len(code)):
            depth += (code[i] == "{") - (code[i] == "}")
            if depth == 0:
                break
        else:
            raise ValueError("unterminated clause")
        at = i + 1
        if not m[1] and code.startswith(";", at):
            at += 1
        if code[at:].partition("\n")[0].strip():
            raise ValueError("unexpected text after clause")
        edits.append((m.start(), at, "\n" * code[m.start():at].count("\n")))
    for m in ATTR.finditer(code):
        new = ""
        if "derive(" in m[0]:
            traits = [s.strip() for s in m[0].split("(")[1].split(")")[0].split(",")]
            if "Drop" not in traits:
                continue
            traits.remove("Drop")
            if traits:
                new = "#[derive(" + ", ".join(traits) + ")]"
        elif "targets(" in m[0] and 'targets("x86_64-linux")' not in src[m.start():m.end()]:
            raise ValueError("unexpected target")
        edits.append((m.start(), m.end(), new))
    end = len(src)
    for start, stop, new in sorted(edits, reverse=True):
        if stop > end:
            raise ValueError("overlapping edits")
        src = src[:start] + new + src[stop:]
        end = start
    if re.search(r"\b(ghost|requires|ensures|unsafe)\b|prove!|\balways\s+io\s*\{|"
                 r"#!?\[(targets|dialect|partial|total|never_panics|unconfined|keyed_by)\b",
                 mask(src)):
        raise ValueError("unsupported syntax")
    remaining = mask(src)
    for attr in re.finditer(r"#!?\s*\[([^\]]*)\]", remaining):
        if not re.fullmatch(r"(?:test|cfg\(test\)|derive\((?:Clone|Copy|PartialEq|Eq|Debug|Default|Hash|Ord|PartialOrd|,| )+\)|inline(?:\(always\))?)", attr[1]):
            raise ValueError("unknown attribute: " + attr[1])
    if re.search(r"\b(?:panics_only_if|invariant|decreases|unconfined|Model|keyed_by|never_panics)\b|\b(?:include|asm|global_asm|prove)\s*!|\bextern\s+~", remaining):
        raise ValueError("unreviewed construct")
    return src


FLAGS = """#[cfg(all(target_os = "linux", target_arch = "x86_64"))]
const NOFOLLOW: i32 = 1 << 17;
#[cfg(all(target_os = "linux", target_arch = "aarch64"))]
const NOFOLLOW: i32 = 1 << 15;
#[cfg(target_os = "linux")]
const NONBLOCK: i32 = 1 << 11;
#[cfg(target_os = "macos")]
const NOFOLLOW: i32 = 0x100;
#[cfg(target_os = "macos")]
const NONBLOCK: i32 = 4;"""


def adapt(name, src):
    def change(old, new):
        nonlocal src
        if src.count(old) != 1:
            raise ValueError(f"{name} expected once: {old}")
        src = src.replace(old, new)
    if name == "cli/src/main.rt" and "env::try_args()" in src:
        change("fn main() -> u8 {", """fn main() -> std::process::ExitCode {
    run().into()
}

fn run() -> u8 {""")
        change("env::try_args()", "env::args_os().map(|a| a.into_string()).collect::<Result<Vec<_>, _>>().map(Vec::into_iter)")
    if name == "cli/src/main.rt" and "OsString::from_vec" in src:
        change("use std::ffi::OsString;", "use std::ffi::OsString;\nuse std::os::unix::ffi::{OsStrExt, OsStringExt};")
    if "use std::fs::logged::Reader;" in src:
        if name == "src/lib.rt":
            change("use std::fs::logged::Reader;", "use std::fs::File as Reader;")
        elif name == "cli/src/input.rt":
            change("use std::fs::logged::Reader;", "")
            change("const NOFOLLOW: i32 = 0o400000;\nconst NONBLOCK: i32 = 0o4000;", FLAGS)
            change("Reader::new(file)", "file")
            change("&reader.into_inner()", "&reader")
    if name.endswith("/src/main.rt") or name.endswith("/src/main.rs"):
        match, = re.findall(r"fn main\(\)(?: -> std::process::ExitCode)? \{", src)
        change(match, match + "\n    install_panic_hook();")
        src += "\n" + Path(__file__).with_name("panic.rs").read_text()
    return src


def sources(project):
    for crate, (folder, deps) in PROJECTS[project].items():
        root = Path(folder) / "src"
        if not root.is_dir() or root.is_symlink():
            raise ValueError(f"missing or linked source directory: {root}")
        seen = set()
        for path in sorted(root.iterdir()):
            if path.is_symlink() or not path.is_file() or path.suffix not in (".rt", ".rs") or path.stem.casefold() in seen:
                raise ValueError(f"unexpected source: {path}")
            seen.add(path.stem.casefold())
            yield crate, deps, path


LAUNCHERS = {
    "claims": ("claimloss", "inventory"),
    "mounts": ("keepmounts", "storage.py", "command.py"),
    "runewarn": ("scripts/runewarn-git",),
}


def digest(project):
    h = hashlib.sha256()
    for crate, deps, path in sources(project):
        h.update(f"{crate} {deps} {path}\n".encode())
        h.update(hashlib.sha256(path.read_bytes()).digest())
    files = [Path(d) / "BUILD.bazel" for d, _ in PROJECTS[project].values()]
    for path in files + list(map(Path, ("MODULE.bazel", ".github/workflows/proved.yml", *LAUNCHERS[project]))):
        h.update(f"{path}\n".encode())
        h.update(hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()


def generate(project, dest):
    dest.mkdir(parents=True, exist_ok=False)
    (dest / "Cargo.toml").write_text("""[workspace]
resolver = "2"
members = %s
[profile.release]
overflow-checks = true
panic = "abort"
strip = true
""" % list(PROJECTS[project]))
    for crate, deps, path in sources(project):
        out = dest / crate
        (out / "src").mkdir(parents=True, exist_ok=True)
        (out / "Cargo.toml").write_text(f"""[package]
name = "{crate}"
edition = "2024"
version = "0.0.0"
[dependencies]
""" + "".join(f'{d} = {{path = "../{d}"}}\n' for d in deps.split()))
        try:
            data = adapt(str(path), erase(path.read_text(encoding="utf-8")))
        except ValueError as error:
            raise ValueError(f"{path}: {error}") from error
        (out / "src" / path.with_suffix(".rs").name).write_text(data, encoding="utf-8")

    if project == "runewarn":
        tests = dest / "scanner/tests"
        tests.mkdir()
        (tests / "open.rs").write_bytes(Path(__file__).with_name("open.rs").read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", choices=PROJECTS)
    parser.add_argument("output", type=Path, nargs="?")
    args = parser.parse_args()
    current = digest(args.project)
    if args.output is None:
        print(current)
    elif current != Path("tools/portable/reviewed.sha256").read_text().strip():
        parser.error("review source and adapter changes first")
    else:
        generate(args.project, args.output)
