from pathlib import Path

source = Path(r'C:\Users\mohan sai praneeth\Downloads\rootkey-manager-project-2026-10-23\report\revised_20261024\.build\build_report.py')
dest = Path(__file__).resolve().parent / 'build_report.py'
code = source.read_text(encoding='utf-8')

def change(old, new):
    global code
    assert old in code, old[:150]
    code = code.replace(old, new)

change("ROOT = Path(__file__).resolve().parents[3]", "ROOT = Path(r'C:\\Users\\mohan sai praneeth\\Downloads\\rootkey-manager-project-2026-10-23')")
change("DOCX = OUT / 'Password_Manager_Project_Report.docx'", "DOCX = OUT / 'ICS_Password_Manager_Project_Report.docx'")
change("WORK / 'assets/v1-registration.png'", "ROOT / 'report/revised_20261024/assets/v1-registration.png'")
change("WORK / 'assets/v1-generation.png'", "ROOT / 'report/revised_20261024/assets/v1-generation.png'")
change('10.1109/ICSCSA69397.2026.11708555', '10.1109/ICSCSA69367.2026.11708555')
change("figure('evaluation/workflow_slide/output/Improved_Workflow_Reset_Five_Steps_1.png', 'Improved implementation workflows for setup, normal login and adding an account. Database labels describe a user-facing save step. [8, 11]', 6.35)", "figure('report/assets/diagrams/setup-login.png', 'Root creation and normal login in the implemented browser-local design. Encrypted root wrappers and browser key material persist in IndexedDB. [8, 11]', 6.35)")
change("figure('evaluation/workflow_slide/output/Improved_Workflow_Reset_Five_Steps_2.png', 'Website-password generation, recovery-based Master Password reset and current website-password-change behavior. [8, 11]', 6.35)", "figure('report/assets/diagrams/recovery-generation.png', 'Implemented recovery and website-password derivation. Recovery re-encrypts the same root and requires the existing recovery ciphertext. [8]', 6.35)")
change("The new password is collected in the reset form; the diagram presents the conceptual recovery and re-protection sequence.", "The new password is collected in the reset form; the diagram presents recovery followed by re-protection.")
change("p('The report presents the paper, both local implementations, their workflows, implementation screenshots and the measured comparison. It separates implemented behavior from proposed future improvements.')", "p('The report follows the final presentation and covers the paper, both implementations, their workflows, screenshots and measured comparison. Conceptual steps in the presentation are distinguished from capabilities verified in the code. All evaluation data are synthetic. [7-11]')")

insert_status = '''page('5 Workflow scope and implementation status')
h('Workflow scope and implementation status')
p('Slides 6 and 7 of the supplied final presentation describe the intended workflows. The stable-root design is implemented, but some steps describe a broader design than the current interface supports. The distinctions below keep the report consistent with the actual application. [8, 11]')
table('Presentation workflows and verified implementation', ['Workflow statement', 'Current implementation', 'Consequence'], [
    ['Encrypted root stored in the database', 'Primary and recovery wrappers are in browser IndexedDB. Backend SQLite stores registration and TOTP records.', 'The server cannot reconstruct a deleted browser vault.'],
    ['Change MP using a registered device or recovery code', 'App.reset requires the recovery code and existing recovery wrapper. Enabled TOTP is checked first in the normal UI.', 'A separate old-MP or registered-device change route remains proposed.'],
    ['Change site password creates a new salt', 'App.save retains prior.salt for an existing entry. Saving unchanged settings reproduces the same output.', 'Explicit salt rotation is an intended workflow, not an implemented action.'],
    ['Device key participates in HKDF', 'A browser CryptoKey dk unwraps the random secret kd. The secret kd is the HKDF salt.', 'Browser key storage and the derivation secret have distinct roles.']], [1.65, 2.8, 2.0], 10)
h('Why root continuity works')
p('For fixed account settings A, write the generated password as P = F(R, A). Recovery changes the primary ciphertext, device material and AuthSalt while preserving R. Consequently F(R, A) remains the same. The property depends on preserving both R and the exact account inputs, including domain, username, salt and policy. It is demonstrated by the 20-account reset experiment rather than inferred from a screen label. [8, 10]')
h('Availability and recovery boundary')
p('The recovery code is a high-entropy secret, not a backup of the vault. It must be used with the saved recovery ciphertext and account records. Deleting browser data can remove those prerequisites even when backend registration still exists. Root loss and metadata loss are therefore separate availability risks. TOTP is checked by the normal interface but does not enter the root-encryption key derivation. [8]')

'''
change("page('6 Proposed implementation')", insert_status + "page('6 Proposed implementation')")

insert_setup = '''page('6 Experimental setup and storage design')
h('Experimental setup and storage design')
p('The proposed implementation is the Rootkey React and Node application accompanying the final presentation. The baseline is the separate frozen Version 1 React and FastAPI implementation. The comparison does not substitute the different FastAPI-based improved application elsewhere in the workspace. The evaluation records identify both source directories. [7-9]')
table('Persistence and trust boundaries', ['Location', 'Stored material', 'Security boundary'], [
    ['Browser users store', 'Email, salts, primary and recovery root ciphertexts, encrypted device secret', 'Root confidentiality depends on MP plus device material or on the recovery code.'],
    ['Browser deviceKeys store', 'Non-extractable AES-GCM CryptoKey dk', 'Raw export is disabled, but permitted origin code can invoke key operations.'],
    ['Browser entries store', 'Domain, username, salt, policy, identifiers and dates', 'Metadata are plaintext and required for deterministic regeneration.'],
    ['Backend SQLite', 'Account registration, encrypted TOTP seeds and attempt counters', 'No copy of the browser root vault is stored here.'],
    ['Adjacent backend key file', 'Raw 32-byte TOTP encryption key', 'The whole directory exposes the key and its encrypted seeds.']], [1.4, 2.4, 2.65], 10)
h('Controlled experimental procedure')
p('The retained evaluation ran on an Intel Core i5-13450HX with 15.71 GiB RAM and Windows 11. V1 used Python 3.13.7 with native argon2-cffi; V2 used Node 24.11.0 and Chrome 155 with the actual browser WASM and Web Crypto functions. Each timing configuration used three warmups followed by 30 measured repetitions. The main run started at 02:45 IST on 24 October 2026; the output-quality supplement started at 03:26 IST. [9, 10]')
p('Tests used isolated synthetic databases and browser profiles. Functional checks compare exact generated values and root equality; the report publishes only aggregate outcomes. Saved CSV rows supply latency statistics, while dedicated backend tests exercise TOTP behavior. No real-user passwords, external password-leak corpus or live-site password changes were used. [9, 10]')
p('The four current V2 source files main.tsx, crypto.ts, db.ts and server.mjs match their recorded post-evaluation SHA-256 hashes. The following results therefore describe those retained implementations. No experiments were rerun to prepare this report. [8-10]')

'''
change("page('6 Proposed screenshots access and generation')", insert_setup + "page('6 Proposed screenshots access and generation')")

insert_dashboard = '''page('6 Vault and authenticator screenshots')
h('Vault and authenticator setup')
figure('report/assets/screenshots/06-dashboard.png', 'Improved vault with synthetic website accounts and root-key status. This capture illustrates the interface, not measured security strength. [8, 20]', 5.7)
figure('report/assets/screenshots/03-totp-setup-detail.png', 'Optional authenticator enrollment. The retained report capture hides the QR and setup secret; these values must remain private. [8, 20]', 5.8)

'''
change("page('7 Evaluation setup and operation results')", insert_dashboard + "page('7 Evaluation setup and operation results')")

change("The retained experiments ran on Windows 11", "The retained experiments ran on 24 October 2026 IST on Windows 11")
change("No previous-primary-key or registered-device-only reset route is implemented.", "The implemented reset path requires the recovery code; a separate route using the previous primary encryption key is not implemented.")
change("The browser key dk and device secret kd are different values.", "The browser key dk and device secret kd are different values; the conceptual K_D notation in the presentation corresponds to the latter.")
change("Improved-version retained captures: report/assets/screenshots/01-sign-in.png, 02-add-account-detail.png, 04-security-detail.png and 05-recovery-form.png.", "Improved-version retained captures: report/assets/screenshots/01-sign-in.png, 02-add-account-detail.png, 03-totp-setup-detail.png, 04-security-detail.png, 05-recovery-form.png and 06-dashboard.png.")
change("presentation/ICS_Password_Manager_Final_7_Slides_Updated.pptx and evaluation/workflow_slide/output/Improved_Workflow_Reset_Five_Steps.pptx. Workflow context and figure sources; implementation claims checked against references 7-10.", "presentation/ICS_Password_Manager_Final_7_Slides_Updated.pptx, supplied final seven-slide deck, and report/assets/diagrams. The final slide states fresh salt creation and two MP-change verification routes. Their implementation status is explicitly distinguished in Section 5. Implementation claims are checked against references 7-10.")
change("https://nodejs.org/api/crypto.html ; https://nodejs.org/api/sqlite.html", "https://nodejs.org/docs/latest-v24.x/api/crypto.html ; https://nodejs.org/docs/latest-v24.x/api/sqlite.html")
change("'https://www.uvicorn.org/'", "'https://www.uvicorn.org/'") if "'https://www.uvicorn.org/'" in code else None
# Eliminate claims that all linked tool websites were consulted successfully.
change("The external specifications and software references were consulted on 24 October 2026.", "External specifications were checked on 24 October 2026. Software links identify the projects used; installed versions come from the retained package and environment files.")
dest.write_text(code,encoding='utf-8')
print(dest)
