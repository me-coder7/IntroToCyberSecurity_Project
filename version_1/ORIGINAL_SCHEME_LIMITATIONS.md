# Original Scheme Limitations (Preserved in Version 1)

These findings are not fixes. They are baseline behavior to evaluate against a future Version 2.

## Unverifiable master password

**Limitation:** The application cannot tell whether `M` is correct.  
**Evidence from paper:** III-A states that mobile number is the sole authentication mechanism, the master password is used only for generation, and the master password is never stored.  
**Observed consequence:** A user can authenticate by OTP and then enter a mistyped master password at generation time, receiving a deterministic but unusable website password.  
**How it can be demonstrated:** Generate for the same account and length with two different `M` values; outputs differ and no wrong-master-password error is possible.  
**Potential Version-2 direction:** A separately designed verifier or authenticated derivation architecture, evaluated without retrofitting Version 1.

## Ambiguous/non-reproducible Argon2 invocation

**Limitation:** Independent implementations cannot recover the publication's exact output.  
**Evidence from paper:** `S` is inside `I`, but Argon2's API salt/version/encoding are absent; the printed vector does not match 48 plausible calls.  
**Observed consequence:** Different reasonable implementers produce different website passwords.  
**How it can be demonstrated:** Run `python -m app.tools.reproduce_paper_example`.  
**Potential Version-2 direction:** Publish a fully versioned byte-level specification and golden vectors.

## Worked conversion inconsistency

**Limitation:** The printed hash and printed password disagree with the algorithm.  
**Evidence from paper:** Page 32 provides all three, but the shown hash maps to `DqsDci5dbG0i`, not `Qx9MvL3tZp2G`, with the shown pseudocode/alphabet.  
**Observed consequence:** The example cannot validate a conforming implementation.  
**How it can be demonstrated:** Run the reproduction tool or the known-byte conversion test.  
**Potential Version-2 direction:** Define and test a normative conversion vector.

## Delimiter-free input ambiguity

**Limitation:** Direct concatenation is not uniquely parseable.  
**Evidence from paper:** Equation (1) is `U||D||M||S` with no separators or length prefixes.  
**Observed consequence:** Different field tuples can theoretically form the same `I` (for example, boundaries can shift between adjacent free-form strings).  
**How it can be demonstrated:** Construct two tuples whose component boundaries differ but whose concatenated text is identical.  
**Potential Version-2 direction:** Canonical typed encoding or length-prefixed fields.

## Raw domain instability

**Limitation:** Semantically equivalent domain spellings regenerate different passwords.  
**Evidence from paper:** Domain is an input; no normalization procedure is defined.  
**Observed consequence:** `github.com`, `www.github.com`, capitalization, or a trailing slash differ.  
**How it can be demonstrated:** Change only `D` and compare output.  
**Potential Version-2 direction:** A specified, testable origin/domain canonicalization rule.

## Immediate salt replacement without confirmation or rollback

**Limitation:** Changing a password destroys `S1` before the manager can know whether the external website accepted the new value.  
**Evidence from paper:** III-D generates a new salt and saves it; no external confirmation, history, or rollback is defined.  
**Observed consequence:** If external update fails or the generated password is lost, Version 1 cannot regenerate the previous website password.  
**How it can be demonstrated:** Invoke Change & Save, discard the returned password, and inspect that only `S2` remains.  
**Potential Version-2 direction:** A transactional confirmation protocol or carefully protected recovery state.

## OTP policy is underspecified

**Limitation:** Digit count, expiry, attempts, lockout, and delivery security are not specified.  
**Evidence from paper:** III-A describes mobile OTP possession but no operational parameters.  
**Observed consequence:** Implementations have different resistance to guessing, interception, and denial of service.  
**How it can be demonstrated:** Compare conforming prototypes with different unstated OTP policies.  
**Potential Version-2 direction:** Normative OTP lifecycle/throttling rules or a different explicit factor.

## Salt is treated as entropy that protects guessing

**Limitation:** The security analysis credits the stored salt's entropy toward password unpredictability even though salts are normally public/non-secret and are stored with the account.  
**Evidence from paper:** IV-I uses `min(Entropy of hash output, E_M + E_S)` and says the salt's ≥128-bit entropy exceeds brute-force requirements.  
**Observed consequence:** If account metadata is exposed, security against offline master-password guesses primarily depends on `M` and Argon2 cost, not secrecy of `S`.  
**How it can be demonstrated:** Read `U`, `D`, and `S` from SQLite and enumerate candidate `M` values offline.  
**Potential Version-2 direction:** Base security claims on explicit threat modeling and secret entropy rather than salt secrecy.

## No recovery

**Limitation:** Forgotten `M` makes deterministic website passwords unrecoverable.  
**Evidence from paper:** III-A and V explicitly state the master password cannot be recovered and users who forget it cannot retrieve stored credentials.  
**Observed consequence:** OTP access to the manager does not recover external-account passwords.  
**How it can be demonstrated:** Authenticate by OTP but enter an unknown/new `M`; outputs differ.  
**Potential Version-2 direction:** A carefully evaluated recovery design that does not silently weaken the baseline.

## Generated-password policy constraints

**Limitation:** The detailed mapping is alphanumeric only and has no site-policy engine.  
**Evidence from paper:** III-C specifies `A-Z`, `a-z`, `0-9`, while Fig. 1 ambiguously mentions symbols.  
**Observed consequence:** Some sites may require symbols or disallow certain lengths/characters.  
**How it can be demonstrated:** Compare output alphabet with an external site's password rules.  
**Potential Version-2 direction:** Deterministic, versioned policy handling that avoids breaking regeneration.

## Password-length persistence is underspecified

**Limitation:** `L` affects output but the paper does not define storing it.  
**Evidence from paper:** III-C makes `L` user-selected/default 10 and does not list it among stored account values.  
**Observed consequence:** Implementations must either make the user remember a non-default length or add account metadata not described by the paper. This baseline explicitly stores `L` per account and migrates legacy rows to 10.  
**How it can be demonstrated:** Generate the same account at two lengths, then observe that only the saved length reproduces the intended value.  
**Potential Version-2 direction:** Versioned non-secret account metadata with explicit synchronization and migration semantics.

## Password-manager compromise can support offline guessing

**Limitation:** “No stored passwords” prevents direct credential extraction but does not make compromise harmless.  
**Evidence from paper:** IV-F acknowledges attackers may obtain user ID and salt but argues the master password remains necessary.  
**Observed consequence:** Exposed `U`, `D`, and `S` plus a known/recognizable website credential can enable offline guesses for `M`; a live-process compromise could read `M` while a generation request is being handled, but it is no longer retained for the session.  
**How it can be demonstrated:** Use stored metadata with candidate master passwords, or inspect request-processing memory during generation.  
**Potential Version-2 direction:** A precise compromise model and compartmentalized/key-protected design.

