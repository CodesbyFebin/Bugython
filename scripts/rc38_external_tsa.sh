#!/usr/bin/env bash
# Submit a public digest request; trust roots must be independently provisioned.
set -euo pipefail
TSQ="${1:?usage: CAFILE=roots.pem EXPECTED_CA_SHA256=hex bash rc38_external_tsa.sh request.tsq outdir}"
OUT="${2:-rc38-external-tsa}"
: "${CAFILE:?set CAFILE to separately provisioned TSA trust anchors}"
: "${EXPECTED_CA_SHA256:?set independently recorded CA digest}"
actual=$(openssl dgst -sha256 -r "$CAFILE" | awk '{print $1}')
[[ "$actual" == "$EXPECTED_CA_SHA256" ]] || { echo "CA pin mismatch" >&2; exit 1; }
mkdir -p "$OUT"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/empty"
cp "$CAFILE" "$tmp/roots.pem"
[[ $(openssl dgst -sha256 -r "$tmp/roots.pem" | awk '{print $1}') == "$EXPECTED_CA_SHA256" ]]
TSAS=("http://timestamp.sectigo.com" "http://timestamp.digicert.com" "http://timestamp.globalsign.com/tsa/r6advanced1" "http://timestamp.entrust.net/TSS/RFC3161sha2TS" "https://freetsa.org/tsr")
for url in "${TSAS[@]}"; do
  rm -f "$tmp/reply.tsr" "$tmp/token.p7s" "$tmp/chain.pem"
  if curl --fail --silent --show-error --max-time 40 -H "Content-Type: application/timestamp-query" --data-binary @"$TSQ" -o "$tmp/reply.tsr" "$url" &&
     openssl ts -reply -in "$tmp/reply.tsr" -token_out -out "$tmp/token.p7s" &&
     openssl pkcs7 -in "$tmp/token.p7s" -inform DER -print_certs -out "$tmp/chain.pem" &&
     SSL_CERT_FILE="$tmp/roots.pem" SSL_CERT_DIR="$tmp/empty" openssl ts -verify -in "$tmp/reply.tsr" -queryfile "$TSQ" -CAfile "$tmp/roots.pem" -CApath "$tmp/empty" -untrusted "$tmp/chain.pem"; then
    cp "$tmp/reply.tsr" "$OUT/checkpoint.tsr"
    cp "$tmp/roots.pem" "$OUT/tsa-ca-bundle.pem"
    cp "$tmp/chain.pem" "$OUT/tsa-chain.pem"
    printf '%s\n' "$url" > "$OUT/tsa-source.txt"
    echo "Candidate response verified against supplied pinned CA; independent custody not established."
    exit 0
  fi
done
echo "No response verified against the supplied pin." >&2
exit 1
