# RC38 timestamp evidence kit — fail-closed revision

This kit does not establish independent custody, signer authorization or external trust by itself.
The public request is unchanged. Obtain the TSA trust root certificate(s) and SHA-256 pin
from a genuinely independent custodian, not from the returned token. Token certificates
are supplemental untrusted chain certificates only. Do not share private keys.

On an internet-connected host:

```sh
export CAFILE=/path/to/independently-provisioned-roots.pem
export EXPECTED_CA_SHA256=REPLACE_WITH_INDEPENDENT_PIN
bash rc38_external_tsa.sh checkpoint.tsq external
unzip bugython-rc38-public-artifacts.zip -d bundle
python3 rc38_repack.py bundle external/checkpoint.tsr external/tsa-ca-bundle.pem candidate.zip \
  --expected-ca-sha256 "$EXPECTED_CA_SHA256" --tsa "$(cat external/tsa-source.txt)"
```

The repacker validates checkpoint, authorized-key-list and signed-event pins, SHA-256
request and response binding, successful OpenSSL exit, explicit CA pin, timestamp
freshness, and retains exact successful verification output. No system store fallback.
It copies inputs, retains the token chain separately, never asserts that execution took
place outside the signing host, and hashes every payload except the manifest itself.
A matching local fixture pin is not external trust. The final independent verifier must
still validate the event chain, historical authorization, Merkle root, tenant, count,
separately retained pins, timestamp freshness and custody. No production release approval.
