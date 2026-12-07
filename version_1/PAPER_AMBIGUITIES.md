# Paper Ambiguities and Engineering Choices

## 1. “Two factor” wording versus sole mobile authentication

**Question:** Is the master password an authentication factor?  
**Relevant paper statement:** The proposed-scheme introduction describes master password plus mobile OTP as dual-layer authentication, but III-A says the mobile number is the sole means of user authentication and the master password is only used for dynamic generation.  
**Why it is ambiguous:** These descriptions assign different roles to `M`.  
**Chosen interpretation:** OTP authenticates. Login does not accept `M`; the generation/change form requires it for every derivation request and clears it afterward.  
**Reason:** This follows the most detailed registration statement and Section III-C, which describes `M` as a generation input, while avoiding session retention.  
**Security/behavior consequence:** A wrong `M` does not affect login and cannot be detected; it generates a different website password.  
**Classification:** Paper ambiguity.

## 2. Master-password field in Fig. 2 without a verifier

**Question:** What validates the login-page master password?  
**Relevant paper statement:** Fig. 2 includes the field, while III-A says the master password is never stored and mobile is the sole authentication means.  
**Why it is ambiguous:** No verifier, comparison, or failure path is described.  
**Chosen interpretation:** Treat Fig. 2 as a composite/ambiguous prototype screenshot. Authenticate with OTP and collect `M` on the generation screen, where the right-hand screenshot also shows "Master Secret."  
**Reason:** Adding a verifier or retaining `M` in a login session would conflict with the detailed claim that mobile is the sole authentication mechanism and `M` is only used for dynamic generation.  
**Security/behavior consequence:** The system cannot display “wrong master password.”  
**Classification:** Paper ambiguity.

## 3. Exact Argon2 variant

**Question:** Which Argon2 variant is used?  
**Relevant paper statement:** Early text says Argon2 generically; page 32 later says “Argon2id is configured.”  
**Why it is ambiguous:** The generic wording and prompt invite investigation, although the later implementation paragraph is explicit.  
**Chosen interpretation:** Argon2id.  
**Reason:** The implementation paragraph is the most specific evidence.  
**Security/behavior consequence:** Other variants generate different bytes.  
**Classification:** Paper wording inconsistency resolved by specific evidence.

## 4. Argon2 API salt

**Question:** What is passed as Argon2's mandatory separate salt argument?  
**Relevant paper statement:** `S` is concatenated into `I`, then `I` is fed to Argon2; no API call is shown.  
**Why it is ambiguous:** Real Argon2 APIs require a salt independent from the secret input.  
**Chosen interpretation:** Pass `UTF8(S)` as the Argon2 salt while retaining `S` inside `I`.  
**Reason:** This is deterministic and gives the paper's account salt a direct Argon2 role without altering equation (1).  
**Security/behavior consequence:** `S` influences derivation twice; another interpretation produces incompatible passwords.  
**Classification:** Paper ambiguity.

## 5. 128-bit salt claim versus printed example

**Question:** Is `A9F3C67D8B4E1290` actually 128 bits?  
**Relevant paper statement:** Page 32 calls that hexadecimal example 128-bit.  
**Why it is ambiguous:** Sixteen hex digits decode to 64 bits, not 128 bits.  
**Chosen interpretation:** Follow the textual requirement and generate 16 random bytes encoded as 32 hex characters.  
**Reason:** The prose explicitly states 128-bit; the example appears truncated or mislabeled.  
**Security/behavior consequence:** Production account salts are twice the decoded length of the shown example.  
**Classification:** Paper inconsistency.

## 6. Hidden/copy-only wording versus visible Fig. 2 result

**Question:** Should the generated password be displayed?  
**Relevant paper statement:** III-C says it is not immediately revealed and can be copied; Fig. 2 visibly shows a password.  
**Why it is ambiguous:** Prose and screenshot conflict.  
**Chosen interpretation:** Display only bullets and provide Copy Password.  
**Reason:** Prefer the detailed security description.  
**Security/behavior consequence:** The password still exists transiently in the browser for clipboard use but is not visually exposed.  
**Classification:** Paper ambiguity.

## 7. Character-set wording

**Question:** Are symbols part of the output alphabet?  
**Relevant paper statement:** Fig. 1 says “Alphanumeric, Symbols”; III-C's worked procedure maps to `A-Z`, `a-z`, `0-9`.  
**Why it is ambiguous:** The overview is broader than the detailed mapping.  
**Chosen interpretation:** Exact alphanumeric ordering `ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789`.  
**Reason:** Prefer the detailed algorithm.  
**Security/behavior consequence:** Version 1 cannot satisfy symbol-required site policies.  
**Classification:** Paper ambiguity.

## 8. OTP digit count

**Question:** How many digits does the OTP contain?  
**Relevant paper statement:** None.  
**Why it is ambiguous:** Only mobile OTP delivery is specified.  
**Chosen interpretation:** Six decimal digits generated with `secrets`.  
**Reason:** Simple SMS-style development behavior.  
**Security/behavior consequence:** Defines a one-million-value code space.  
**Classification:** Engineering implementation choice.

## 9. OTP expiration

**Question:** When does an OTP expire?  
**Relevant paper statement:** None.  
**Why it is ambiguous:** No lifetime is supplied.  
**Chosen interpretation:** Five minutes and single-use after successful verification.  
**Reason:** A bounded transient implementation is needed.  
**Security/behavior consequence:** Expired codes must be reissued.  
**Classification:** Engineering implementation choice.

## 10. OTP retry behavior

**Question:** How many incorrect attempts are allowed?  
**Relevant paper statement:** None.  
**Why it is ambiguous:** No counter or lockout appears.  
**Chosen interpretation:** No explicit retry limit; incorrect attempts remain possible until expiry or replacement.  
**Reason:** Avoid inventing an advanced rate/lockout policy in the baseline.  
**Security/behavior consequence:** Online guessing is limited only by OTP lifetime and deployment-level controls.  
**Classification:** Engineering implementation choice preserving an omission.

## 11. SMS provider

**Question:** Which SMS service sends OTPs?  
**Relevant paper statement:** Only delivery to the registered mobile phone is stated.  
**Why it is ambiguous:** No vendor/API is identified.  
**Chosen interpretation:** `OTPProvider` abstraction; terminal-only development provider; empty real-provider boundary.  
**Reason:** Keeps the application runnable without credentials and avoids attributing a vendor to the authors.  
**Security/behavior consequence:** Development mode is not real SMS deployment.  
**Classification:** Engineering implementation choice.

## 12. Text encoding

**Question:** How are concatenated characters converted to Argon2 bytes?  
**Relevant paper statement:** None.  
**Why it is ambiguous:** Argon2 consumes bytes.  
**Chosen interpretation:** UTF-8.  
**Reason:** Deterministic and broadly supports user-entered text.  
**Security/behavior consequence:** Other encodings generate different passwords.  
**Classification:** Engineering implementation choice.

## 13. Original software stack

**Question:** Which exact software stack implemented the prototype?  
**Relevant paper statement:** Page 32 says screenshots are from a password manager implemented in Python.  
**Why it is ambiguous:** GUI framework, database, persistence library, OTP provider, and deployment architecture are not identified.  
**Chosen interpretation:** React + Vite, Python FastAPI, and SQLite for both Version 1 and Version 2.  
**Reason:** One shared stack controls framework-related variables so the comparison focuses on security design.  
**Security/behavior consequence:** The baseline reproduces algorithms/workflows, not an undocumented environment.  
**Classification:** Engineering implementation choice.

## 14. Password-length persistence

**Question:** Is `L` stored with the account?  
**Relevant paper statement:** `L` is specified by the user and defaults to 10; storage is not described.  
**Why it is ambiguous:** Regeneration requires the same `L`, but the database fields are not enumerated.  
**Chosen interpretation:** Persist `L` as non-secret metadata for each account, defaulting to 10. Selecting an account restores its value, and generating with a new value updates it.  
**Reason:** Deterministic regeneration requires the original `L`; retaining it prevents accidental password changes and avoids making the user remember account-specific lengths.  
**Security/behavior consequence:** The database reveals password length but not the generated password. Legacy accounts whose historical lengths were never stored migrate to 10 because their previous values cannot be recovered.  
**Classification:** Engineering usability choice resolving a paper ambiguity.

## 15. Conflicting derivation order

**Question:** Is the order `U,D,M,S` or `M,U,D,S`?  
**Relevant paper statement:** Equation (1) and the worked example use `U||D||M||S`; IV-G later prints `H(master || uid || domain || salt)`.  
**Why it is ambiguous:** Both occur in the same paper.  
**Chosen interpretation:** `U||D||M||S`.  
**Reason:** It is the formal equation and worked input.  
**Security/behavior consequence:** The alternative order generates incompatible passwords.  
**Classification:** Paper contradiction.

## 16. Worked-example hash and password

**Question:** Can the printed values be reproduced?  
**Relevant paper statement:** Page 32 gives `H` and `P` for the sample inputs.  
**Why it is ambiguous:** No tested Argon2 interpretation matched `H`, and applying the shown conversion to that `H` does not yield `P`.  
**Chosen interpretation:** Do not hard-code either value; test reproducible properties and document actual results.  
**Reason:** Fabricating agreement would invalidate the research baseline.  
**Security/behavior consequence:** Implementations cannot claim byte compatibility with the paper's vector.  
**Classification:** Reproducibility failure/paper inconsistency.

## 17. Fig. 2 caption and controls

**Question:** Does Fig. 2 show registration, login, add-account, or generation?  
**Relevant paper statement:** The caption calls it “Registration page and Add account and Generate password page,” while the left screenshot title is “Login” and the right pane combines account/generation controls.  
**Why it is ambiguous:** Labels and caption do not align.  
**Chosen interpretation:** Implement separate registration/login stages and a combined account/generation workspace.  
**Reason:** Makes all described workflows genuinely operable while retaining approximately the shown fields.  
**Security/behavior consequence:** Visual layout is a clean web interpretation rather than pixel-for-pixel reconstruction.  
**Classification:** Paper/UI ambiguity.

## 18. Session transport and lifetime

**Question:** How is an authenticated session maintained?  
**Relevant paper statement:** None.  
**Why it is ambiguous:** The prototype architecture is undocumented.  
**Chosen interpretation:** Random bearer token containing only a user reference and expiry in server-process memory for 30 minutes; React holds the token only in component state. `M` is never part of the session.  
**Reason:** Supports multi-step authenticated use without retaining the generation secret.  
**Security/behavior consequence:** Refreshing the frontend or restarting the backend requires login; every generation already requires fresh entry of `M`.  
**Classification:** Engineering implementation choice.

## 19. Exact duplicate account entries

**Question:** May the same user add the identical `(U, D)` pair more than once?  
**Relevant paper statement:** III-B says an account is identified by user ID and domain and receives a unique salt, but it does not define duplicate handling.  
**Why it is ambiguous:** Re-adding an identical pair would create another salt and therefore another password for what appears to be the same external account.  
**Chosen interpretation:** Reject an exact duplicate `(owner, U, D)` while allowing different usernames on the same domain and the same username on different domains.  
**Reason:** This is a minimal data-integrity rule that prevents accidental duplicate identities without adding derivation inputs or normalizing domains.  
**Security/behavior consequence:** Exact string variants such as different capitalization remain distinct because Version 1 intentionally does not normalize.  
**Classification:** Engineering implementation choice.

