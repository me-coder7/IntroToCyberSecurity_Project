from pathlib import Path
import csv, json, re, hashlib
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(r'C:\Users\mohan sai praneeth\Downloads\rootkey-manager-project-2026-10-23')
WORK = Path(__file__).resolve().parents[1]
OUT = WORK / 'output'
OUT.mkdir(parents=True, exist_ok=True)
DOCX = OUT / 'ICS_Password_Manager_Project_Report.docx'
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.2677), Inches(11.6929)
sec.top_margin, sec.bottom_margin = Inches(.82), Inches(.78)
sec.left_margin = sec.right_margin = Inches(.9)
sec.footer_distance = Inches(.35)
sec.different_first_page_header_footer = True
for name in ['Normal', 'Title', 'Subtitle', 'Heading 1', 'Heading 2', 'Heading 3', 'Caption', 'TOC Heading']:
    st = doc.styles[name]
    st.font.name = 'Times New Roman'
    st.font.color.rgb = RGBColor(0, 0, 0)
    st.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), 'Times New Roman')
normal = doc.styles['Normal']
normal.font.size = Pt(11.5)
normal.paragraph_format.line_spacing = 1.1
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.widow_control = True
doc.styles['Title'].font.size = Pt(25)
doc.styles['Title'].font.bold = True
doc.styles['Title'].paragraph_format.space_after = Pt(12)
doc.styles['Subtitle'].font.size = Pt(14)
doc.styles['Subtitle'].paragraph_format.space_after = Pt(12)
for name, size in [('Heading 1', 16), ('Heading 2', 12.5), ('Heading 3', 11.5)]:
    st = doc.styles[name]; st.font.size = Pt(size); st.font.bold = True
    st.paragraph_format.space_before = Pt(8 if name != 'Heading 1' else 0)
    st.paragraph_format.space_after = Pt(6 if name != 'Heading 1' else 10)
    st.paragraph_format.keep_with_next = True
doc.styles['Caption'].font.size = Pt(9.5)
doc.styles['Caption'].font.italic = True
doc.styles['Caption'].paragraph_format.space_after = Pt(7)
doc.styles['Caption'].paragraph_format.space_before = Pt(2)
for name in ['List Bullet', 'List Number']:
    doc.styles[name].font.name = 'Times New Roman'
    doc.styles[name].font.size = Pt(11.5)
    doc.styles[name].paragraph_format.space_after = Pt(4)
    doc.styles[name].paragraph_format.line_spacing = 1.05

def field(p, instruction, fallback=''):
    begin = OxmlElement('w:fldChar'); begin.set(qn('w:fldCharType'), 'begin')
    inst = OxmlElement('w:instrText'); inst.set(qn('xml:space'), 'preserve'); inst.text = instruction
    separate = OxmlElement('w:fldChar'); separate.set(qn('w:fldCharType'), 'separate')
    end = OxmlElement('w:fldChar'); end.set(qn('w:fldCharType'), 'end')
    p.add_run()._r.append(begin); p.add_run()._r.append(inst); p.add_run()._r.append(separate)
    if fallback: p.add_run(fallback)
    p.add_run()._r.append(end)

footer = sec.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
footer.add_run('Page ').font.size = Pt(10)
field(footer, ' PAGE ', '1')
settings = doc.settings.element
update = OxmlElement('w:updateFields'); update.set(qn('w:val'), 'true'); settings.append(update)
doc.core_properties.title = 'Root Key Based Deterministic Password Manager'
doc.core_properties.subject = 'Implementation and comparative evaluation'
doc.core_properties.author = 'P Mohan Sai Praneeth; T Chaitanya Naga Sai Pavan; K Srujan'
doc.core_properties.keywords = 'Argon2id, HKDF, AES-GCM, TOTP, password manager, root key'

pages, figures, tables = [], [], []
def p(text='', style=None, align=None):
    a = doc.add_paragraph(text, style)
    if align is not None: a.alignment = align
    return a
def h(text, level=2): return doc.add_paragraph(text, f'Heading {level}')
def page(label):
    if pages: doc.add_page_break()
    pages.append(label)
def bullet(text): return p(text, 'List Bullet')
def code(lines):
    for line in lines.splitlines():
        a = p(); a.paragraph_format.space_after = Pt(0); a.paragraph_format.line_spacing = 1
        a.paragraph_format.keep_with_next = True
        run = a.add_run(line); run.font.name = 'Consolas'; run.font.size = Pt(9)
    p().paragraph_format.space_after = Pt(0)
def eq(text):
    a = p(align=WD_ALIGN_PARAGRAPH.CENTER)
    a.paragraph_format.space_after = Pt(6)
    r = a.add_run(text); r.font.name = 'Cambria Math'; r.font.size = Pt(11)
def caption(text, keep=False):
    a = p(text, 'Caption'); a.paragraph_format.keep_with_next = keep; return a
def table(title, heads, rows, widths, size=10):
    tables.append(title)
    caption(f'Table {len(tables)}  {title}', True)
    t = doc.add_table(rows=1, cols=len(heads)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for col, w in zip(t.columns, widths): col.width = Inches(w)
    props = t._tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for side in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        e = OxmlElement('w:' + side); e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), '5'); e.set(qn('w:color'), 'D9D9D9'); borders.append(e)
    props.append(borders)
    margins = OxmlElement('w:tblCellMar')
    for side, val in [('top', 70), ('bottom', 70), ('left', 85), ('right', 85)]:
        e = OxmlElement('w:' + side); e.set(qn('w:w'), str(val)); e.set(qn('w:type'), 'dxa'); margins.append(e)
    props.append(margins)
    for ri, values in enumerate([heads] + list(rows)):
        row = t.rows[0] if ri == 0 else t.add_row()
        trpr = row._tr.get_or_add_trPr(); cant = OxmlElement('w:cantSplit'); trpr.append(cant)
        if ri == 0:
            repeat = OxmlElement('w:tblHeader'); trpr.append(repeat)
        for ci, value in enumerate(values):
            cell = row.cells[ci]; cell.width = Inches(widths[ci]); cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tcpr = cell._tc.get_or_add_tcPr(); shade = OxmlElement('w:shd')
            shade.set(qn('w:fill'), 'DCE7F3' if ri == 0 else ('F4F7FA' if ri % 2 == 0 else 'FFFFFF')); tcpr.append(shade)
            a = cell.paragraphs[0]; a.paragraph_format.space_after = Pt(1); a.paragraph_format.line_spacing = 1.02
            a.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if ci == 0 and len(str(value)) < 8: a.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = a.add_run(str(value)); run.font.name = 'Times New Roman'; run.font.size = Pt(size); run.bold = ri == 0
    a = p(); a.paragraph_format.space_after = Pt(1); a.paragraph_format.space_before = Pt(0); a.paragraph_format.line_spacing = .5
    return t
def figure(file, title, width=6.25):
    file = Path(file) if Path(file).is_absolute() else ROOT / file
    a = p(align=WD_ALIGN_PARAGRAPH.CENTER)
    a.paragraph_format.space_after = Pt(0); a.paragraph_format.space_before = Pt(2); a.paragraph_format.keep_with_next = True
    image = a.add_run().add_picture(str(file), width=Inches(width))
    image._inline.docPr.set('descr', title)
    figures.append({'file': str(file), 'caption': title})
    caption(f'Figure {len(figures)}  {title}')
def rows(file):
    return list(csv.DictReader((ROOT / file).open(encoding='utf-8-sig', newline='')))

page('Title and project team')
p('Root Key Based\nDeterministic Password Manager', 'Title')
p('Implementation and Comparative Evaluation', 'Subtitle')
p('Cyber Security Project Report', align=WD_ALIGN_PARAGRAPH.LEFT)
table('Project team', ['Name', 'Roll number'], [
    ['P Mohan Sai Praneeth', 'S20240010179'],
    ['T Chaitanya Naga Sai Pavan', 'S20240010237'],
    ['K Srujan', 'S20240010116']], [4.35, 2.1], 11.5)
p('24 October 2026')
h('Project summary')
p('This project implements and evaluates a password manager that regenerates website passwords instead of storing them. The existing approach follows the article A Two Factor Dynamic Password Scheme for Password Manager without Storing Passwords by S. Rajarajan, V. Vikash and K. Pival Harshita. It derives each password directly from the website user identifier, domain, Master Password and account salt. Our improved implementation introduces an independent random Root Key so a forgotten Master Password can be reset without changing existing website passwords. [1, 7, 8]')
p('The evaluation confirms that reset preserved all 20 tested website outputs. On the measured machine, a 20-password session took a mean of 3139.26 ms in Version 1 and 462.49 ms in Version 2, including one initial Version 2 unlock. The improved version had a slower initial unlock, so the benefit appears during repeated generation. Security depends on what an attacker obtains: a usable browser key or recovery code changes the protection boundary. TOTP replay, plaintext metadata and the absence of explicit Version 2 salt rotation remain limitations. [9, 10]')
p('The report follows the final presentation and covers the paper, both implementations, their workflows, screenshots and measured comparison. Conceptual steps in the presentation are distinguished from capabilities verified in the code. All evaluation data are synthetic. [7-11]')

page('Contents and notation')
h('Contents', 1)
# Exclude this heading from the generated contents.
doc.paragraphs[-1].style = doc.styles['TOC Heading']
toc = p(); field(toc, ' TOC \\o "1-1" \\h \\z \\u ', 'Contents are generated from the nine main report sections.')
h('Notation used in the report')
table('Key terms and notation', ['Symbol or term', 'Meaning'], [
    ['MP or M', 'Master Password entered by the user'],
    ['R', 'Independent random 256-bit Root Key in Version 2'],
    ['dk', 'Non-extractable browser AES CryptoKey that encrypts the device secret'],
    ['kd', 'Separate random 256-bit device secret used as the primary HKDF salt'],
    ['AuthSalt', 'Random salt for the Master Password Argon2id computation'],
    ['S', 'Per-account salt used for website-password derivation'],
    ['U and D', 'Website username or user identifier, and domain'],
    ['TOTP', 'Time-based one-time authenticator code used when enabled']], [1.35, 5.1], 10.5)
p('The browser key dk and device secret kd are different values; the conceptual K_D notation in the presentation corresponds to the latter. AuthSalt and the account salt S also serve different purposes. The backend TOTP seed is separate from all of these values. [8]')

page('1 Introduction')
h('1 Introduction', 1)
h('Background and motivation')
p('Users maintain accounts across communication, education, development and financial services. Remembering a strong, different password for every account is difficult. Reusing one memorable password means a leak at one service can affect access elsewhere. Password managers reduce this burden by retaining or regenerating the credentials needed for each service. The selected article explores deterministic generation as an alternative to retaining website-password entries in an encrypted vault. [1]')
p('In a deterministic manager, the same secret and the same account inputs reproduce the same output. Avoiding stored website passwords changes the representation of credentials, but the generation secret and account metadata still require protection. Losing the secret, salt or exact account settings can prevent regeneration of a password that remains registered at an external website.')
h('Importance in cyber security')
p('This topic brings together credential management, authentication, password-based key derivation, authenticated encryption and recovery. Each has a different role. Argon2id makes processing a guessed human password expensive. HKDF derives purpose-specific keys. AES-GCM protects confidentiality and detects modification of encrypted data. TOTP adds an application authentication check. Correctly separating these roles is important because an OTP is not a stable encryption key, and a non-extractable browser key does not establish protection against malicious code that can invoke it. [2-6]')
h('Problem statement')
p('The existing scheme includes the human Master Password directly in every website-password computation. Changing that password changes the generated outputs, while forgetting it prevents reconstruction. The project therefore asks how to retain deterministic password generation while supporting a Master Password reset that preserves the credentials already registered at websites. A second objective is to reduce repeated expensive KDF work during an unlocked session. [7, 8]')
h('Objectives')
bullet('Implement a reproducible baseline of the selected paper and document its assumptions.')
bullet('Use an independent random Root Key and a recovery wrapper to preserve existing website outputs across reset.')
bullet('Implement browser-local generation, optional authenticator-based TOTP and a browser device-key lifecycle.')
bullet('Compare correctness, latency, output policies, storage behavior and attacker-knowledge scenarios using synthetic data.')
bullet('Identify remaining limitations without claiming features or protection that the current code does not provide.')

page('2 Existing article and algorithm')
h('2 Overview of the Existing Article Tool and Technique', 1)
h('Selected article')
p('The selected article is A Two Factor Dynamic Password Scheme for Password Manager without Storing Passwords, published in the Proceedings of the 6th International Conference on Soft Computing for Security Applications, ICSCSA 2026, pages 30-34. The paper describes mobile-number registration with OTP, account-specific salts and dynamic generation of website passwords. Its detailed registration module uses the mobile number for access authentication and the Master Password for password generation. [1]')
h('Password generation methodology')
p('For a website identifier U, domain D, Master Password M and account salt S, the paper concatenates the inputs and applies Argon2id. It converts the resulting bytes into a password of requested length L using an accumulator and an alphanumeric alphabet. Identical inputs reproduce the same password. [1, 7]')
eq('I = UTF8(U || D || M || S)')
eq('H = Argon2id(I, account salt interpretation, parameters)')
eq('P = Convert(H, L)')
table('Baseline cryptographic configuration', ['Parameter', 'Value used by Version 1'], [
    ['Variant', 'Argon2id'], ['Memory', '65536 KiB, equivalent to 64 MiB'],
    ['Time cost', '3 iterations'], ['Parallelism', '2 lanes'],
    ['Derived output', '32 bytes, or 256 bits'],
    ['Account salt', '16 random bytes, stored as hexadecimal text'],
    ['Output alphabet', 'A-Z, a-z and 0-9; default length 10']], [2.0, 4.45], 10.5)
h('Conversion algorithm')
code('acc = 0\npassword = empty string\nfor i from 0 to L - 1:\n    acc = acc XOR (H[i mod len(H)] + i)\n    password += alphabet[acc mod len(alphabet)]\nreturn password')
p('The paper does not fully specify the separate Argon2 API salt or text encoding. Version 1 documents its choice: UTF-8 concatenation and UTF-8 bytes of the textual salt as the API salt. The printed worked example is not treated as an independently verified test vector. [7]')

page('2 Existing workflow and applications')
h('Working methodology and applications')
figure('report/assets/diagrams/paper-workflow.png', 'Paper approach workflow showing registration, per-account salt and on-demand generation. Adapted from the project presentation and article. [1, 11]', 6.25)
p('During registration, OTP verifies control of the supplied mobile number. After login, the user adds a website identifier and domain. The manager creates and retains an account salt. For generation, the user selects the account and supplies the Master Password. Argon2id and the conversion procedure produce the website password, which the user applies on the external website. [1, 7]')
figure('report/assets/screenshots/paper-prototype-excerpt.png', 'Published Python prototype reproduced from Figure 2 of the article. This is the authors\' prototype, not the local Version 1 interface. [1]', 5.8)
h('Advantages and suitable uses')
p('The method demonstrates repeatable credentials without retaining the generated website-password strings. Per-account salts separate account computations, and replacing a salt supports a new generated password. It is useful as an educational implementation of password KDFs, deterministic generation and authentication. Its use still depends on retaining the exact metadata and secret, and external websites must accept the generated password format. [1, 7]')

page('3 Existing implementation')
h('3 Implementation of the Existing Approach', 1)
h('Tools and technologies')
table('Local Version 1 implementation stack', ['Component', 'Actual implementation'], [
    ['Frontend', 'React 19.3.1, JavaScript, React Router 7.18.4 and Vite 8.3.4'],
    ['Backend', 'Python, FastAPI 0.119.0 and Uvicorn 0.37.0'],
    ['Cryptographic library', 'argon2-cffi 25.1.0 with its native Argon2 implementation'],
    ['Persistence', 'SQLite users and website_accounts tables'],
    ['Authentication', 'Six-digit development OTP and process-memory bearer sessions'],
    ['Dataset', 'Synthetic account identifiers, example domains, salts and test passwords']], [1.6, 4.85], 10.5)
h('Implementation methodology')
p('The baseline is located in Desktop/ICS_Project/version_1. Its original_password_generator.py implements construct_input, derive_argon2_bytes, convert_bytes_to_password and generate_password. The generator runs the configured Argon2id call for every output; it does not cache a Master Password key. Account creation generates a fresh salt, and the SQLite schema retains the account identifier, domain, salt and password length. It has no field for the Master Password or generated website password. [7]')
p('The FastAPI application separates OTP login from generation. SessionService creates temporary bearer tokens held in server process memory. After authentication, generation requests send the supplied Master Password to the backend for that operation. Registration prompts the user to choose it, but the frontend discards that entry and the registration request does not retain it. A later generation must receive the same remembered value to reproduce the original output. [7]')
h('Authentication and password change')
p('OTPService creates six-digit random codes with a five-minute lifetime and consumes a successful code. DevelopmentOTPProvider prints the code in the backend terminal; no working SMS delivery integration is configured. RealSMSProvider is an unimplemented integration boundary. No failed-attempt counter or lockout is implemented in this OTP service. The bearer session has a default lifetime of 30 minutes. [7]')
p('The Change and save action generates a fresh 16-byte salt, immediately replaces the previous salt in SQLite and generates a new password. There is no rollback history. The user must separately change the password at the external website. This is different from Version 2, whose current save path preserves the previous salt for an existing entry. [7, 8]')
h('Experimental setup')
p('The retained comparison imports the actual baseline generator and uses isolated synthetic SQLite records. UI figures on the next page show the actual React and FastAPI application with a separate demonstration database and a fresh browser profile. They illustrate the interface rather than provide new timing measurements. [7, 9, 20]')

page('3 Existing screenshots')
h('Screenshots of the local Version 1 implementation')
figure(ROOT / 'report/revised_20261024/assets/v1-registration.png', 'Local Version 1 registration page. OTP delivery uses the development terminal provider. Synthetic demonstration. [7, 20]', 6.1)
figure(ROOT / 'report/revised_20261024/assets/v1-generation.png', 'Local Version 1 account workspace after generation. The password is masked, and the Master Password must be supplied again for another operation. [7, 20]', 6.1)

page('4 Challenges and limitations')
h('4 Challenges and Limitations', 1)
p('The central limitation selected for improvement is the direct dependency of every site password on the Master Password. The baseline is deterministic, so a different Master Password generally gives a different output rather than recovering the password already registered at the website. The absence of a dedicated recovery mechanism makes this an availability problem as well as a usability problem. [1, 7]')
table('Challenges in the existing approach', ['Challenge', 'Observed mechanism', 'Practical impact'], [
    ['Forgotten Master Password', 'No independent root or recovery wrapper', 'Existing site passwords cannot be regenerated from metadata alone'],
    ['Master Password change', 'M directly enters each site derivation', 'All dependent website credentials may require updates'],
    ['Repeated KDF cost', 'Full Argon2id for every generation', 'Repeated use pays the expensive KDF cost repeatedly'],
    ['Offline verification', 'Known site password plus U, D and S can check an M guess', 'Weak human passwords remain susceptible to guessing'],
    ['OTP demonstration boundary', 'Terminal delivery and no failure counter', 'Does not establish deployed SMS or robust online attempt control'],
    ['Salt replacement', 'Old salt is replaced immediately', 'External update failure can leave the manager out of sync'],
    ['Metadata and encoding', 'Plaintext metadata and concatenation without separators', 'Privacy exposure and ambiguous field boundaries']], [1.45, 2.35, 2.65], 10)
h('Why these challenges matter')
p('A user can remain able to authenticate with OTP yet be unable to reconstruct the correct website passwords after forgetting M. Authentication access and knowledge of the generation secret are different requirements. Similarly, the absence of stored password strings does not eliminate offline verification when an attacker also knows a generated output and the corresponding metadata. [7, 9]')
p('Salts provide distinct inputs and prevent simple reuse of precomputed work. Once a salt is available from stored metadata, it is not additional secret entropy for guessing M. The article\'s qualitative entropy discussion must therefore not be interpreted as a guarantee of brute-force resistance after metadata disclosure. [1, 2]')
p('The project does not claim that conventional encrypted vaults are inherently insecure or that dynamic generation solves every credential-management problem. Both designs retain sensitive runtime state and depend on a trustworthy endpoint. The proposed change targets continuity during reset and the cost of generating several passwords after unlock.')

page('5 Proposed design')
h('5 Proposed Approach', 1)
h('Selected improvement')
p('The improved design separates the generation secret from the human Master Password. It creates an independent random 256-bit Root Key R. The Master Password protects access to R through a primary encrypted wrapper. An independent recovery code protects a second encrypted wrapper of the same R. Website passwords depend on R and account inputs, so a successful reset can change the primary protection without changing existing outputs. [8]')
h('Actual key hierarchy')
eq('KMP = Argon2id(MP, AuthSalt)')
eq('Kenc = HKDF-SHA256(KMP, salt = kd, primary context, 32 bytes)')
eq('Cprimary = AES-256-GCM(Kenc, R, primary AAD)')
eq('Krec = HKDF-SHA256(recovery code bytes, recovery salt, recovery context, 32 bytes)')
eq('Crecovery = AES-256-GCM(Krec, R, recovery AAD)')
p('App.signup creates R, a separate 32-byte random device secret kd, a 16-byte AuthSalt, a 16-byte recovery salt and a 32-byte recovery code. A non-extractable browser CryptoKey dk encrypts kd. The primary HKDF uses kd as a secret salt; it does not take the CryptoKey object dk directly. This distinction corrects the abbreviated device-key notation in the conceptual workflow descriptions. [8]')
p('The MP KDF is Argon2id with 65536 KiB of memory, time cost 3, parallelism 1 and 32-byte output. The lower parallelism differs from Version 1\'s value 2. AES-GCM uses a random 12-byte IV, a 128-bit authentication tag and user/purpose-bound associated data. HKDF uses SHA-256 and a separate context for primary and recovery protection. [8]')
h('Trust boundaries')
p('The browser performs MP processing, root decryption and website derivation. IndexedDB retains the encrypted vault and browser key. Node/Express handles account registration and optional TOTP using SQLite. The TOTP code is an application-flow check and supplies no cryptographic key material. Recovery requires the recovery code and the existing encrypted vault, plus the normal application\'s TOTP verification when enabled. The implemented reset path requires the recovery code; a separate route using the previous primary encryption key is not implemented. [8]')

page('5 Setup login and account workflow')
h('Account setup login and account creation')
figure('report/assets/diagrams/setup-login.png', 'Root creation and normal login in the implemented browser-local design. Encrypted root wrappers and browser key material persist in IndexedDB. [8, 11]', 6.35)
h('Account setup')
p('The user supplies an email address and Master Password. The application creates R and the browser device material, encrypts the root into primary and recovery wrappers, and saves the vault. The recovery code is shown once for the user to retain. Its 32 random bytes encode into 52 Base32 characters plus grouping hyphens. Signup starts with TOTP disabled and opens the new vault; authenticator enrollment is a separate optional action. [8]')
h('Normal login')
p('The application checks backend OTP status and verifies an authenticator code when enabled. It retrieves dk, unwraps kd, processes the entered MP and derives Kenc. Successful AES-GCM authentication recovers R into application memory. A missing browser key prevents this normal primary-unlock path and directs the user to recovery. Non-extractability limits raw export, but code with origin access can still invoke permitted key operations. [6, 8]')
h('Adding a website account')
p('The user enters a domain and username, selects length and character sets, and generates a preview before saving. A new account has a random 16-byte salt. The saved metadata and unlocked R allow later regeneration without entering the Master Password separately for each website. The app does not automatically update credentials at an external website. [8]')

page('5 Password and reset workflow')
h('Website generation and Master Password reset')
figure('report/assets/diagrams/recovery-generation.png', 'Implemented recovery and website-password derivation. Recovery re-encrypts the same root and requires the existing recovery ciphertext. [8]', 6.35)
p('passwordFor derives a site key with HKDF-SHA256 from R and account salt S. Length-prefixed contexts directly include the normalized domain and username. HMAC-SHA256 generates bytes, and rejection sampling maps them into the selected alphabet. Further HMAC blocks extend the stream if required. Policy controls length and allowed characters, but does not guarantee that every enabled character class occurs. [8]')
h('Reset pseudocode')
code('verify TOTP when enabled\nKrec = HKDF(decoded recovery code, stored recovery salt, recovery context)\nR = AES-GCM decrypt existing recovery wrapper with Krec\ncreate fresh AuthSalt, device secret kd and browser key dk\nKMP = Argon2id(new Master Password, AuthSalt)\nKenc = HKDF(KMP, kd, primary context)\nencrypt the same R with Kenc and wrap kd with dk\nsave new primary and device protection\nretain the existing recovery wrapper and account settings')
p('The new password is collected in the reset form; the diagram presents recovery followed by re-protection. Reset preserves R. In contrast, a website-password change must alter a derivation input or policy to change output. The current Version 2 save path retains an existing salt and has no explicit rotation or revision action. [8]')

page('5 Workflow scope and implementation status')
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

page('6 Proposed implementation')
h('6 Implementation of the Proposed Approach', 1)
p('The improved application uses React 18.3.1 and TypeScript with Vite 5.4.21 in the recorded environment. argon2-browser 1.18.0 runs the MP KDF in WebAssembly. Web Crypto performs AES-GCM and browser-key operations. The noble-hashes library supplies HKDF/HMAC-SHA256, and scure/base encodes recovery codes. The backend uses Node 24.11.0, Express 5.3.0, OTPAuth 9.5.2 and built-in node:sqlite in the recorded evaluation. Package declarations and installed versions are distinguished in the environment record. [8, 9, 13, 15-19]')
table('Code evidence for the implemented behavior', ['Source', 'Function or module', 'Behavior established'], [
    ['src/main.tsx', 'App.signup', 'Random root and device secret, two root wrappers, recovery-code display'],
    ['src/crypto.ts', 'passwordKey', 'Argon2id variant and exact MP KDF parameters'],
    ['src/crypto.ts', 'derive and seal', 'HKDF-SHA256 and AES-256-GCM root protection'],
    ['src/crypto.ts', 'deviceKey and deviceWrap', 'Non-extractable dk and AES-GCM protection of kd'],
    ['src/db.ts', 'openDb and deviceKeys', 'Browser IndexedDB stores and persisted CryptoKey'],
    ['src/main.tsx', 'App.signin and App.reset', 'Normal unlock and same-root recovery/reset'],
    ['src/crypto.ts', 'normDomain, pack, passwordFor', 'Domain handling, field encoding and site derivation'],
    ['src/main.tsx', 'App.save and EntryModal', 'Save behavior, retained salt and preview generation'],
    ['backend/server.mjs', 'validTotp, rateLimit, OTP routes', 'OTP setup, verification and attempt lockout']], [1.25, 2.0, 3.2], 10)
h('Persistence and sensitive values')
p('IndexedDB rootkey-manager-v1 contains users, entries and deviceKeys. R persists as two AES-GCM ciphertexts, not as a plaintext root field. Entries contain plaintext domain, username, salt and policy. dk persists as a structured-cloned non-extractable CryptoKey, while kd persists encrypted. The current stores do not retain MP, generated website passwords or the displayed recovery code. R remains in React state while unlocked; logout clears that state without a secure-erasure guarantee. [8, 9]')
p('SQLite in .local/auth.sqlite stores account registration, encrypted TOTP seeds and attempt counters. It is not the browser root vault. A raw AES key in the adjacent .local/otp-encryption.key file encrypts TOTP seeds. The implementation has no WebAuthn/passkey PRF, Twilio/SMS integration, encrypted account metadata, server pepper, AccountID-plus-Revision derivation or SMS root wrapper. [8]')
h('Verification scope')
p('The retained V2 lifecycle checks reuse the actual extracted App functions with evaluation state setters and an API stub reporting TOTP disabled. Separate tests invoke the actual backend TOTP handlers. Reset and persistence results therefore establish the tested cryptographic behavior, not complete UI-to-backend authorization or a broad penetration test. [9, 10]')

page('6 Experimental setup and storage design')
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

page('6 Proposed screenshots access and generation')
h('Implementation screenshots for access and generation')
figure('report/assets/screenshots/01-sign-in.png', 'Version 2 sign-in interface. The MP is processed locally to unlock the existing vault. [8, 20]', 6.1)
figure('report/assets/screenshots/02-add-account-detail.png', 'Account-creation dialog detail showing domain, username and password policy. Generate is required before saving. [8, 20]', 2.9)

page('6 Proposed screenshots security and recovery')
h('Implementation screenshots for security and recovery')
figure('report/assets/screenshots/04-security-detail.png', 'Security settings detail showing enabled TOTP and the browser device registration. The TOTP check supplies no encryption material. [8, 20]', 6.1)
figure('report/assets/screenshots/05-recovery-form.png', 'Recovery form using a recovery code and new MP. Existing encrypted vault data are required to recover the same root. [8, 20]', 6.1)

page('6 Vault and authenticator screenshots')
h('Vault and authenticator setup')
figure('report/assets/screenshots/06-dashboard.png', 'Improved vault with synthetic website accounts and root-key status. This capture illustrates the interface, not measured security strength. [8, 20]', 5.7)
figure('report/assets/screenshots/03-totp-setup-detail.png', 'Optional authenticator enrollment. The retained report capture hides the QR and setup secret; these values must remain private. [8, 20]', 5.8)

page('7 Evaluation setup and operation results')
h('7 Results and Analysis', 1)
h('Experimental setup and interpretation')
p('The retained experiments ran on 24 October 2026 IST on Windows 11 with an Intel Core i5-13450HX, 10 physical and 16 logical cores, and 15.71 GiB RAM. The recorded runtimes were Python 3.13.7, Node 24.11.0 and Chrome 155.0.8059.85. Timings use three warmups and 30 measured repetitions per configuration, sequential execution and no outlier removal. Native argon2-cffi and browser WASM are separate engines. [9]')
p('The 13 Argon2 sweep settings per engine vary memory from 16 to 256 MiB, time cost from 1 to 5 and lanes among 1, 2 and 4. Production settings remain unchanged. Operation comparisons use 20-character outputs, with the default V1 10-character operation measured separately. Crypto timings exclude human input, OTP verification, HTTP, UI rendering and browser startup. V2 unlock uses preloaded records/key; direct measured sessions include one unlock. [9]')
op = rows('evaluation/processed_results/operation_statistics.csv')
table('Measured operation latency in milliseconds', ['Operation', 'n', 'Mean', 'SD', 'P95'], [
    [x['operation'].replace('V1 default generation (10 chars)', 'V1 generation 10 chars').replace('V1 full generation (20 chars)', 'V1 generation 20 chars'), x['count'], f"{float(x['mean_ms']):.3f}", f"{float(x['std_ms']):.3f}", f"{float(x['p95_ms']):.3f}"] for x in op], [2.7, .4, 1.1, 1.1, 1.15], 10)
figure('evaluation/figures/04_v1_v2_operation_latency.png', 'Operation latency using the recorded native and browser runtimes. Logarithmic axis; error bars show sample SD. [9]', 6.1)
p('The 501.85 ms mean initial Version 2 unlock is slower than a single baseline generation. Its post-unlock generation is much cheaper because HKDF/HMAC replace repeated Argon2 work. The 0.137 ms mean is near browser timer resolution and is not an end-to-end user response time. [9]')

page('7 Session performance')
h('Performance across an unlocked session')
session = rows('evaluation/processed_results/session_statistics.csv')
session_map = {(x['version'], int(x['password_count'])): x for x in session}
table('Directly measured batch latency including one Version 2 unlock', ['Passwords', 'V1 mean ms', 'V2 mean ms', 'Repetitions per version'], [[n, f"{float(session_map[('V1', n)]['mean_ms']):.2f}", f"{float(session_map[('V2', n)]['mean_ms']):.2f}", 30] for n in [1,5,10,20]], [.8, 1.65, 1.65, 2.35], 10.5)
figure('evaluation/figures/05_session_password_count_vs_total_time.png', 'Session cost for directly measured batches. Version 2 includes one initial unlock in every batch; bars indicate sample SD. [9]', 6.25)
p('At one password, the measured baseline session is faster: 178.84 ms compared with 459.30 ms. At five passwords, Version 2 takes 457.70 ms compared with 858.41 ms. At twenty passwords, the means are 462.49 ms and 3139.26 ms, giving a measured ratio of approximately 6.79 in favor of Version 2 for this batch size. These are performance observations, not a numerical security score. [9]')
p('The operation and session experiments are separate phases, so a session\'s unlock-related mean need not equal the separately measured unlock mean. Browser/native differences, p=1 versus p=2, scheduling and run order limit architecture-only attribution. The evidence supports amortizing unlock cost over repeated use; it does not establish that Version 2 is faster for every operation or device. [9]')

page('7 Functional and attacker comparison')
h('Functional comparison and attacker knowledge')
table('Observed functional comparison', ['Property', 'Version 1', 'Version 2'], [
    ['Generation secret', 'Human MP enters every derivation', 'Independent random Root Key R'],
    ['MP change or reset', 'Different M changes outputs; no root reset', 'Same-root reset preserved 20 of 20 outputs'],
    ['Password persistence', 'Generated passwords not stored', 'Generated passwords not stored'],
    ['Deterministic reproduction', '80 comparisons, zero mismatches', '80 comparisons, zero mismatches'],
    ['Website-password change', 'Explicit new salt, no rollback', 'Existing salt retained; no rotation action'],
    ['Metadata confidentiality', 'Plaintext metadata', 'Plaintext metadata'],
    ['Primary authentication', 'Development random OTP login', 'MP unlock, browser key and optional TOTP']], [1.65, 2.4, 2.4], 10)
table('What additional attacker material enables', ['Material available', 'Observed capability', 'Boundary'], [
    ['V1 U, D, S and a leaked site password', 'A candidate MP can be checked', 'Requires a known output to verify guesses'],
    ['V2 encrypted records without usable dk or recovery code', 'Direct MP-to-root route unavailable in this model', 'Restricted logical dump excludes a usable browser key'],
    ['V2 records and usable dk', 'MP guesses can be verified by root decryption', 'Non-extractability does not prevent permitted key use'],
    ['Recovery code and recovery ciphertext', 'Directly recover R', 'No MP/device/TOTP needed by the offline crypto functions'],
    ['Backend SQLite and adjacent server key', 'Decrypt TOTP seeds', 'Does not by itself provide the browser root vault']], [2.35, 2.1, 2.0], 9.7)
p('The controlled guessing experiment used 1000 synthetic candidates with the correct one deliberately placed at position 100, and stopped on recovery. Complete measured rates were 6.410 guesses/s for V1 and 2.186 guesses/s for V2 with a usable device key. These are bounded local observations with different runtimes and verification work; they are not GPU estimates or proof of resistance to arbitrary weak passwords. [9]')
p('A full browser-origin compromise may invoke a stored CryptoKey or obtain the unlocked root. The restricted-record result must not be generalized to that stronger attacker. Recovery-code disclosure with its ciphertext is a separate high-impact route. [8-10]')

page('7 Authentication and storage security')
h('Authentication storage and tamper results')
p('The backend TOTP suite retained 30 outcomes: 27 met their expectations and three failed security expectations. TOTP uses a 20-byte random seed, HMAC-SHA1, six digits, a 30-second period and a verification window of plus or minus one step. Five failed attempts in 60 seconds trigger a five-minute lockout on the OTP verification routes. This is not an offline MP-guessing limiter. [8, 9]')
table('TOTP observations including security expectation failures', ['Check', 'Observed outcome', 'Interpretation'], [
    ['Valid current and adjacent-window tokens', 'Accepted', 'Expected configured behavior'],
    ['Two-step old or future and malformed tokens', 'Rejected', 'Input and window handling exercised'],
    ['Five failures and correct code during lockout', 'Lockout and HTTP 429', 'Recorded OTP middleware control'],
    ['Reuse successful current token', 'Accepted again', 'FAIL: no consumed-counter tracking'],
    ['OTP status authentication requirement', 'Status returned without session', 'FAIL: recorded authentication expectation'],
    ['Replace pending enrollment without session', 'Allowed', 'FAIL: missing session gate']], [2.2, 1.65, 2.6], 10)
table('Authenticated encryption tamper checks', ['Protected object', 'Mutations checked', 'Observed'], [
    ['Primary root wrapper', 'Ciphertext, IV and tag', 'All rejected'],
    ['Recovery root wrapper', 'Ciphertext, IV and tag', 'All rejected'],
    ['Device-secret wrapper', 'Ciphertext, IV and tag', 'All rejected'],
    ['Encrypted backend TOTP seed', 'Ciphertext, IV and tag', 'All rejected']], [2.25, 2.25, 1.95], 10)
p('All 12 modified-ciphertext cases were rejected; normal and restored ciphertext decrypted successfully. Wrong recovery codes and corrupted recovery ciphertext also failed without exposing an unlocked root. These tests exercise authenticated-decryption behavior, not a broad penetration test. [10]')
p('Logical persisted-record scans found no synthetic MP, plaintext root, generated site password or recovery-code marker in the current vault stores. Metadata remains plaintext. The backend AES key stored beside SQLite decrypted its TOTP seed, so encryption does not protect against theft of that whole directory. The scan does not establish absence from memory, clipboard, swap, disk residue or old backups. TOTP verification returns a boolean and is not cryptographically bound to offline root decryption. [8-10]')

page('7 Password quality and invariance')
h('Password output quality and reset invariance')
p('The final quality experiment generated 1000 V1 outputs and 120000 V2 outputs using the actual generators. V1 had 250 samples per length. V2 had 10000 samples per length and policy across three policies. The following table shows the baseline and the all-four-class V2 policy; the other V2 policies were lower-plus-digits and upper-plus-lower-plus-digits. [10]')
policy = rows('evaluation/tables/password_policy_compliance.csv')
sample_rows = [x for x in policy if x['Version']=='V1' or x['Policy']=='all_four_production_default']
table('Output length alphabet and character class presence', ['Version', 'Length', 'Samples', 'Length correct', 'Allowed alphabet', 'All enabled classes present'], [[x['Version'], x['Length'], x['Samples'], '100%', f"{float(x['Allowed Alphabet %']):.0f}%", f"{float(x['All Selected Classes Present %']):.2f}%"] for x in sample_rows], [.6,.6,.9,1.0,1.1,2.25], 9.7)
p('Both versions satisfied requested length and allowed alphabet for all sampled outputs. No duplicate appeared within a tested policy/length stratum. V2 length 10 is a crypto-function test below its normal UI minimum of 12. Samples share a V2 root and accounts across policy/length settings, so strata are not independent populations. Zero observed duplicates does not prove collisions impossible or establish entropy. [10]')
table('Correctness and continuity checks', ['Check', 'Recorded result'], [
    ['MP reset preserves R and existing site outputs', '20 of 20 outputs preserved; root fingerprint unchanged'],
    ['Old and new MP after reset', 'Old MP rejected; new MP unlock succeeded'],
    ['Deterministic comparisons', '80 per version; zero mismatches'],
    ['Fresh Chrome process using persisted vault', 'Stored CryptoKey usable and all 20 outputs matched']], [3.15, 3.3], 10)
p('Character-set flags allow an alphabet; they do not force each class to appear. At length 20, the all-four V2 policy produced all four classes in 89.06% of samples. This is a formatting limitation for websites that mandate each class, not a failed allowed-alphabet check. The tests also found V2 preview/save inconsistencies for leading/trailing username whitespace and domain renaming. The current save trims usernames and retains an existing salt, while preview can use different inputs. [8, 10]')
p('V1 permits three character classes, while the V2 policy displayed here permits four. Their class-presence percentages are descriptive and are not a ranking of cryptographic strength.')

page('8 Conclusion')
h('8 Conclusion', 1)
p('The project implemented the selected dynamic-password scheme and an improved root-key architecture. Both avoid persisting generated website-password strings and reproduce outputs from stable inputs. The baseline makes the human Master Password part of every website derivation. The improved version makes a random Root Key the generation secret and uses the Master Password to protect that root. [7, 8]')
p('The main objective was achieved in the tested recovery path. Reset recovered and re-encrypted the same R, preserved all 20 tested website passwords, rejected the old MP for subsequent normal unlock and accepted the new MP. A fresh browser process also recovered the persisted browser key and reproduced the expected outputs after normal sign-in. These results support continuity for unchanged account settings while the encrypted vault and recovery code remain available. [10]')
p('The repeated-use performance objective was also supported on the recorded machine. Version 2 incurred a slower initial unlock but generated subsequent passwords with inexpensive HKDF/HMAC work. For a directly measured 20-password batch, the means were 3139.26 ms for V1 and 462.49 ms for V2. Runtime, parameter and measurement differences prevent claiming a universal speed or security advantage. [9]')
p('The design does not eliminate endpoint compromise, recovery-code theft or metadata disclosure. Its current TOTP control belongs to the normal application flow and does not supply encryption key material. Replay acceptance, missing session gates on certain OTP routes, an adjacent backend seed-encryption key, preview/save inconsistencies and the absence of an explicit website-password rotation action remain material limitations. [8-10]')
h('Further work')
bullet('Add authenticated backend authorization for sensitive OTP actions and reject reuse of an accepted TOTP counter.')
bullet('Define an explicit website-password rotation action, including recovery or rollback if the external website update fails.')
bullet('Use one canonical set of inputs for preview and save, and add deterministic formatting for mandatory character-class policies.')
bullet('Design encrypted metadata, independent server-key management and a complete encrypted-vault backup procedure.')
bullet('Evaluate more devices and runtimes, end-to-end UI behavior and a broader endpoint threat model before production deployment.')
p('These items are future work, not capabilities of the current implementation. The implemented improvement is a recoverable, browser-local Root Key that separates credential continuity from the remembered Master Password.')

def ref(num, text):
    a = p(f'[{num}] {text}'); a.paragraph_format.space_after = Pt(9); a.paragraph_format.line_spacing = 1.05
    for r in a.runs: r.font.size = Pt(10.5)
    return a

page('9 References')
h('9 References', 1)
ref(1, 'S. Rajarajan, V. Vikash and K. Pival Harshita. A Two Factor Dynamic Password Scheme for Password Manager without Storing Passwords. Proceedings of the 6th International Conference on Soft Computing for Security Applications, ICSCSA 2026, pp. 30-34. DOI: 10.1109/ICSCSA69367.2026.11708555. Local article: p-6.pdf. https://doi.org/10.1109/ICSCSA69367.2026.11708555')
ref(2, 'A. Biryukov, D. Dinu, D. Khovratovich and S. Josefsson. Argon2 Memory-Hard Function for Password Hashing and Proof-of-Work Applications. RFC 9106, September 2021. https://www.rfc-editor.org/rfc/rfc9106')
ref(3, 'H. Krawczyk and P. Eronen. HMAC-based Extract-and-Expand Key Derivation Function HKDF. RFC 5869, May 2010. https://www.rfc-editor.org/rfc/rfc5869')
ref(4, 'M. Dworkin. Recommendation for Block Cipher Modes of Operation Galois Counter Mode GCM and GMAC. NIST SP 800-38D, November 2007. https://csrc.nist.gov/pubs/sp/800/38/d/final')
ref(5, 'D. M\'Raihi, S. Machani, M. Pei and J. Rydell. TOTP Time-Based One-Time Password Algorithm. RFC 6238, May 2011. https://www.rfc-editor.org/rfc/rfc6238')
ref(6, 'W3C. Web Cryptography API. W3C Recommendation, 26 January 2017. CryptoKey, structured cloning, AES-GCM and security considerations. https://www.w3.org/TR/2017/REC-WebCryptoAPI-20170126/')
ref(7, 'Project Version 1 source. Desktop/ICS_Project/version_1. backend/app/services/original_password_generator.py; otp_service.py; session_service.py; backend/app/main.py; database.py; config.py; frontend/src; package.json; requirements.txt; ARGON2_REPRODUCTION_NOTES.md. Local source reviewed 24 October 2026. Recorded commit: 3ed6cb99ad96dbf108f75b5e1e73676c6a3951e2.')
ref(8, 'Project Version 2 source. Downloads/rootkey-manager-project-2026-10-23. src/main.tsx; src/crypto.ts; src/db.ts; backend/server.mjs; package.json; package-lock.json; vite.config.ts. Current code reviewed 24 October 2026. Detailed behavior: evaluation/V2_IMPLEMENTATION_AUDIT.md.')
ref(9, 'Project reproducible evaluation. evaluation/EVALUATION_METHODOLOGY.md; EVALUATION_RESULTS.md; environment.json; benchmark_config.json; RUN_MANIFEST.json; VALIDATION_REPORT.json; raw_results; processed_results; figures; tables. Timings, controlled guessing and TOTP/storage results recorded 23-24 October 2026. Main reproduction entry point: evaluation/run_all_evaluations.py.')
ref(10, 'Project Password Output Quality and Invariance Evaluation. evaluation/PASSWORD_OUTPUT_QUALITY_METHODOLOGY.md; password_quality_config.json; RUN_MANIFEST_SUPPLEMENT_06.json; VALIDATION_REPORT_SUPPLEMENT_06.json; tables/password_output_quality_summary.csv; password_policy_compliance.csv; deterministic_reproducibility.csv; recovery_security_and_invariance.csv; authenticated_encryption_tamper_tests.csv; cold_restart_persistence.csv. Entry point: evaluation/run_password_quality_evaluation.py; the completed evaluation is closed and this entry point validates the retained supplement.')

page('9 References continued')
h('References continued')
ref(11, 'Project presentation material. presentation/ICS_Password_Manager_Final_7_Slides_Updated.pptx, supplied final seven-slide deck, and report/assets/diagrams. The final slide states fresh salt creation and two MP-change verification routes. Their implementation status is explicitly distinguished in Section 5. Implementation claims are checked against references 7-10.')
ref(12, 'argon2-cffi project. Documentation for the Python Argon2 bindings used by Version 1. https://argon2-cffi.readthedocs.io/en/stable/')
ref(13, 'Frontend framework and language documentation. React: https://react.dev/ ; Vite: https://vite.dev/ ; TypeScript: https://www.typescriptlang.org/docs/ . Actual project versions are recorded in the local package and environment files.')
ref(14, 'FastAPI and Uvicorn project documentation. https://fastapi.tiangolo.com/ ; https://www.uvicorn.org/ . Used for the local Version 1 backend; pinned versions appear in backend/requirements.txt.')
ref(15, 'Node.js and Express documentation. https://nodejs.org/docs/latest-v24.x/api/crypto.html ; https://nodejs.org/docs/latest-v24.x/api/sqlite.html ; https://expressjs.com/ . Version 2 uses built-in crypto and SQLite with Express routes. Recorded runtime and library versions appear in evaluation/environment.json.')
ref(16, 'SQLite project. SQLite Documentation. https://www.sqlite.org/docs.html . Used for Version 1 metadata and Version 2 backend account, TOTP-seed and attempt records.')
ref(17, 'OTPAuth project. HOTP and TOTP library documentation. https://github.com/hectorm/otpauth . Version 2 settings are established by backend/server.mjs and the retained backend tests.')
ref(18, 'noble-hashes and scure-base projects. https://github.com/paulmillr/noble-hashes ; https://github.com/paulmillr/scure-base . Used for HKDF/HMAC/SHA-256 and Base32/Base64-related encoding support in the improved implementation.')
ref(19, 'argon2-browser project. Argon2 compiled for browser execution. https://github.com/antelle/argon2-browser . The evaluated package is 1.18.0 and uses the project\'s WebAssembly asset.')
ref(20, 'Implementation screenshot evidence. Local Version 1 captures: report/revised_20261024/assets/v1-registration.png and v1-generation.png, using actual application code with an isolated synthetic database. Improved-version retained captures: report/assets/screenshots/01-sign-in.png, 02-add-account-detail.png, 03-totp-setup-detail.png, 04-security-detail.png, 05-recovery-form.png and 06-dashboard.png. Published prototype excerpt is attributed separately to reference 1. Synthetic visual captures are not timing measurements.')
p('External specifications were checked on 24 October 2026. Software links identify the projects used; installed versions come from the retained package and environment files. Project results use synthetic inputs; no external password-leak dataset or real-user credential corpus was used.')

# Keep numeric reference groups together in compact IEEE-style notation.
for paragraph in doc.paragraphs:
    for run in paragraph.runs:
        before = run.text
        after = re.sub(r'\[(\d+(?:[ ,\-]+\d+)+)\]', lambda m: '[' + m.group(1).replace(' ', '') + ']', before)
        if after != before:
            run.text = after
# Enforce black headings, without title-rule residue.
for st in ['Title','Subtitle','Heading 1','Heading 2','Heading 3','TOC Heading']:
    for e in doc.styles[st].element.xpath('.//w:color'):
        e.set(qn('w:val'), '000000')
        for a in [qn('w:themeColor'), qn('w:themeTint'), qn('w:themeShade')]: e.attrib.pop(a, None)
    for e in doc.styles[st].element.xpath('.//w:pBdr'): e.getparent().remove(e)
doc.save(DOCX)
(WORK/'.build/report-build-manifest.json').write_text(json.dumps({'docx':str(DOCX),'planned_pages':pages,'figure_count':len(figures),'figures':figures,'table_count':len(tables),'tables':tables,'main_section_count':9,'names':[('P Mohan Sai Praneeth','S20240010179'),('T Chaitanya Naga Sai Pavan','S20240010237'),('K Srujan','S20240010116')]},indent=2),encoding='utf-8')
print(json.dumps({'docx':str(DOCX),'planned_pages':len(pages),'figures':len(figures),'tables':len(tables)}))
