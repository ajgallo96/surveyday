#!/usr/bin/env bash
# Vercel build: the public site goes to public/; the CEMP Builder page goes to api/_app/ where only api/app.js
# serves it (to admins and accounts with a paid facility), so it is never a public file.
set -euo pipefail
rm -rf public && mkdir -p public api/_app
cp cemp/index.html api/_app/cemp.html
for x in index.html robots.txt sitemap.xml assets fonts snapshot checkout account privacy terms admin qa pricing about how-it-works counties eecp fire-plan generator-checklists licensing; do cp -r "$x" public/; done
rm -rf public/qa/tools
echo "built: $(find public -type f | wc -l) public files; builder at api/_app/cemp.html"
