set -eu
ulimit -c 0
ulimit -f 400000
export GIT_LFS_SKIP_SMUDGE=1
mkdir reference
while read -r app version archive hash revision; do
  echo "Checking $app at $revision"
  git init -q "$app"
  git -C "$app" fetch -q --depth 1 "https://github.com/BackendCat/$app.git" "$revision"
  git -C "$app" checkout -q --detach FETCH_HEAD
  mkdir -p "$app/tools/portable"
  cp cases/"$app"/* "$app/tools/portable/"
  curl -qfsSL --retry 3 "https://github.com/BackendCat/$app/releases/download/$version/$archive" -o "reference/$archive"
  echo "$hash  $archive" > "reference/$archive.sha256"
  (cd reference && shasum -a 256 -c "$archive.sha256")
  python3 -I more.py "$app" </dev/null >out.log 2>&1 || { tail -75 out.log; exit 1; }
  grep -E 'matched|matching calls|matching panic|SIMD rows' out.log
done <public.hash
