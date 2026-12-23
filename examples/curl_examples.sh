#!/usr/bin/env bash
# ImageForge curl examples. Start the server first:
#   uvicorn app.main:app --reload
# Then run: bash examples/curl_examples.sh photo.jpg
set -euo pipefail
BASE="${IMAGEFORGE_BASE:-http://127.0.0.1:8000}"
IMAGE="${1:?Usage: bash examples/curl_examples.sh path/to/image.jpg}"

curl -s "$BASE/health"; echo
curl -X POST "$BASE/api/resize" -F "file=@$IMAGE" -F width=800 -o resized.png
curl -X POST "$BASE/api/compress" -F "file=@$IMAGE" -F quality=60 -o compressed.jpg
curl -X POST "$BASE/api/convert" -F "file=@$IMAGE" -F format=webp -o converted.webp
curl -X POST "$BASE/api/crop" -F "file=@$IMAGE" -F x=0 -F y=0 -F width=200 -F height=200 -o cropped.png
curl -X POST "$BASE/api/rotate" -F "file=@$IMAGE" -F angle=90 -o rotated.png
curl -X POST "$BASE/api/watermark" -F "file=@$IMAGE" -F text="Preview" -o watermarked.png
curl -X POST "$BASE/api/filter" -F "file=@$IMAGE" -F name=sepia -o sepia.png
curl -X POST "$BASE/api/info" -F "file=@$IMAGE"; echo
curl -X POST "$BASE/api/favicon" -F "file=@$IMAGE" -o favicon-pack.zip
curl -X POST "$BASE/api/batch" -F "files=@$IMAGE" -F "files=@$IMAGE" \
  -F operation=convert -F format=jpg -o batch.zip
echo "Done. Results are in the current folder."
