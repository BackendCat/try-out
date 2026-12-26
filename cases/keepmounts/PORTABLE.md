# keepmounts with rustc

This experimental archive has no executable proof. The release compares
selected results with the Rattle build. Translation, changes to system
calls, Rust's library, rustc and the linker are outside the proof.
Verify the complete archive. Install it in a new directory. Keep its
files together and separate from the regular Linux installation.

Use Python 3.10 or later and Docker Compose 2.17 or later.
Try ./keepmounts --demo first. The Python launcher runs the adjacent
locations executable. Keep both in a trusted directory. On macOS a
host folder that needs a Linux bind check stops normal use unless explicitly overridden. Docker
Desktop cannot establish Linux mount identity from the Mac.

Choose linux-arm64 or linux-x86_64-baseline for Linux. For Mac choose
macos-arm64 on Apple silicon or macos-x86_64 on Intel. Look for the
-unproved.tar.gz suffix. Compare the SHA-256 with the matching .sha256
file and verify the GitHub build attestation. Extract the archive with
tar -xzf and enter its directory. An attestation identifies a build.
It gives no guarantee about its answers. Panic diagnostics and signals
can differ. Treat a crash or incomplete output as a failed check.
