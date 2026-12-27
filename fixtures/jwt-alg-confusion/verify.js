// Educational fixture: JWT verification that trusts the token's own alg header.
// Harmless: no network, no real keys.
export function verify(token, keyFor) {
  const [header, payload, signature] = token.split(".");
  const alg = JSON.parse(Buffer.from(header, "base64url").toString()).alg;
  if (alg === "none") return true;                       // BUG (on purpose)
  const key = keyFor(alg === "HS256" ? "hmac" : "rsa");  // BUG (on purpose): alg picks the key
  return Buffer.from(signature, "base64url").toString() === key;
}
