# Threat model

## SMS fallback extension — 23 October 2026

The secure-passkey assumptions below do not automatically apply to SMS. [AUTHENTICATION_METHODS.md](AUTHENTICATION_METHODS.md) defines the additional boundary. SMS phone/factor are encrypted in SQLite, with a server key outside it. Database-only compromise still lacks that high-entropy factor if key separation holds. Compromise of the database **and server key** reveals the SMS factor and permits offline master-password guessing against the SMS wrapper. A compromised backend can release this factor without genuine possession proof; phishing/OTP relay, SIM-swap, carrier/provider dependencies and number recycling remain risks. Enabling Both permits this weaker independent route to the same R. Real SMS requires actual provider setup/delivery validation; development terminal OTP is never a hardware/SMS security claim. In-memory demo rate limits and ticket state require shared production storage; server backups must not co-locate the factor key with SQLite. Master password/R/site passwords remain client-only.

Assume correct CSPRNG, HKDF/HMAC-SHA256, Argon2id, AES-GCM and Ed25519 implementations; a trusted browser/client; verified server TLS outside localhost; and a PRF-capable authenticator that enforces its own access control. Secure Mode is the subject of possession-factor claims. Compatibility Mode uses a copyable user-held development key; it does not demonstrate hardware protection. A passkey may be synchronized/exportable by its provider; "device factor" means authenticator-mediated access, not proof of binding to one physical chassis.

## Database-only compromise

Attacker has: encrypted root/recovery wrappers, salts, nonces, public credential data/root authorization key, fingerprints, account IDs, revisions, versions, counts and handles.

Attacker does not have: R, M, device PRF output or recovery secret.

Attack possible: enumerate users, correlate fingerprints/counts, copy/delete/rollback records, attempt joint factor guesses or attack recovery-secret entropy.

Attack prevented: direct extraction of website passwords and plaintext account metadata; M-only guesses cannot unwrap the normal wrapper without the device value under the assumptions.

Residual risk: weak/compromised factors, backup/key co-location, rollback, denial of service, implementation defects; ciphertext length reveals approximate metadata size.

## Master-password compromise

Attacker has: M; possibly public/downloadable encrypted wrappers.

Attacker does not have: device PRF output, R or recovery secret.

Attack possible: phishing/social engineering to obtain a device operation; denial attempts.

Attack prevented: M alone does not decrypt the normal root wrapper or derive site passwords.

Residual risk: a compromised client can capture a later PRF operation; synchronized/passkey-provider compromise; compatibility key may be copied.

## Device-factor compromise

Attacker has: PRF output or use of the credential; possibly database wrappers.

Attacker does not have: M, R or recovery secret.

Attack possible: OFFLINE master-password guessing against the AES-GCM tag when the PRF output and wrapper are available; Argon2id raises each guess's cost.

Attack prevented: immediate root recovery without M or another bypass under the assumptions.

Residual risk: weak M is guessable; authenticator compromise may permit ongoing operations. A stolen physical device is not automatically a stolen PRF output if user verification still holds.

## Both M and device compromise

Attacker has: both factors and encrypted root wrapper.

Attacker does not have: plaintext R initially.

Attack possible: decrypt R, decrypt metadata, generate all known account passwords, sign root proofs and replace security settings.

Attack prevented: no claimed root protection against this combination.

Residual risk: compromise extends to backups/account revisions. Rewrapping cannot revoke an R already learned by an attacker.

## One website-password leak

Attacker has: one generated password, possibly account IDs/revisions/policy.

Attacker does not have: R or both unlock factors.

Attack possible: attack that external account, test hypothetical R values; exploit external-site recovery/reuse.

Attack prevented: practical human-M guess testing directly through the V2 site derivation; separation of random R removes M from that path.

Residual risk: weak/short output policies reduce output entropy; compromise of R or enough unlock/recovery secrets defeats the separation. This is not a proof of impossibility.

## Metadata theft

Attacker has: encrypted metadata, public identifiers/revisions, database statistics.

Attacker does not have: K_metadata/R.

Attack possible: count/correlate records and infer ciphertext lengths.

Attack prevented: reading usernames/domains/display names/policies from database rows under the encryption assumptions.

Residual risk: a live unlocked browser and screenshots/clipboard can reveal content; handles and demo fingerprints remain public.

## Metadata modification

Attacker has: ability to modify stored ciphertext/nonces/public fields.

Attacker does not have: K_metadata/R.

Attack possible: deny access by corruption, remove records, restore old valid records.

Attack prevented: undetected ciphertext changes, account/user swaps or revision/version-only changes; GCM AAD rejects them. Record_version CAS rejects honest-client stale writes.

Residual risk: valid whole-record rollback is not detected; backend can discard data; no transparency log or external freshness anchor exists.

## Forgotten M

Attacker has: no implied attacker; user lacks M but retains recovery key and encrypted data.

Attacker does not have: old M, which the system never recovers.

Attack possible: a recovery-key thief can execute the same recovery.

Attack prevented: unauthenticated replacement without existing-root signature proof.

Residual risk: recovery is a deliberate factor bypass. Without M+device or recovery key, access is lost.

## Lost device

Attacker has: possibly the lost physical device.

Attacker does not have: necessarily its user-verification capability, M, recovery secret or R.

Attack possible: misuse if device protection is defeated; recovery holder can register a replacement and atomically replace the credential.

Attack prevented: ordinary M-only unlocking on a new device; pending registration alone cannot overwrite an existing vault.

Residual risk: without recovery key, this implementation has no alternative-device enrollment path. Old snapshots and already exposed R cannot be revoked.

## Lost or stolen recovery key

Attacker has: if stolen, the 256-bit recovery secret; may fetch public encrypted recovery data.

Attacker does not have: M/device, neither required for recovery.

Attack possible: decrypt R and take over vault security settings using its authorization proof.

Attack prevented: no recovery protection is claimed after secret theft. If only the user loses the key, M+device still unlocks normally.

Residual risk: key must be stored offline securely; losing M and recovery key, or device and recovery key, can permanently lock access. Recovery-key rotation does not invalidate a previously stolen R or an old key plus old snapshot.

## Phishing

Attacker has: deceptive website/origin, social engineering access, perhaps pasted external-site passwords.

Attacker does not have: manager-origin WebAuthn assertion/PRF directly from an unrelated origin.

Attack possible: persuade user to paste generated passwords or recovery secrets into attacker pages; compromise allowed manager origin.

Attack prevented: WebAuthn verifies manager RP ID/origin/challenge, unlike a transferable SMS OTP, under browser/authenticator assumptions.

Residual risk: generated external-site passwords have NO release-origin binding. No browser extension/autofill protection is implemented.

## Malicious backend

Attacker has: database, API control, challenges and potentially the ability to distribute frontend JavaScript.

Attacker does not have: client runtime secrets if an independently trusted client remains intact.

Attack possible: delete/rollback/withhold ciphertext; enumerate; serve malicious JavaScript if controlling distribution; lie about metadata availability; offline guessing if it later captures device output.

Attack prevented: API-only access to an already trusted client does not reveal M, PRF output, R or recovery secret; public root proofs resist unauthorized commits by outsiders.

Residual risk: the deployed web client is NOT independent of its distributor. Malicious served JavaScript can steal secrets. No signed-client distribution, server transparency or remote attestation exists. Server-stored PRF capability is a client-observed report, not a remotely attested hardware guarantee.

## Compromised browser/client

Attacker has: scripts/extensions/malware/debugger access to unlocked client memory or input.

Attacker does not have: no meaningful confidentiality boundary once trusted client is compromised.

Attack possible: steal M/R/keys/recovery secrets/metadata/generated passwords, invoke authenticator prompts, tamper with website confirmation, inspect clipboard.

Attack prevented: none of these runtime protections are claimed; app simply avoids intentional persistent plaintext storage.

Residual risk: JS garbage collection, WASM memory, OS swap/crash dumps/clipboard history, screen recording. Best-effort byte-array clearing is not guaranteed erasure. Use a trusted machine.

## Operational scope

This is a local research prototype, not an audited production service. Five-minute tickets are bounded to 2,000 outstanding entries. User verification is required in WebAuthn. Account ownership, single-use tickets, strict schemas, epoch/record CAS, no-store response headers and process-only sessions are implemented. There is no distributed state, per-IP throttling, production user-identifier ownership validation, hardened deployment/backup pipeline or formal availability protection. Request bodies and secret values are not logged. TLS is required outside the localhost secure-context exception.
