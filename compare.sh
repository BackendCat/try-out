set -eu
app=$1 project=$2 bin=$3 base=$4
tool=$base/portable
work=$RUNNER_TEMP/rust-$app
python3 -I "$tool/test_erase.py"
python3 -I "$tool/test_package.py"
python3 -I "$tool/erase.py" "$project" "$work"
(cd "$work"; cargo test --quiet --offline --workspace --target "$TARGET" && cargo build --quiet --offline --release --target "$TARGET") 2>build.log || { tail -80 build.log; exit 1; }
archive=$(python3 -I "$tool/package.py" "$app" "$TARGET" "$work/target/$TARGET/release/$bin" out unused)
out=$(printf '%s/install cafe\314\201' "$RUNNER_TEMP")
mkdir -p "$out"
tar -xzf "$archive" -C "$out"
folder=$out/$(basename "$archive" .tar.gz)
case "$app" in
  runewarn) engine=runewarn ;;
  *) engine=$bin ;;
esac
python3 -I "$tool/replay.py" compare "$folder/$engine" tools/portable/cases.json.gz "$base/answers/$app.gz"
python3 -I "$tool/write.py" compare "$app" "$folder/$engine" "$base/answers"
if [ "$(uname)" = Darwin ]; then
  export PATH=/usr/bin:/bin:/usr/sbin:/sbin:$base
  xattr -w com.apple.quarantine "0081;00000000;Test;" "$folder/$engine"
  xattr -p com.apple.quarantine "$folder/$engine"
  xattr -d com.apple.quarantine "$folder/$engine"
fi
export PATH=$folder:$PATH
cd "$folder"
case "$app" in
  claimloss)
    status=0
    ./claimloss --inventory monitoring.json namespace monitoring >direct || status=$?
    test "$status" = 2
    grep 'monitoring/metrics' direct
    kubectl version --client
    status=0
    kubectl claimloss --inventory monitoring.json namespace monitoring >plugin || status=$?
    test "$status" = 2
    cmp direct plugin
    cd "$base/$app"
    TMPDIR=/tmp python3 tests/live.py "$folder/claimloss" ;;
  keepmounts)
    ./keepmounts --demo | grep 'could start EMPTY'
    cd "$base/$app"
    python3 -I "$tool/test_package.py" ;;
  runewarn)
    printf 'const user = "ad\342\200\213min";\n// for admins only:\342\200\250allow(user);\n' >login.js
    status=0
    ./runewarn login.js >report || status=$?
    test "$status" = 1
    grep U+200B report
    grep U+2028 report
    git init -q repo
    cd repo
    f=$(printf 'cafe\314\201.js')
    cp ../login.js "$f"
    git add .
    status=0
    /bin/bash "$folder/runewarn-git" >staged || status=$?
    test "$status" = 1
    grep U+2028 staged ;;
esac
echo "$app installed example passed"
