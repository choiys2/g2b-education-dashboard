#!/usr/bin/env bash
# 오피스 3D 번들 만들기: bash office3d/build.sh  → static_data/office3d.bundle.js (three.js 포함, 한 파일)
set -euo pipefail
cd "$(dirname "$0")"
python3 optimize_glb.py  # assets_src(원본) → assets(가볍게). Pillow 없으면 건너뜀
npm install --no-audit --no-fund --silent
npx esbuild main.js --bundle --minify --format=iife --target=es2019 --legal-comments=none --loader:.glb=binary --outfile=../static_data/office3d.bundle.js
ls -l ../static_data/office3d.bundle.js
python3 asset_budget.py
