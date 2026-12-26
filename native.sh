set -eu
ulimit -f 400000
ulimit -c 0
export KUBECONFIG=/dev/null
base=$PWD
failure=0
for row in claimloss:claims:claimloss-core:b2fdb1be062c558bac03c4e405bcb9c92cd602d1 keepmounts:mounts:locations:5de1c2632dbc9bee2d4fd90c22d6b4c2c4ddaa87 runewarn:runewarn:scanner:eee31475f57a2818a4a57a664f2939bf5cd5630c; do
  IFS=: read -r app project bin revision <<<"$row"
  echo "Checking $app at $revision"
  git init -q "$app"
  git -C "$app" fetch -q --depth 1 "https://github.com/BackendCat/$app.git" "$revision"
  git -C "$app" checkout -q --detach FETCH_HEAD
  mkdir -p "$app/tools/portable"
  cp cases/"$app"/* "$app/tools/portable/"
  cd "$app"
  /bin/bash "$base/compare.sh" "$app" "$project" "$bin" "$base" || failure=1
  cd "$base"
done
exit "$failure"
