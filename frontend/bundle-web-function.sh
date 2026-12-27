#!/bin/sh
set -eu

cd "$(dirname "$0")"

bundle=.next/standalone

mkdir -p "$bundle/public" "$bundle/.next/static"
cp -R public/. "$bundle/public/"
cp -R .next/static/. "$bundle/.next/static/"
cp web-function.js "$bundle/index.js"

rm -f .next/web-function.zip
# -y keeps symlinks as links. Following them would give the server a second
# copy of every package that Next.js and pnpm link into node_modules.
(cd "$bundle" && zip -qry ../web-function.zip .)
