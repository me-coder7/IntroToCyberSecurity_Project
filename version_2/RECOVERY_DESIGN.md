# Recovery and device replacement

Authentication extension: recovery now allows replacement/enrollment of Passkey / Phone, SMS fallback, or Both. SMS enrollment requires OTP verification for its new phone/factor; Both requires a PRF-capable passkey too. Successful recovery encrypts the SAME recovered R under the selected wrapper(s), rotates the offline recovery key, replaces server-protected SMS factor/credential records and revokes old sessions. Removing SMS deletes its server-protected factor and clears its wrapper columns. Changing the master password instead preserves enrolled methods/factor and updates all their wrappers. See [AUTHENTICATION_METHODS.md](AUTHENTICATION_METHODS.md).

Recovery restores R, never the previous master password. Account passwords depend on R and stable account records, so successful recovery preserves their outputs.

At registration the client generates an independent, uniformly random 32-byte Recovery Secret and shows it as 43 unpadded base64url characters. `HKDF-SHA256(secret, zero salt[32], info="root-recovery-encryption-v1", L=32)` creates K_recovery. AES-256-GCM encrypts the same 32-byte R with a fresh 12-byte nonce, 128-bit tag, and AAD `["recovery",1,user_id]`. Only ciphertext, nonce and recovery version reach SQLite. Secret and key are not sent to the API.

The user must acknowledge saving the recovery key before opening Accounts. Copy and Download Recovery Kit are provided. A kit contains the recovery key, user identifier and instructions, never R. This explicit user-held export is the exception to application-managed no-secret-file storage. Store it offline separately from device credentials and M. The app cannot confirm that the user actually saved a correct copy.

## Forgotten master password or lost device

1. Open `/recover`, enter identifier and recovery key, and choose/confirm a new master password (at least 12 characters).
2. Fetch the encrypted recovery wrapper. The browser derives K_recovery and authenticates/decrypts the same R. A wrong recovery key or altered ciphertext fails.
3. Check the root-derived authorization public key and demo fingerprint against the existing public identity.
4. Register a replacement WebAuthn credential. Perform a server-verified assertion and inspect actual PRF output. Secure Mode cannot proceed without output. Alternatively, explicitly choose development Compatibility Mode and save its replacement device key.
5. Generate a fresh AuthSalt, derive the new MP factor, combine it with the new device factor, and wrap the same R.
6. Generate a fresh recovery secret and new recovery wrapper. This rotates the recovery key on every successful recovery.
7. Sign the single-use recovery challenge using the root-derived Ed25519 seed. FastAPI verifies against the EXISTING public key, then atomically commits the new wrapper, recovery wrapper and credential, increments security_epoch, and revokes previous sessions.
8. Save the NEW recovery kit and acknowledge. Old recovery keys no longer decrypt the currently stored wrapper. Existing AccountIDs, revisions, metadata keys and site passwords remain unchanged.

Creating a replacement credential alone cannot take over a vault: it is pending until the existing-root proof succeeds. Recovery supports the complete loss of the original authenticator; no old-device approval is required. The server issues public encrypted recovery data before authentication so a recovery holder can work from a new device. User identifiers can therefore be enumerated, and encrypted wrappers can be downloaded; public wrapper access is an explicit design choice.

## Tradeoffs

| Situation | Result |
|---|---|
| Forgot M; recovery key retained | Recover R, choose new M, register replacement factor |
| Lost device; recovery key retained | Same recovery procedure, with a new credential |
| Recovery key lost; M + original device retained | Vault still unlocks; there is currently no separate recovery-key renewal screen. Preserve access and backups; successful recovery is the implemented renewal path. |
| M and recovery key lost | No supported recovery, even if the old device survives |
| Device and recovery key lost | M alone cannot unlock R |
| Recovery secret stolen and encrypted recovery wrapper available | Attacker can recover R and all account derivations; can also authorize replacement. Recovery intentionally bypasses normal two-factor unlocking. |
| Old recovery key stolen after rotation | Cannot decrypt current wrapper; an attacker holding an OLD database snapshot and old key can still recover the same R. Rotation cannot revoke knowledge of R. |
| Ciphertext/database lost without backup | Recovery key alone is insufficient: it is an encryption key, not a backup of R or account identities |

Back up the database's encrypted root/recovery wrappers and account records as well as the user-held recovery key. A recovery kit alone cannot recreate random AccountIDs or restore revisions and policy. Backups reveal record counts, identifiers and other public fields but should not reveal plaintext vault content under the stated assumptions. Restoring old snapshots can restore old revisions; there is no trusted rollback protection.

This research implementation does not provide administrator bypass, recovery questions, SMS recovery, secret escrow, old-password retrieval or unlimited device enrollment. One active credential/wrapper is retained per user. A malicious client, stolen recovery secret, or already compromised R defeats the intended protections. Use recovery only in a trusted client and protect the new key before leaving the one-time screen.
