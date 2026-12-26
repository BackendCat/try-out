# claimloss with rustc

This experimental archive has no executable proof. The release compares
selected results with the Rattle build. Translation, changes to system
calls, Rust's library, rustc and the linker are outside the proof.
Verify the complete archive. Install it in a new directory. Keep its
files together and separate from the regular Linux installation.

Use Python 3.10 or later. Try ./kubectl-claimloss --inventory monitoring.json
namespace monitoring on one line. Expect exit 2. The kubectl plugin needs
kubectl and the directory on PATH. The portable launcher sends a live
inventory to the core through a pipe. Krew still selects the original build.

Choose linux-arm64 or linux-x86_64-baseline for Linux. For Mac choose
macos-arm64 on Apple silicon or macos-x86_64 on Intel. Look for the
-unproved.tar.gz suffix. Compare the SHA-256 with the matching .sha256
file and verify the GitHub build attestation. Extract the archive with
tar -xzf and enter its directory. An attestation identifies a build.
It gives no guarantee about its answers. Panic diagnostics and signals
can differ. Treat a crash or incomplete output as a failed check.
