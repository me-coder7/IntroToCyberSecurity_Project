# Run ICS_Project on another laptop

These instructions use **Windows Command Prompt (cmd.exe)**. This package contains
the source, research documents and existing benchmark/presentation artifacts. It
excludes the sender's credentials, accounts, databases, encryption keys and installed
dependencies. Create a new account on your own laptop.

Start with **Version 2**. Version 1 is the frozen research baseline; its separate
instructions are in `version_1/README.md`.

## 1. Install prerequisites and extract

- Install 64-bit Python 3.11 or newer; select **Add Python to PATH** during setup.
- Install Node.js 22.12 or newer (Node 24 was used for validation); npm comes with it.
- Internet access is needed for the first dependency installation.
- Extract the ZIP completely. Do not run the project from inside the ZIP viewer.

Open Command Prompt and check:

```bat
python --version
node --version
npm --version
```

If a command is missing, install that prerequisite and open a new Command Prompt.
If Windows opens the Store for `python`, try `py --version`; use `py` in place of
`python` for the virtual-environment creation command below.

## 2. Install dependencies once

Change to the extracted **ICS_Project** folder (the folder containing this file).
Replace the example path with the actual extraction path:

```bat
cd /d "C:\Users\YOUR_NAME\Downloads\ICS_Project"
python -m venv version_2\backend\.venv
version_2\backend\.venv\Scripts\python.exe -m pip install -r version_2\backend\requirements-dev.txt
cd version_2\frontend
npm ci
```

Run each command separately and stop if it reports an error. The backend install
includes the app and test dependencies; the frontend lockfile pins npm dependencies.
Installation does not require Twilio credentials. You do not need to activate the
Python environment when using the full executable paths below.

## 3. Start the backend (terminal 1)

Open a Command Prompt at the extracted ICS_Project folder:

```bat
cd /d "C:\Users\YOUR_NAME\Downloads\ICS_Project"
version_2\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir version_2\backend --host 127.0.0.1 --port 8002 --no-access-log
```

Keep this terminal open. The application creates its own local database and
development SMS-factor key at first startup. Keep both private and together for
future access to your own SMS demo accounts.

## 4. Start the frontend (terminal 2)

Open a second Command Prompt:

```bat
cd /d "C:\Users\YOUR_NAME\Downloads\ICS_Project\version_2\frontend"
npm run dev
```

Keep both terminals running. Open **http://localhost:5174** in your browser.
Use `localhost` consistently; WebAuthn is configured for that origin and RP ID.
The backend health check is **http://127.0.0.1:8002/api/health**.
Press Ctrl+C in each terminal to stop the servers. On later runs, repeat only
sections 3 and 4; dependency installation is a one-time setup unless files change.

## 5. Register and try the demo without paid SMS

1. Click Register, enter a new user identifier, and choose/confirm a master password
   of at least 12 characters. Continue to device registration.
2. Choose **Mobile SMS OTP — Fallback**. The default configuration displays
   **DEVELOPMENT OTP MODE**. No actual SMS is sent in this mode.
3. Enter a correctly formatted phone number (for India: country code `+91` and the
   10-digit mobile number), then click Send OTP once.
4. Read the random six-digit code from **your backend terminal**, enter it in the
   app and click Verify OTP. The resend countdown decreases automatically.
5. “Phone verified” means that step succeeded. Continue with
   **Generate & encrypt 256-bit R**. Save the recovery kit privately, acknowledge
   that it is saved, then click **Open accounts**.
6. Add a website account and generate a password. For a research demo, use made-up
   account metadata. Keep your master password and recovery kit private.
7. To log in later, choose **SMS OTP** under Unlock Using, use the same identifier
   and master password, request/read/verify a fresh terminal OTP, then click
   **Verify device & unlock**. Verifying the OTP alone does not unlock the vault.

Development OTP is a local demonstration. Actual phone possession is not verified
in this mode. The sender's old accounts are deliberately absent from this package.

## Optional: real SMS using your own Twilio account

The sender's Twilio account is not included. To enable actual SMS:

1. Stop the backend. From the extracted ICS_Project folder, run:

   ```bat
   copy version_2\backend\.env.example version_2\backend\.env
   notepad version_2\backend\.env
   ```

   Do this copy only when `.env` does not already exist; otherwise edit your
   existing file and preserve its encryption key.
2. Set `V2_OTP_PROVIDER=twilio`. Fill in your own `TWILIO_ACCOUNT_SID`,
   `TWILIO_AUTH_TOKEN`, and `TWILIO_VERIFY_SERVICE_SID`. Use a six-digit Verify
   Service configuration. Never put credentials in frontend files or `.env.example`.
3. Set `V2_SMS_FACTOR_KEY` to a persistent random 32-byte base64url key. **If you
   already created development SMS accounts, preserve their existing key** using
   the migration instructions in `version_2/AUTHENTICATION_METHODS.md`; do not
   generate a replacement key for those accounts. For a fresh installation with
   no existing SMS accounts, generate a new key locally:

   ```bat
   version_2\backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

   Paste it into your private `.env`; do not share the key. Keep it stable across
   restarts. A database backup alone cannot restore the server-assisted SMS factor.
4. Follow Twilio trial-recipient verification, account and destination restrictions.
   Your own account may incur provider charges; terminal OTP requires none.
5. Restart the backend, refresh the browser, confirm **REAL SMS MODE**, and request
   one code. Enter the received code only in the app, then complete registration
   or login. Delivery can be delayed; successful request acceptance is not proof
   of delivery.

## Optional: Secure PRF passkey mode

Choose Passkey / Phone during registration only with a browser/authenticator that
actually supports WebAuthn PRF. A Google Authenticator rotating-code entry is a
different mechanism and does not provide PRF. A browser passkey QR is handled by
the phone's passkey interface, not the OTP scanner in Google Authenticator. Actual
support must be checked by the app; scanning a QR alone does not prove support.
If unavailable, use the explicitly labelled SMS development demo above.

## Troubleshooting

- **Port 8002 / WinError 10048:** another backend is already running. Use that
  existing instance or stop your earlier instance with Ctrl+C before starting a
  new one. Do not start duplicate servers.
- **Port 5174 is in use:** stop your earlier frontend with Ctrl+C and retry.
- **Cannot connect / invalid response:** keep both terminals open; check the
  backend health URL and read startup errors. Install requirements using the
  same `.venv\Scripts\python.exe` used to launch the server.
- **No SMS arrives in development mode:** expected; read the backend terminal.
- **Expired ceremony/code:** refresh, start the flow again and request a new code.
  Complete verification promptly; the local ceremony expires after five minutes.
- **Identifier not found:** register a new local account first. The sender's
  database is not included.
- **Phone verified, but still on the page:** continue with Generate & encrypt
  256-bit R at registration, or Verify device & unlock at login.
- **Passkey QR fails:** use localhost and check compatible PRF support; see
  `version_2/WEBAUTHN_PRF_NOTES.md`.

## Research files and optional tests

Existing reports/graphs describe the recorded source-machine measurements; they
are not measurements of your laptop. To run new experiments, follow
`version_2/benchmarks/README.md`; benchmark dependencies are separate.

From the extracted ICS_Project folder, optional basic checks:

```bat
version_2\backend\.venv\Scripts\python.exe -m pytest version_2\backend\tests -q
cd version_2\frontend
npm test
npm run build
```

Full browser tests need Google Chrome and additional setup; see
`version_2/README.md`. No real SMS is sent by the automated tests.
