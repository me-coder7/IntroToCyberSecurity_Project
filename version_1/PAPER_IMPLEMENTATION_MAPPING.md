# Paper-to-Implementation Mapping

Page numbers refer to the printed proceedings pages 30-34 in `p-6.pdf`.

## Registration

**Paper concept:** Register with a mobile number, verify an OTP, then create a master password.  
**Paper section/page:** III-A Registration, page 31.  
**Paper statement/algorithm:** The mobile number is the sole authentication mechanism; after verification, the user creates a master password that is never stored.  
**Implementation file:** `backend/app/main.py`, `frontend/src/pages/AccessPage.jsx`.  
**Implementation function/component:** `request_registration_otp`, `verify_registration_otp`, `complete_registration`, `AccessPage`.  
**Interpretation used:** Three explicit API stages bind successful OTP verification to the same phone number before user creation. The UI asks the user to choose and remember `M`, clears it on completion, and never puts it in session state.  
**Deviation:** HTTP staging and a five-minute registration token are engineering choices.

## OTP

**Paper concept:** Send a one-time password to the registered mobile phone.  
**Paper section/page:** Proposed Scheme and III-A, pages 31-32.  
**Paper statement/algorithm:** OTP possession provides the additional authentication layer.  
**Implementation file:** `backend/app/services/otp_service.py`.  
**Implementation function/component:** `OTPService`, `DevelopmentOTPProvider`, `RealSMSProvider`.  
**Interpretation used:** Six random decimal digits, five-minute expiration, single-use on success, no explicit retry limit.  
**Deviation:** Digit count, lifetime, delivery adapter, and retry behavior are undocumented engineering choices.

## Master password

**Paper concept:** A master password is used for dynamic generation and is never stored or recoverable.  
**Paper section/page:** III-A, page 31; IV-F and V, page 33.  
**Paper statement/algorithm:** Mobile is the sole authentication means, while the master password is used only for dynamic generation.  
**Implementation file:** `backend/app/services/session_service.py`, `backend/app/main.py`, `frontend/src/pages/AccountsPage.jsx`.  
**Implementation function/component:** `SessionService.create`, `PasswordRequest`, `generate_account_password`, generation master-password input.  
**Interpretation used:** Login sessions contain only user ID and expiry. `M` must be entered for each generation/change request, exists only while that request is handled, and is cleared from the frontend field afterward. No database value can verify it.  
**Deviation:** A random in-memory bearer token and 30-minute session lifetime are engineering choices; requiring `M` per generation resolves the Fig. 2/login wording in favor of Sections III-A and III-C.

## Add account / U / D / S

**Paper concept:** Add an account using website user ID and domain; generate and store a unique account salt.  
**Paper section/page:** III-B, page 31.  
**Paper statement/algorithm:** Example values include `william757` and `axis.bank.in`; the salt is random and stored with account details.  
**Implementation file:** `backend/app/main.py`, `backend/app/database.py`, `frontend/src/pages/AccountsPage.jsx`.  
**Implementation function/component:** `add_account`, `Database.create_account`, `AccountsPage`.  
**Interpretation used:** Store exact user-entered strings and `secrets.token_hex(16)` (16 random bytes/128 bits). Permit multiple usernames on one domain, but reject an exact duplicate `(owner, U, D)` pair.  
**Deviation:** SQLite IDs, ownership foreign key, and exact-pair uniqueness are engineering data-integrity choices. Domain normalization is deliberately absent.

## I = U || D || M || S

**Paper concept:** Directly concatenate all four generation inputs.  
**Paper section/page:** III-C equation (1), page 31.  
**Paper statement/algorithm:** `I=U||D||M||S`.  
**Implementation file:** `backend/app/services/original_password_generator.py`.  
**Implementation function/component:** `construct_input`.  
**Interpretation used:** No separators or length prefixes; encode the final text as UTF-8.  
**Deviation:** UTF-8 is undocumented by the paper.

## Argon2 and parameters

**Paper concept:** Hash `I` with Argon2id.  
**Paper section/page:** III-C, page 32.  
**Paper statement/algorithm:** Argon2id, 64 MB memory, time cost 3, parallelism 2, output 256 bits.  
**Implementation file:** `backend/app/services/original_password_generator.py`.  
**Implementation function/component:** `derive_argon2_bytes`; constants prefixed `ARGON2_`.  
**Interpretation used:** 65,536 KiB, 3 iterations, 2 lanes, 32 raw bytes, Argon2 v1.3, `UTF8(S)` as the required API salt.  
**Deviation:** The API salt and version are not stated. See `ARGON2_REPRODUCTION_NOTES.md`.

## Password conversion

**Paper concept:** Repeatedly XOR an accumulator with `derived[i mod len] + i`, reduce modulo character-set size, and append.  
**Paper section/page:** Algorithm GeneratePassword, page 32.  
**Paper statement/algorithm:** Lines 1-9 of the printed pseudocode.  
**Implementation file:** `backend/app/services/original_password_generator.py`.  
**Implementation function/component:** `convert_bytes_to_password`.  
**Interpretation used:** Python integer XOR and modulo, raw Argon2 bytes, character order `A-Z`, `a-z`, `0-9`.  
**Deviation:** The paper's claimed sample password does not follow its own shown hash and algorithm.

## Password length

**Paper concept:** User-selected `L`; default 10 when omitted.  
**Paper section/page:** III-C equation (2), page 32.  
**Implementation file:** `backend/app/schemas.py`, `backend/app/database.py`, `backend/app/main.py`, `frontend/src/pages/AccountsPage.jsx`.  
**Implementation function/component:** `AccountCreate`, `PasswordRequest`, `password_length` column, add-account and generation length inputs.  
**Interpretation used:** Any positive integer; default 10; persist `L` per account; restore it on selection; update it when generation uses a different value.  
**Deviation:** Per-account persistence and API validation are engineering choices; the paper does not specify persistence or a maximum.

## Password display and copy

**Paper concept:** Do not immediately reveal the generated password; copy it. Fig. 2 visibly prints one.  
**Paper section/page:** III-C, page 32; Fig. 2, page 33.  
**Implementation file:** `frontend/src/pages/AccountsPage.jsx`.  
**Implementation function/component:** masked `password-result`, `copyPassword`.  
**Interpretation used:** Keep the returned value only in React memory, show bullets, and copy on request.  
**Deviation:** Browser clipboard API is an engineering mechanism.

## Password change

**Paper concept:** Generate a new salt, create a new password, and save the new salt.  
**Paper section/page:** III-D, page 32.  
**Implementation file:** `backend/app/main.py`, `backend/app/database.py`.  
**Implementation function/component:** `change_account_password`, `replace_account_salt`.  
**Interpretation used:** Replace `S1` immediately with `S2`, generate from `S2`, keep no history or rollback, and warn about updating the external service.  
**Deviation:** HTTP response and warning text are engineering UI choices.

## No password storage

**Paper concept:** Neither master nor website passwords are stored.  
**Paper section/page:** Abstract/page 30; III Proposed Scheme/page 31; IV-F/page 33.  
**Implementation file:** `backend/app/database.py`, `backend/app/tools/inspect_db.py`.  
**Implementation function/component:** `SCHEMA`, `inspect_database`.  
**Interpretation used:** SQLite stores only user/account metadata. Passwords exist only in memory and responses.  
**Deviation:** `created_at` is a non-security engineering convenience.

