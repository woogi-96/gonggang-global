#!/bin/sh
# 웹 버전에 필요한 파일만 public/에 모은다.
set -e
rm -rf public
mkdir -p public/gonggang
cp web/index.html app.py public/
cp gonggang/*.py public/gonggang/
