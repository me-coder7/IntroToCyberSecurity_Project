from pathlib import Path
from datetime import date
import csv
import hashlib
import json
import re
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

WORK = Path(__file__).resolve().parents[1]
PROJECT = WORK.parent
RK = Path(r'C:\Users\mohan sai praneeth\Downloads\rootkey-manager-project-2026-10-23')
DECK = Path(r'C:\Users\mohan sai praneeth\Downloads\ICS_Password_Manager_Final_7_Slides_Updated.pptx')
OUT = WORK / 'output'
OUT.mkdir(parents=True, exist_ok=True)
DOCX = OUT / 'Password_Manager_Teammate_Study_Guide.docx'
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.top_margin, sec.bottom_margin = Inches(.68), Inches(.65)
sec.left_margin = sec.right_margin = Inches(.75)
sec.header_distance = Inches(.25)
sec.footer_distance = Inches(.26)
sec.different_first_page_header_footer = True

for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3','Caption','List Bullet','List Number']:
    st = doc.styles[name]
    st.font.name = 'Arial'
    st.font.color.rgb = RGBColor(0,0,0)
    for attr in ['ascii','hAnsi','eastAsia','cs']:
        st.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:'+attr),'Arial')
    for border in st.element.xpath('.//w:pBdr'):
        border.getparent().remove(border)
    for color in st.element.xpath('.//w:color'):
        color.set(qn('w:val'),'000000')
        for attr in ['themeColor','themeTint','themeShade']:
            color.attrib.pop(qn('w:'+attr),None)

normal=doc.styles['Normal']
normal.font.size=Pt(11)
normal.paragraph_format.line_spacing=1.08
normal.paragraph_format.space_after=Pt(6)
normal.paragraph_format.widow_control=True
doc.styles['Title'].font.size=Pt(25)
doc.styles['Title'].font.bold=True
doc.styles['Title'].paragraph_format.space_after=Pt(12)
doc.styles['Subtitle'].font.size=Pt(13)
doc.styles['Subtitle'].paragraph_format.space_after=Pt(10)
for name,size in [('Heading 1',18),('Heading 2',12.5),('Heading 3',11.5)]:
    st=doc.styles[name]; st.font.size=Pt(size); st.font.bold=True
    st.paragraph_format.space_before=Pt(9 if name!='Heading 1' else 0)
    st.paragraph_format.space_after=Pt(6)
    st.paragraph_format.keep_with_next=True
doc.styles['Caption'].font.size=Pt(9)
doc.styles['Caption'].font.italic=True
doc.styles['Caption'].paragraph_format.space_after=Pt(7)
for name in ['List Number','List Bullet']:
    doc.styles[name].font.size=Pt(11)
    doc.styles[name].paragraph_format.space_after=Pt(4)

def field(p, instruction, fallback='1'):
    for kind in ['begin','instr','separate','fallback','end']:
        run=p.add_run()
        if kind=='instr':
            e=OxmlElement('w:instrText');e.set(qn('xml:space'),'preserve');e.text=instruction
        elif kind=='fallback':
            run.text=fallback;continue
        else:
            e=OxmlElement('w:fldChar');e.set(qn('w:fldCharType'),kind)
        run._r.append(e)

footer=sec.footer.paragraphs[0]
footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
footer.add_run('Study guide  |  ')
field(footer,' PAGE ')
for r in footer.runs:r.font.size=Pt(9)
doc.core_properties.title='Password Manager Teammate Study Guide'
doc.core_properties.subject='Foundations workflows implementation and viva preparation'
doc.core_properties.author='Password Manager Project Team'
doc.core_properties.keywords='Version 1 Rootkey Argon2id HKDF AES GCM TOTP recovery viva'
pages=[];questions=[];figures=[]

def p(text='',style=None):return doc.add_paragraph(text,style)
def h(text,level=2):return p(text,f'Heading {level}')
def page(title,major=False):
    break_before=bool(pages)
    pages.append(title)
    if title:
        a=h(title,1 if major else 2)
        if break_before:a.paragraph_format.page_break_before=True
def lead(label,text):
    a=p();a.add_run(label+' ').bold=True;a.add_run(text);return a
def bullet(text):return p(text,'List Bullet')
def step(n,text):
    a=p();a.paragraph_format.space_after=Pt(4);a.add_run(f'{n}. ').bold=True;a.add_run(text);return a
def source(text):
    a=p('Sources  '+text);a.paragraph_format.space_before=Pt(5)
    for r in a.runs:r.font.size=Pt(8.5)
def code(text):
    lines=text.splitlines()
    for i,line in enumerate(lines):
        a=p();a.paragraph_format.line_spacing=1.0;a.paragraph_format.space_after=Pt(1)
        a.paragraph_format.keep_with_next=i<len(lines)-1
        r=a.add_run(line);r.font.name='Consolas';r.font.size=Pt(9)
    p().paragraph_format.space_after=Pt(1)
def equation(value):
    a=p();a.alignment=WD_ALIGN_PARAGRAPH.CENTER
    a.paragraph_format.space_after=Pt(6)
    math=OxmlElement('m:oMath')
    def mr(text):
        r=OxmlElement('m:r');t=OxmlElement('m:t');t.text=text;r.append(t);return r
    pos=0
    for match in re.finditer(r'([A-Z])_([A-Za-z]+)',value):
        if match.start()>pos:math.append(mr(value[pos:match.start()]))
        sub=OxmlElement('m:sSub');base=OxmlElement('m:e');base.append(mr(match.group(1)))
        suffix=OxmlElement('m:sub');suffix.append(mr(match.group(2)));sub.extend([base,suffix]);math.append(sub)
        pos=match.end()
    if pos<len(value):math.append(mr(value[pos:]))
    a._p.append(math)
    return a
def table(headers,rows,widths,size=10):
    t=doc.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    for col,w in zip(t.columns,widths):col.width=Inches(w)
    pr=t._tbl.tblPr;borders=OxmlElement('w:tblBorders')
    for side in ['top','left','bottom','right','insideH','insideV']:
        e=OxmlElement('w:'+side);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'5');e.set(qn('w:color'),'D9D9D9');borders.append(e)
    pr.append(borders);margins=OxmlElement('w:tblCellMar')
    for side,v in [('top',75),('bottom',75),('left',90),('right',90)]:
        e=OxmlElement('w:'+side);e.set(qn('w:w'),str(v));e.set(qn('w:type'),'dxa');margins.append(e)
    pr.append(margins)
    for ri,values in enumerate([headers]+list(rows)):
        row=t.rows[0] if ri==0 else t.add_row()
        trpr=row._tr.get_or_add_trPr();trpr.append(OxmlElement('w:cantSplit'))
        if ri==0:trpr.append(OxmlElement('w:tblHeader'))
        for ci,value in enumerate(values):
            c=row.cells[ci];c.width=Inches(widths[ci]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'DCE7F3' if ri==0 else ('F5F7FA' if ri%2==0 else 'FFFFFF'));c._tc.get_or_add_tcPr().append(sh)
            a=c.paragraphs[0];a.paragraph_format.space_after=Pt(1);a.paragraph_format.line_spacing=1.03
            r=a.add_run(str(value));r.font.name='Arial';r.font.size=Pt(size);r.bold=ri==0
    a=p();a.paragraph_format.space_after=Pt(2);a.paragraph_format.line_spacing=.5
    return t
def figure(rel,caption,width=6.7):
    file=RK/rel;a=p();a.alignment=WD_ALIGN_PARAGRAPH.CENTER;a.paragraph_format.keep_with_next=True;a.paragraph_format.space_after=Pt(0)
    image=a.add_run().add_picture(str(file),width=Inches(width));image._inline.docPr.set('descr',caption)
    p(caption,'Caption');figures.append(str(file))
def qa(question,answer):
    n=len(questions)+1
    a=p();a.paragraph_format.space_before=Pt(5);a.paragraph_format.space_after=Pt(3);a.paragraph_format.keep_with_next=True
    a.add_run(f'Q{n:02d}  {question}').bold=True
    b=p(answer);b.paragraph_format.space_after=Pt(5)
    questions.append({'number':n,'question':question,'answer':answer,'planned_page':len(pages)})

# 1
page('')
p('Password Manager\nTeammate Study Guide','Title')
p('Foundations workflows demonstration and viva preparation','Subtitle')
p('Based on the latest supplied presentation and the current Version 1 and Rootkey implementations. Prepared 28 October 2026.')
h('The project in thirty seconds')
p('Our project studies a password manager that regenerates website passwords instead of keeping password entries. The original scheme depends directly on a remembered master password. Our improvement uses a random root key to generate website passwords, while the master password protects access to that root. Recovery re-encrypts the same root under a new master password, preserving existing website passwords when their account settings are unchanged.')
h('How to study this guide')
table(['Pass','What to learn','Where'],[
    ['First reading','Vocabulary, original method, weakness and improved key hierarchy','Pages 2 to 11'],
    ['Presentation rehearsal','Results, slide explanations and precise claims','Pages 12 to 15'],
    ['Hands on practice','Launch both apps and rehearse the recovery demo','Pages 16 and 17'],
    ['Viva practice','Answer all 56 questions aloud before reading the model answers','Pages 18 to 24'],
    ['Final revision','Use the one page memory sheet and consult sources as needed','Pages 25 and 26'],
],[1.1,4.55,1.35],10)
h('What every teammate must be able to explain')
step(1,'Why the original website password changes when its master-password input changes.')
step(2,'Why preserving the same root key preserves website outputs after recovery.')
step(3,'Which data must survive, which secrets must stay private, and which attacks remain possible.')
p('The filename says 7 Slides, but the supplied deck contains eight physical slides. This guide numbers them by their actual order. The final results slide is physical slide 8, even though its displayed page label is 7.')
p('The viva questions are likely questions inferred from the project, not a prediction of your professor’s exact questions. Use the explanations to reason through follow-ups rather than memorizing wording.')

# 2
page('1 Foundations',True)
h('Passwords authentication and authorization')
p('A website password is a credential accepted by an external service. The master password is the secret used to operate this manager. They serve different systems. Resetting the manager’s master password does not automatically call Gmail, Amazon or any other website to change its password.')
p('Authentication checks a claim about who may access a system. Authorization decides which actions an authenticated party may perform. Encryption protects data using a key. A successful OTP check and a successful root decryption are separate events in this implementation.')
table(['Term','Plain meaning','Role in this project'],[
    ['Hash','A one-way computation from input to a fixed-size digest','Part of derivation and HMAC, not reversible encryption'],
    ['Encryption','A key-based reversible transformation','AES-GCM protects the root and device secret'],
    ['Encoding','A reversible representation of bytes','Base32 displays recovery codes; Base64 stores bytes as text'],
    ['KDF','A function that derives key material','Argon2id processes MP; HKDF creates purpose-specific keys'],
    ['Salt','A value supplied to derivation to distinguish computations','AuthSalt and site salt have different roles'],
    ['Nonce or IV','A per-encryption value used with a key','A fresh 12-byte IV accompanies each AES-GCM encryption'],
],[1.15,2.8,3.05],10)
h('Deterministic and random values can coexist')
p('The manager initially generates random roots and salts. After storing the necessary inputs, password generation is deterministic: the same secret, metadata, policy and algorithm reproduce the same string. Deterministic does not mean the output is obvious to someone who lacks the secret.')
lead('Example analogy','A root key is like a random safe combination. The master password protects an envelope containing that combination. Recovery opens a second protected envelope and reseals the same combination. The safe combination does not need to change when the envelope protection changes.')
lead('Bits and bytes','One byte is eight bits. A 32-byte root contains 256 bits of random material. That does not mean a formatted 20-character website password has 256 bits of entropy.')
h('Names of the primitives')
p('Argon2id is the password KDF. HKDF means HMAC-based Extract-and-Expand Key Derivation Function. HMAC is a Hash-based Message Authentication Code, a keyed hash construction. Our HKDF and HMAC use SHA-256. Here HMAC supplies deterministic secret-keyed bytes for website generation.')
p('AES means Advanced Encryption Standard. GCM means Galois/Counter Mode and provides authenticated encryption. AAD means Additional Authenticated Data: context such as user and purpose that is checked for integrity without being encrypted. Entropy describes uncertainty about a value, not its printed length alone.')
source('[PAPER], [V1], [RK]. Primitive definitions are supported by [ARG], [HK], [GCM] and [WEB].')

# 3
page('2 The original scheme',True)
p('The selected paper is A Two Factor Dynamic Password Scheme for Password Manager without Storing Passwords by S. Rajarajan, V. Vikash and K. Pival Harshita, ICSCSA 2026, pages 30 to 34. It presents mobile OTP access, account salts and dynamic website-password generation. Version 1 is our runnable research reproduction; its React and FastAPI stack is our engineering choice, not the paper authors’ claimed framework.')
h('The equation and its inputs')
equation('I = U ‖ D ‖ M ‖ S')
equation('H = Argon2id(I, S, parameters)')
equation('P = Convert(H, L)')
p('U is the website username or user ID, D is the domain, M is the remembered master password, S is the account salt, and L is the requested output length. The double bar means concatenation. The second line abbreviates Version 1’s documented API-salt interpretation; the paper does not completely specify that API detail.')
table(['Setting','Version 1 value'],[
    ['Argon2 variant','Argon2id'],['Memory','65,536 KiB, or 64 MiB'],['Time cost','3 iterations'],
    ['Parallelism','2 lanes'],['Derived bytes','32 bytes, or 256 bits'],['Site salt','16 random bytes, stored as hexadecimal text'],
    ['Password format','Alphanumeric A to Z, a to z, 0 to 9; default length 10'],
],[2.1,4.9],10.5)
h('How bytes become a password')
code('acc = 0\nfor i from 0 to L - 1:\n    acc = acc XOR (H[i modulo len(H)] + i)\n    append alphabet[acc modulo len(alphabet)]')
p('The output is a formatted string, not the raw 256-bit Argon2 result. Version 1 uses UTF-8 concatenation with no separators and supplies the textual hexadecimal salt’s UTF-8 bytes as Argon2’s separate salt argument. That choice is documented rather than presented as a resolved paper test vector.')
source('[PAPER] Section III and [V1] original_password_generator.py and ARGON2_REPRODUCTION_NOTES.md.')

# 4
page('Version 1 from registration to password change')
figure('report/assets/diagrams/paper-workflow.png','Original-paper workflow. The local baseline uses a development-terminal OTP provider. [PAPER, V1]')
step(1,'Register a mobile number and verify an OTP. Version 1 prints its random development OTP in the backend terminal; it does not send a real SMS.')
step(2,'Choose and remember a master password. The registration screen does not persist it as a verifier. Login uses OTP; the master password is supplied when generating a website password.')
step(3,'Add a website account. Save U, D, a random S and the password length. These metadata are required for later reproduction.')
step(4,'Select an account and enter M. The frontend sends this generation request to FastAPI, which runs the actual Python Argon2id and conversion functions.')
step(5,'Copy the generated value and set it at the external website. The manager does not perform the external update for you.')
step(6,'For a site-password change, Version 1 replaces S with a fresh salt and generates a different output. The old salt is immediately replaced; rollback is not implemented.')
h('A concrete thought experiment')
p('Suppose U is alice, D is example.com, S is a stored random salt, and L is 20. Reusing those exact values with the same M reproduces the same password. A different M normally produces a different password. These are illustrative inputs, not a published cryptographic test vector.')
lead('Important consequence','Because the baseline has no master-password verifier, the manager cannot reliably say that a generation-time M is the one originally chosen. A wrong M produces an output that will fail at the website. OTP access does not recover the missing M.')
source('[V1] main.py, database.py, otp_service.py and original_password_generator.py.')

# 5
page('3 The weakness we address',True)
h('Availability when the master password is forgotten')
p('In Version 1, M is part of every website computation. Losing it means losing the ability to reproduce the credentials already registered at websites. Being able to pass the mobile OTP does not fix this, because OTP authenticates manager access rather than reconstructing the generation secret.')
h('Changing one secret changes many outputs')
p('Changing M changes the derivation input for each account. The paper does not provide an independent stable root that can be recovered and re-protected. Our selected improvement is therefore continuity during a master-password reset: preserve website outputs while changing how their generating secret is protected.')
h('Offline guess checking')
step(1,'Assume an attacker obtains the baseline account metadata U, D, S and L, plus one corresponding generated website password from another leak.')
step(2,'The attacker tries a candidate M, runs the same Argon2id and conversion process, and compares the result with that known output.')
step(3,'Matching outputs provide a candidate check. Argon2id increases the cost of each attempt, but it cannot make every weak human password unguessable.')
p('This is a conditional attack model. A leaked site password does not automatically reveal M, and a metadata-only copy without a known output is a different situation. Public salts diversify computations and frustrate reused precomputation; once disclosed, they do not supply independent secret entropy.')
h('The design change')
equation('Original: P = F(M, account inputs)')
equation('Rootkey: P = F(R, account inputs)')
p('R is a random root independent of M. The master password protects an encrypted copy of R. An independently derived recovery key protects another encrypted copy of the same R. A successful reset changes the primary wrapper while preserving R.')
lead('What we are claiming','The project demonstrates recovery and output continuity under stated conditions. It does not establish that every attack is prevented, that a conventional vault is inherently insecure, or that generated passwords require no persistent data.')
source('[PAPER] Sections V and VI, [V1], [RK], [EVAL].')

# 6
page('4 Rootkey architecture and keys',True)
p('Rootkey performs master-password processing, root decryption and website derivation in the browser. A Node and Express backend handles registration and optional authenticator-code checks. The frontend and backend have distinct storage responsibilities.')
table(['Symbol','What it means','Where it belongs'],[
    ['MP or M','Human master password','User input and transient browser computation'],
    ['R','Random 32-byte website-generation root','Encrypted wrappers in IndexedDB; plaintext while unlocked'],
    ['K_MP','Argon2id output from MP and AuthSalt','Transient key material'],
    ['kd or K_D','Separate random 32-byte device secret','Encrypted by the browser CryptoKey'],
    ['dk','Non-extractable AES browser CryptoKey','IndexedDB deviceKeys store'],
    ['K_enc','HKDF-derived primary root-encryption key','Transient key material'],
    ['K_rec','HKDF-derived recovery root-encryption key','Derived from recovery code and recovery salt'],
    ['S','Per-website-account salt','Saved with account metadata'],
],[1.05,3.4,2.55],10)
h('The primary unlock hierarchy')
equation('K_MP = Argon2id(MP, AuthSalt)')
equation('K_enc = HKDF-SHA256(K_MP, salt = kd, primary context)')
equation('C_primary = AES-GCM-Encrypt(K_enc, R, AAD)')
p('The actual MP KDF uses 64 MiB, time cost 3, parallelism 1 and a 32-byte output. Version 1 uses parallelism 2. These settings must not be described as identical or as an increased-memory improvement.')
lead('Do not confuse dk and kd','The browser CryptoKey dk encrypts the random byte secret kd. The bytes kd enter HKDF as its secret salt. The CryptoKey object is not directly concatenated with MP. Non-extractable means raw export is disallowed; permitted origin code can still use the key.')
source('[RK] App.signup, passwordKey, derive, deviceKey, deviceWrap and db.ts. [WEB] explains the API boundary.')

# 7
page('5 Setup and normal login',True)
figure('report/assets/diagrams/setup-login.png','Implemented root creation and primary unlock. TOTP is an optional backend check before normal unlock. [RK]',6.6)
h('Account setup in eight steps')
step(1,'Collect email and MP; generate a user identifier.')
step(2,'Generate random R, random kd, AuthSalt and recovery salt.')
step(3,'Run Argon2id to obtain K_MP.')
step(4,'Derive K_enc using K_MP, kd and the primary context.')
step(5,'Encrypt R with AES-256-GCM and a fresh IV.')
step(6,'Generate browser key dk, wrap kd and persist the encrypted material.')
step(7,'Generate the random recovery code and encrypt the same R with a separate recovery key.')
step(8,'Display the recovery code once for private storage. TOTP enrollment is a later optional action.')
h('Normal login in seven steps')
step(1,'Select the local account and enter MP.')
step(2,'If backend TOTP status is enabled, verify an authenticator code.')
step(3,'Read dk from IndexedDB and unwrap kd.')
step(4,'Recompute K_MP from MP and the stored AuthSalt.')
step(5,'Recompute K_enc with the same kd and account context.')
step(6,'Authenticate and decrypt the primary root wrapper with AES-GCM.')
step(7,'Keep R in application memory while the vault is unlocked.')
source('[RK] App.signup and App.signin. The steps explain the actual code; operations such as wrapper construction occur within one signup flow.')

# 8
page('6 Website password generation',True)
h('Adding an account')
p('Enter a domain and username, choose output length and allowed character classes, generate a preview, then save. A new account has a random 16-byte salt. Saved policy and salt are necessary to reproduce its output. Rootkey normally starts with a 20-character policy; the baseline defaults to 10.')
h('The actual derivation')
code('site = normalizeDomain(domain)\nsiteKey = HKDF-SHA256(R, accountSalt,\n    pack(["rootkey-pm/site/v1", site, username]), 32)\ndigest = HMAC-SHA256(siteKey,\n    pack(["rootkey-pm/password/v1", site, username, saltText]))\npassword = format(digest, allowedAlphabet, requestedLength)')
p('The account salt is decoded for HKDF, while its Base64 text also appears in the HMAC context. Additional counter-indexed HMAC blocks extend the stream when necessary. Neither the human MP nor a revision counter is directly supplied to passwordFor.')
h('Domain normalization and field encoding')
p('The crypto code trims and lowercases the domain, parses a URL hostname and removes leading www. It length-prefixes UTF-8 context fields with four-byte lengths. This distinguishes field boundaries that simple concatenation can blur. The username participates as supplied to the crypto function.')
h('Why rejection sampling is used')
p('Using every byte modulo an alphabet size can bias character selection when the alphabet size does not divide 256. For an illustrative 62-character alphabet, accept byte values below 248 and reject 248 through 255, then use modulo 62. Each character has four accepted byte values. This explains the technique; Rootkey’s actual alphabet depends on its selected classes.')
h('Policy and editing caveats')
p('The flags choose an allowed alphabet; they do not guarantee one character from every chosen class. Changing only length can preserve a prefix. Domain, username, salt or alphabet changes can change the output. They should be treated as credential-affecting edits.')
p('The current save path retains the old salt when editing an existing entry. Therefore an unchanged Change and Save does not rotate its website password. Username trimming and renamed-entry preview/save paths also have recorded consistency issues.')
source('[RK] normDomain, pack, passwordFor, EntryModal and App.save. [EVAL] output-quality and preview/save checks.')

# 9
page('7 Recovery and password continuity',True)
figure('report/assets/diagrams/recovery-generation.png','Recovery re-encrypts the original root. Website generation uses that root and stable account inputs. [RK]',6.6)
h('The implemented recovery path')
step(1,'Supply the recovery code and a new MP. The normal interface also verifies TOTP when enabled.')
step(2,'Derive K_rec from the decoded recovery code, stored recovery salt and recovery context. Decrypt the saved recovery root wrapper.')
step(3,'Generate fresh AuthSalt, kd and dk. Derive the new primary key from the new MP.')
step(4,'Encrypt the recovered R into a new primary wrapper and rewrap the new kd.')
step(5,'Save the replacements. Keep the root, account settings and existing recovery wrapper unchanged.')
h('Why website passwords survive')
equation('P_before = F(R, A) = P_after')
p('A stands for unchanged domain, username, account salt, policy and algorithm. MP controls access to R, while R controls website generation. Changing the primary wrapper changes neither R nor A. The retained 20-account test preserved all 20 website outputs.')
lead('Recovery is not backup','The code requires the existing encrypted recovery wrapper and account records. A recovery code alone cannot restore a vault deleted from browser storage. Showing a code once does not make it single-use: the current recovery code and wrapper are not rotated after reset.')
lead('Old MP rejection has a scope','The old MP fails against the new current primary wrapper. Replacing a current wrapper does not erase a previously stolen old snapshot or its usable device material.')
source('[RK] App.reset and recoveryCode. [EVAL] recovery_security_and_invariance.csv. The old-snapshot caveat follows from retaining independent old ciphertext copies.')

# 10
page('8 Storage and attacker knowledge',True)
table(['Location','What is saved','What this means'],[
    ['IndexedDB users','Email, salts, encrypted root wrappers and encrypted kd','No plaintext-root field is needed for persistence'],
    ['IndexedDB deviceKeys','Non-extractable CryptoKey dk','Browser-local key access remains sensitive'],
    ['IndexedDB entries','Domain, username, salt, length, policy and dates','Account metadata are plaintext'],
    ['Backend SQLite','Registration, encrypted TOTP seeds and attempt counters','This is not a server copy of the browser vault'],
    ['Backend key file','Raw AES key beside the SQLite file','The whole directory permits TOTP-seed decryption'],
    ['Unlocked memory','R, transient derivation keys and generated strings','Endpoint compromise can bypass storage protection'],
],[1.35,2.9,2.75],10)
h('Different theft scenarios give different capabilities')
table(['Material obtained','Consequence in the stated model'],[
    ['V1 metadata plus a known generated password','An attacker can test candidate master passwords offline'],
    ['Rootkey records without usable dk or recovery code','The normal MP-to-root path lacks the usable device material'],
    ['Rootkey records plus usable dk','The attacker can unwrap kd and test MP guesses using authenticated root decryption'],
    ['Recovery code plus recovery ciphertext','The root can be recovered without MP through the recovery crypto path'],
    ['A malicious script in an unlocked browser origin','It may use available keys or obtain R and generated passwords'],
],[3.05,3.95],10)
h('What no password storage actually means')
p('The application does not persist generated website-password entries. It still stores metadata, encrypted secrets and a browser key, and it temporarily holds generated passwords in memory or on the clipboard. The external websites retain their own credential records independently.')
p('A non-extractable browser key has not been shown to be hardware-bound or protected from same-origin misuse. Logical marker scans of current records do not establish secure deletion from disk remnants, backups, swap or clipboard history.')
source('[RK] db.ts and backend/server.mjs. [EVAL] storage and attacker-knowledge tables.')

# 11
page('9 TOTP and the backend',True)
h('What an authenticator app computes')
p('TOTP is a time-based one-time-password mechanism. An authenticator and verifier share a secret and derive short codes from time. The QR used for enrollment carries setup information; it is not the recovery code. The project uses OTPAuth for verification. [OTP]')
table(['Setting or behavior','Current Rootkey implementation'],[
    ['Seed','20 random bytes'],['Algorithm and display','HMAC-SHA1; six decimal digits'],
    ['Period','30 seconds'],['Accepted time window','Current step and one step on either side'],
    ['Failure threshold','Five failures within a 60-second window'],
    ['Lockout','Five minutes; further requests receive HTTP 429'],
],[2.35,4.65],10.5)
p('The accepted window tolerates clock differences, so saying every code becomes invalid exactly 30 seconds after you see it is inaccurate. A successful verification clears the recorded failure counter. These route limits do not constrain offline MP guessing.')
h('TOTP does not provide the root encryption key')
p('App.signin and App.reset call the backend before their cryptographic operations when TOTP is enabled. The API returns a success or failure result. The numeric OTP does not enter Argon2id, HKDF or AES-GCM root-key construction. Code that already has the cryptographic prerequisites is not stopped by a standalone UI condition.')
h('Recorded security findings')
p('The separate backend evaluation retained 30 outcomes: 27 met expectations and three failed security expectations. A previously accepted current TOTP could be reused, the status route lacked authenticated-session gating, and pending enrollment could be replaced without that gate. These findings remain limitations of the current implementation.')
h('Version 1 uses a different OTP mechanism')
p('The baseline generates a random six-digit code and prints it in its terminal. A successful check consumes that code; its default lifetime is five minutes. It is a development substitute for mobile delivery, not TOTP and not evidence of actual SMS integration.')
source('[RK] validTotp, rateLimit and OTP routes. [V1] OTPService. [EVAL] totp_security_tests.csv. [OTP] supplies TOTP background.')

# 12
page('10 Results and fair comparisons',True)
h('What the final results slide supports')
p('Physical slide 8 summarizes the implemented outcomes. Its retained presentation evidence contains 12 targeted lifecycle and interface checks in an isolated browser and backend. They cover registration, downloaded recovery-code contents, root/key properties, regeneration, persistence fields, search behavior, TOTP and reset/unlock behavior. They are not twelve independent test suites or a comprehensive security audit.')
table(['Claim','Precise supporting statement'],[
    ['Master-password reset','The same recovered root can be re-encrypted under a new MP'],
    ['Old password invalidated','The old MP is rejected for current primary unlock after reset'],
    ['TOTP authentication','Normal login combines MP/device unlock with TOTP when enabled'],
    ['Recovery code','Works with the saved encrypted vault and required account data'],
    ['No password storage','Generated password strings are not persisted as vault entries'],
    ['Deterministic generation','Requires the same root and exact effective account settings'],
],[2,5],10)
h('Additional retained evaluation beyond the slide')
p('The separate output-quality supplement preserved 20 of 20 website outputs after reset, observed zero mismatches in 80 deterministic comparisons per version, and rejected 12 ciphertext/IV/tag mutations across four protected objects. These results exercise defined cases; zero observed failures is not a proof of perfect security.')
table(['Measured item','V1 mean','Rootkey mean'],[
    ['20-character generation','152.345 ms per full generation','0.137 ms after unlock'],
    ['Rootkey initial unlock','Not the same operation','501.853 ms'],
    ['One-password session','178.84 ms','459.30 ms including unlock'],
    ['Twenty-password session','3139.26 ms','462.49 ms including one unlock'],
],[2.65,1.8,2.55],10)
p('These are separate retained project experiments using three warmups and 30 measured repetitions. Native Python V1 and browser-WASM Rootkey use different runtimes and p values. Timing excludes human input, OTP, HTTP and UI work. Do not attribute these numbers to the paper or claim Rootkey is always faster. Tiny post-unlock timings also approach browser timer resolution.')
source('[DECK], [CHECKS], [EVAL]. The deck’s older notes saying no benchmark exists do not describe the separately retained evaluation folder.')

# 13
page('11 Speaking notes for slides 1 to 4',True)
h('Physical slide 1  Dynamic password manager')
lead('Say','Users need different passwords for many services. A conventional manager retrieves encrypted stored credentials. The selected paper explores regenerating credentials instead. This removes stored website-password entries, while still requiring protected generation secrets and account metadata.')
lead('Be ready to explain','A stolen encrypted vault is not automatically decrypted. Dynamic generation changes the stored representation and its failure modes; it does not remove the need for a trustworthy endpoint.')
h('Physical slide 2  Original paper password generation')
lead('Say','The original inputs are username U, domain D, master password M and account salt S. The scheme concatenates them, applies Argon2id and converts the result to a password of length L. The reported KDF settings are 64 MB, time cost 3, parallelism 2 and 256-bit output.')
lead('Be ready to explain','The implementation uses 64 MiB. A raw 256-bit hash is not the same as a 10-character output password. The paper’s low-level salt encoding leaves room for a documented reproduction choice.')
h('Physical slide 3  Original paper workflow')
lead('Say','The user verifies mobile access, adds an account with a fresh salt, and supplies M when generating its password. The same saved inputs reproduce the same output. A site-password change replaces the salt and requires a separate update at the real website.')
lead('Be ready to explain','Our Version 1 uses terminal OTPs for development. OTP access does not recover a forgotten generation secret. The local baseline runs a backend generator, while Rootkey generation is browser-local.')
h('Physical slide 4  Results reported by the paper')
lead('Say','The paper illustrates deterministic generation, distinct account salts, salt-based password changes and a Python prototype. These are qualitative outcomes. It does not establish a comparative speedup percentage or a measured resistance score for our implementation.')
lead('Be ready to explain','Keep the authors’ published results separate from our baseline reproduction, the Rootkey lifecycle checks and the later evaluation measurements.')
h('A useful transition')
p('The paper avoids storing generated credentials, but every credential still depends on the user remembering M. We next examine that shared dependency and introduce an independent root that can be recovered without changing the website outputs.')
source('[DECK] physical slides 1 to 4, [PAPER] and [V1].')

# 14
page('Speaking notes for slides 5 to 8')
h('Physical slide 5  Limitations of the original scheme')
lead('Say','The main weakness we address is the dependency on M. Forgetting it prevents regeneration; changing it changes outputs. An attacker with metadata and a known site output can also test guesses offline. Argon2id increases the cost of each guess but cannot make a weak M safe under every threat model.')
lead('Be ready to explain','A disclosed salt is not an extra secret. Knowing one website password does not automatically reveal M. The scheme also does not store arbitrary user-chosen password entries.')
h('Physical slide 6  Improved version workflow')
lead('Say','We generate a random root R and protect it using MP-derived material plus a random browser device secret. A separate recovery wrapper encrypts the same R. Normal login recovers R; adding website accounts uses R with saved account inputs and policy. R remains in memory while unlocked.')
lead('Be ready to explain','The encrypted root is in browser IndexedDB. The backend SQLite database holds registration and TOTP state. Distinguish byte secret kd from browser CryptoKey dk.')
h('Physical slide 7  Password generation and changes')
lead('Say','The key principle is that recovery re-encrypts the same root under new primary protection. That preserves existing website outputs for unchanged account settings. The current implemented reset requires the recovery code and saved recovery ciphertext; enabled TOTP is checked by the normal interface.')
lead('If asked about the slide arrows','The diagram shows a broader intended old-key/device change route and fresh site-salt rotation. Current code has the recovery-code reset route and retains the prior site salt on edits. Explain these as remaining implementation gaps.')
h('Physical slide 8  Implementation results')
lead('Say','Our focused checks demonstrate recovery continuity, deterministic generation, current-wrapper rejection of the old MP, optional TOTP and the absence of persisted generated password entries. These are prototype functional results. They do not establish immunity to endpoint compromise or recovery-secret theft.')
lead('Clarify the TOTP bullet','Normal sign-in still requires MP and usable browser device material. A six-digit authenticator code alone does not decrypt R.')
source('[DECK] physical slides 5 to 8, [RK], [CHECKS] and [EVAL].')

# 15
page('12 Precise claims and remaining limits',True)
table(['Phrase you may hear','Accurate explanation to give'],[
    ['The master password is recovered','The old human password is not recovered. The root is recovered and protected using a new MP.'],
    ['The recovery code is used once','It is shown once at setup. The current code and recovery wrapper remain reusable after reset.'],
    ['TOTP unlocks the vault','The normal interface checks TOTP; MP and device material perform primary root decryption.'],
    ['Everything is encrypted','Root and device secrets are wrapped. Site domains, usernames, salts and policy remain plaintext.'],
    ['Changing a site entry creates a new salt','App.save preserves an existing entry’s salt. Explicit rotation is not implemented.'],
    ['A registered device is enough to reset MP','The implemented reset uses the independent recovery code. There is no separate old-MP change route.'],
    ['A recovery code restores any lost vault','It also needs the saved recovery ciphertext and account data. Clearing browser storage can make recovery impossible.'],
    ['A non-extractable key is hardware bound','The Web Crypto key blocks raw export; origin code can still invoke it. Hardware binding has not been demonstrated.'],
    ['No passwords are ever stored anywhere','Generated site-password entries are not persisted by this manager. Runtime memory, clipboard and external websites remain separate.'],
    ['Reset revokes all old copies','It replaces current primary protection. An attacker’s retained old vault snapshot is not erased.'],
],[2.25,4.75],10)
h('Limitations worth volunteering when relevant')
p('The backend has no authenticated-session binding between TOTP approval and root decryption. Its current TOTP replay and pending-enrollment controls need improvement. The server seed-encryption key lives beside SQLite. Rootkey also has metadata privacy gaps, preview/save consistency issues, and no complete encrypted-vault backup or explicit website-password rotation workflow.')
lead('Future work','Bind sensitive backend actions to authenticated ownership; reject reused TOTP counters; unify preview and save inputs; implement deliberate site rotation with external-update confirmation; design encrypted metadata and complete backups; evaluate more devices and runtimes.')
source('[RK], [EVAL]. These statements distinguish implemented capabilities from proposed improvements in [DECK].')

# 16
page('13 Running both implementations',True)
p('After extracting the sharing ZIP, install Node.js 24 or newer and Python 3.11 or newer. Run commands from each stated project folder. npm.cmd is the Windows PowerShell-compatible npm command. Dependency installation needs Internet access once.')
h('Rootkey install once')
p('Open PowerShell inside rootkey-manager-project-2026-10-23.')
code('npm.cmd ci')
h('Rootkey run both processes')
code('npm.cmd run dev')
p('Open http://127.0.0.1:5173. The backend uses 127.0.0.1:4174 and starts automatically. Alternatively run npm.cmd run dev:server and npm.cmd run dev:web in separate terminals from that folder. Use the same browser origin and profile on later visits.')
h('Version 1 backend install once')
p('Open PowerShell inside version_1/backend.')
code('python -m venv .venv\n& .\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt')
h('Version 1 backend run in terminal 1')
code('& .\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000')
h('Version 1 frontend install once and run in terminal 2')
p('Open a second PowerShell inside version_1/frontend.')
code('npm.cmd ci\nnpm.cmd run dev -- --host 127.0.0.1 --port 5176 --strictPort')
p('Open http://127.0.0.1:5176. The frontend proxy still sends /api to port 8000. Using 5176 allows Version 1 and Rootkey to run together. Version 1 otherwise defaults to 5173, which conflicts with Rootkey.')
h('What appears in each terminal')
p('Version 1 prints development OTPs in its backend terminal after Send OTP. Rootkey uses an authenticator app for optional TOTP; it does not send SMS or print TOTP codes. Keep the server terminals open and press Ctrl+C to stop. On later launches, repeat the run commands only.')
source('[V1] README and vite.config.js. [RK] package.json, vite.config.ts and backend/server.mjs. See START_HERE.md in the sharing ZIP for full setup.')

# 17
page('Demo rehearsal and troubleshooting')
h('A demonstration that proves the main contribution')
step(1,'Use synthetic accounts and one fixed browser profile. Do not demonstrate recovery on a personal vault.')
step(2,'In Version 1, register or log in using a terminal OTP. Add example.com and a demo username.')
step(3,'Generate twice using the same M and inputs. Explain why the outputs match. A different M normally produces a different output, without a remembered-M error.')
step(4,'Switch to Rootkey at 127.0.0.1:5173. Create a new demo vault and privately retain its recovery code.')
step(5,'Add two demo website accounts with saved policy. Generate each output, then close and reopen the generation dialog to show reproducibility.')
step(6,'Record equality checks privately for the demo. Do not publish the root, recovery code, authenticator QR or generated passwords in screenshots.')
step(7,'If showing TOTP, enroll your own authenticator and verify a current code. Explain that it is an application gate, not KDF input.')
step(8,'Log out. Use the recovery form with the saved code, a new MP and TOTP when enabled. Do not clear browser storage.')
step(9,'Show that the new MP unlocks and the old MP fails against the current wrapper.')
step(10,'Regenerate the two account outputs with unchanged settings. Show equality and explain that the same R was rewrapped.')
step(11,'State the boundaries: existing vault data are needed; the recovery code is sensitive; editing an existing site entry does not implement salt rotation.')
h('If something fails')
table(['Symptom','Check first'],[
    ['Port already occupied','Stop the earlier copy; keep Rootkey on its original 5173 origin'],
    ['V1 OTP not received','Read the backend terminal; this provider sends no SMS'],
    ['Email exists but vault is missing','Check exact host, port and browser profile before doing anything destructive'],
    ['Authenticator rejected','Check enrollment status, code freshness and device clock; avoid repeated guesses'],
    ['Rootkey decryption fails','Check MP and local device/vault availability; recovery also needs its saved ciphertext'],
],[2.25,4.75],10)
source('[V1], [RK], and the supplied application setup instructions. These are rehearsal steps, not a claim that a new demo was executed for this guide.')

# 18
page('14 Viva questions about the basics',True)
qa('What is this project about?','We compare a deterministic password-manager baseline with a stable-root-key improvement. Both regenerate website passwords. Our improvement separates their generating root from the remembered master password, allowing recovery to preserve existing website outputs.')
qa('Why use a password manager at all?','It reduces the burden of handling different credentials for different services. Our project studies regeneration instead of stored website-password entries, while recognizing that the generation secrets and metadata still need protection.')
qa('What does deterministic generation mean?','The same effective secret, account inputs, policy and algorithm produce the same string. Random roots and salts can be generated at setup and then retained as fixed inputs for deterministic later use.')
qa('How is hashing different from encryption?','A hash is designed as a one-way digest computation. Encryption is reversible with a key. We derive key material with a KDF and encrypt root wrappers with AES-GCM; we do not decrypt a hash to recover MP.')
qa('Is Base64 or Base32 encryption?','No. They encode bytes into textual representations and can be decoded without a secret. Rootkey uses Base32 for the recovery code and Base64 for stored byte values such as salts, IVs and ciphertext.')
qa('What is the difference between authentication and encryption?','Authentication checks an access claim; encryption protects data using a key. A backend OTP approval is distinct from decrypting R. The current TOTP result is not cryptographically bound to the root-decryption function.')
qa('Does not storing generated passwords mean nothing sensitive is stored?','No. Roots are encrypted, a device CryptoKey is persisted, and account metadata are retained. Generated passwords also exist transiently in memory and may enter a clipboard. The browser remains a sensitive execution environment.')
qa('What is our main contribution in one sentence?','We preserve a random root during master-password recovery and re-encrypt it under new protection, so unchanged website-account settings continue to regenerate the same passwords.')
source('[PAPER], [V1], [RK]. These are model answers to likely questions, not guaranteed examination wording.')

# 19
page('Viva questions about the original scheme')
qa('What are U D M S and L?','U is the website username or user ID, D is the domain, M is the master password, S is the account salt, and L is the requested length. Preserve all effective inputs to reproduce a baseline password.')
qa('Why is a different salt used for each account?','It separates account computations and reduces direct reuse of precomputed work across identical secrets. A saved salt is not itself a password; once disclosed, it does not provide independent secret entropy.')
qa('What exact Argon2id settings did Version 1 use?','The Python baseline uses 65,536 KiB of memory, time cost 3, parallelism 2 and a 32-byte output. Its account salt starts as 16 random bytes stored as hexadecimal text.')
qa('Why Argon2id rather than a fast hash directly on M?','A password KDF deliberately increases the cost of testing each human-password guess, including memory cost. Version 1 uses Argon2id for each generation. This slows guessing but does not guarantee protection for every weak M.')
qa('What happens if the baseline user enters a wrong M?','The baseline has no persisted master-password verifier. A different M generally generates a different password, rather than triggering a remembered-M rejection. That output will not match the credential previously set on the website.')
qa('Can mobile OTP recover a forgotten baseline M?','No. The baseline OTP grants manager access, while M supplies generation input. Authentication does not reconstruct the missing derivation secret. The paper lists secure recovery as future work.')
qa('How does Version 1 change a website password?','It creates a fresh site salt, replaces the old saved salt and derives a new output. The user must update the external website separately. The baseline has no rollback or external-update confirmation.')
qa('Did we reproduce every printed paper example exactly?','The generator follows the described stages, but low-level salt/encoding details are ambiguous. Version 1 documents UTF-8 concatenation and a textual-salt API interpretation. We do not present the paper’s worked output as a verified test vector.')
source('[PAPER], [V1] generator, OTPService, database and reproduction notes; [ARG] for KDF background.')

# 20
page('Viva questions about the improved key hierarchy')
qa('What is R and how is it generated?','R is an independent random 32-byte root generated with Web Crypto randomness at signup. It is the stable secret for website derivation. It is not computed from the human MP.')
qa('Why not generate R deterministically from MP?','That would retain the dependency we want to remove: changing MP would change R and therefore site outputs. A separately random R can instead remain fixed while we replace its encrypted primary protection.')
qa('What is the difference between dk and kd?','dk is a non-extractable browser AES CryptoKey. It encrypts the separate random byte secret kd. During unlock, dk unwraps kd, and kd enters the primary HKDF operation. They are distinct values and roles.')
qa('What does non-extractable mean?','The API does not permit exporting the raw key through export operations. Code with permitted origin access can still invoke its encryption or decryption operations. We have not established hardware binding or immunity to browser compromise.')
qa('Why use HKDF after Argon2id?','The code uses HKDF-SHA256 to derive account/purpose-specific encryption keys from the MP-derived material and secret kd. Argon2id handles human-password processing; HKDF provides the next context-specific derivation stage.')
qa('Why are primary and recovery contexts different?','They distinguish the purposes of otherwise similar derivation and encryption operations. The code also authenticates user/purpose information as root-wrapper AAD, reducing accidental or malicious interchange across these contexts.')
qa('What does AES-GCM contribute?','It encrypts the root and authenticates the protected data and associated context. The code uses fresh 12-byte IVs and 128-bit tags. Wrong keys or tested modifications fail decryption. IVs must not be reused under the same key.')
qa('Are the two root wrappers two different roots?','No. They encrypt the same R through independent primary and recovery protection. Replacing the primary wrapper after recovery does not require replacing the generating root or each website password.')
source('[RK] signup and crypto.ts. [HK], [GCM] and [WEB] describe the primitives and API; parameter claims come from code.')

# 21
page('Viva questions about generation and recovery')
qa('Exactly what generates a Rootkey website password?','passwordFor uses R, normalized domain, username and account salt to derive HKDF/HMAC material. Saved length and selected character classes control deterministic formatting. The MP is used to unlock R, not supplied to passwordFor.')
qa('Does Rootkey guarantee a symbol digit uppercase and lowercase letter?','No. Enabling a class adds its characters to the allowed alphabet. It does not require that class to occur in every output. Websites demanding mandatory inclusion need a stronger deterministic formatting policy.')
qa('What is the purpose of rejection sampling?','It avoids modulo bias when converting bytes to alphabet positions. Some byte values are rejected so accepted positions have equal mapping counts. This explains the formatting step, not a claim of measured password entropy.')
qa('Why do website passwords stay the same after MP reset?','Recovery obtains the same R and preserves account inputs and policy. New MP changes primary root protection. Since website generation receives unchanged R and effective account settings, its deterministic output remains unchanged.')
qa('Can I recover using only the downloaded recovery code?','No. You also need the saved encrypted recovery wrapper and account data. If browser site data were deleted, the code alone cannot recreate the original random R or lost salts and policies.')
qa('Is the recovery code a six-digit OTP?','No. It encodes 32 random bytes as grouped Base32 text. The TOTP is a short, time-dependent authentication code. They have separate purposes; TOTP does not become root-encryption key material.')
qa('Is the recovery code single-use or rotated after reset?','It is shown once at setup, but current reset retains the recovery wrapper and code. It is reusable, not a consumed one-time token. Rotation would require an explicit implementation and replacement-code handling.')
qa('Can our current interface change MP using just the old MP?','The implemented App.reset uses the recovery code and saved recovery wrapper, plus normal TOTP verification when enabled. A separate old-MP or registered-device change route appears in the intended workflow but is not implemented.')
source('[RK] passwordFor, recoveryCode and App.reset. [EVAL] reset and output-policy checks.')

# 22
page('Viva questions about security boundaries')
qa('Can an attacker test master-password guesses offline?','For V1, metadata plus a known site output provides a check. For Rootkey, usable device material plus primary ciphertext enables a decryption check. TOTP rate limiting does not apply to those offline computations.')
qa('What if the attacker steals only backend SQLite?','It contains registration, encrypted TOTP seeds and counters, not the browser root vault. The adjacent server key changes the seed-confidentiality outcome if also stolen. Backend theft and full browser-profile compromise are different cases.')
qa('What if both recovery code and recovery ciphertext are stolen?','The attacker can derive the recovery key and recover R through the offline crypto path without guessing MP. Protecting the recovery secret is therefore essential. A normal-interface TOTP condition does not prevent that offline operation.')
qa('Why is the server key beside SQLite a limitation?','The seed ciphertext is encrypted, but theft of the whole directory also supplies its encryption key. This protects against a narrower database-only disclosure, not the combined directory compromise.')
qa('Can malicious JavaScript defeat the protection?','Malicious same-origin code can potentially invoke available browser keys, observe entered MP or read an unlocked R. Encryption at rest does not protect against a fully compromised execution environment.')
qa('Are account domains and usernames encrypted?','No. Current Rootkey entries retain plaintext metadata including domain, username, salt and policy. Do not describe the application as encrypting every field or as providing metadata confidentiality.')
qa('Is a 256-bit R equal to a 256-bit website password?','No. R has 256 random bits, but formatting limits the output space. Effective output security also depends on length, alphabet, policy and generator behavior. We do not claim entropy from zero observed collisions.')
qa('Does logout securely erase every secret copy?','It clears the reachable application state used for the unlocked root. JavaScript garbage collection, library buffers, clipboard, swap and process remnants are not a verified secure-erasure guarantee.')
source('[V1], [RK], [EVAL]. Threat conclusions apply to the stated attacker material; they are not universal security proofs.')

# 23
page('Viva questions about implementation and evidence')
qa('What languages and frameworks did we use?','Version 1 uses React and JavaScript with a Python FastAPI backend and SQLite. Rootkey uses React and TypeScript with Node/Express, browser cryptography, IndexedDB and backend SQLite. Rootkey is the improved app accompanying this deck.')
qa('Where should I point in the code for the contribution?','Show App.signup, App.signin and App.reset in src/main.tsx. Then show passwordFor and wrapping functions in src/crypto.ts. App.reset preserves recovered R while passwordFor derives outputs from R and account inputs.')
qa('Why not claim TOTP alone unlocks Rootkey?','Normal primary unlock requires MP and usable browser device material. TOTP is an additional application check when enabled. Its successful six-digit code is not enough to construct the primary encryption key.')
qa('What do the 12 passing checks establish?','They are retained focused lifecycle/UI checks, including root-preserving recovery and old/new-MP behavior in an isolated demo. They are not twelve independent suites, proof of complete security, or a substitute for broader threat evaluation.')
qa('Which tests exposed limitations rather than passing?','The separate 30-outcome TOTP evaluation records three failed security expectations: accepted code reuse, unauthenticated status access, and unauthenticated replacement of pending enrollment. A successful experiment run does not make those security findings disappear.')
qa('Is Rootkey always faster than Version 1?','No. A retained one-password session favored V1; repeated sessions favored Rootkey because one unlock amortizes its expensive KDF. Runtime differences, production parallelism values and excluded UI/network work limit generalization.')
qa('What proves recovery preserved existing outputs?','The retained supplement compares root equality and exact outputs across reset: 20 of 20 site passwords were preserved, the old MP failed current unlock and the new MP succeeded. State the sample and scope with that result.')
qa('What does zero observed collisions prove?','It reports only the sampled outputs within tested policy/length groups. It does not prove collisions impossible, establish ideal uniformity, or measure entropy. Shared roots and repeated account settings also affect sample independence.')
source('[RK], [CHECKS], [EVAL]. Performance values are in processed operation/session CSVs, not the original paper.')

# 24
page('Viva questions for difficult follow ups')
qa('Does replacing the wrapper invalidate a stolen old backup?','No. It changes current primary protection. An attacker retaining the old ciphertext and usable old device material still has an independent old snapshot. Our old-MP rejection claim concerns the new current wrapper.')
qa('Can changing the website username break regeneration?','Yes. Username directly participates in Rootkey derivation. Domain, salt and policy can also affect outputs. The current code does not use an immutable AccountID-plus-Revision design to isolate those edits.')
qa('Does Change and Save rotate the current Rootkey site salt?','No. App.save retains prior.salt for an existing entry. Unchanged settings reproduce the old output. The slide’s fresh-salt rotation is an intended workflow, so we identify the gap rather than claiming it was implemented.')
qa('Can the application change a real website password automatically?','No. It generates a candidate; the user must complete the website’s own update procedure. Rotation should preserve a recoverable prior state until that external update is confirmed, which current workflows do not fully implement.')
qa('Why can localhost and 127.0.0.1 show different vaults?','Browser storage is scoped to origin and profile. Hostname and port changes can select a different IndexedDB store even on the same laptop. The backend registration may still exist, causing an email-exists but vault-missing situation.')
qa('What would you improve before public deployment?','Add authenticated ownership and session controls, prevent TOTP replay, separate server-key management, define backups and site rotation, encrypt metadata, fix preview/save consistency, use reviewed transport/deployment controls, and perform broader evaluation.')
qa('How would you design a fairer performance experiment?','Separate unlock from generation, measure whole sessions directly, align runtimes and KDF parameters where possible, retain raw repetitions, report variability and excluded work, test more devices, and avoid treating latency as a security score.')
qa('How should we answer a question about a feature we did not implement?','State the current behavior, point to the relevant function, explain the limitation and describe the proposed change as future work. If a result is unknown, say it has not been measured rather than inventing a number.')
source('[RK], [EVAL]. The deployment and experiment answers propose future work; they are not descriptions of already implemented features.')

# 25
page('15 Final revision sheet',True)
h('The memory chain')
step(1,'Version 1: user inputs M for site generation; U, D, M and S enter Argon2id; the result is converted to characters.')
step(2,'The weakness: forgotten M prevents reproduction; changed M changes the derivation input for every account.')
step(3,'Rootkey: independent R generates site outputs; MP and device material protect access to R.')
step(4,'Recovery: decrypt the second wrapper, recover the same R and build fresh primary protection with a new MP.')
step(5,'The condition: root and exact account settings survive; the recovery code is available; browser vault data have not been deleted.')
h('Numbers and facts worth remembering')
table(['Item','Remember'],[
    ['Root and random device secret','32 bytes each'],['Site salt and AuthSalt','16 random bytes each'],
    ['Primary MP KDF','Argon2id, 64 MiB, time 3; p=2 baseline, p=1 Rootkey'],
    ['Root encryption','AES-256-GCM, 12-byte fresh IV and 128-bit tag'],
    ['TOTP','Six digits, 30-second step, accepted window plus/minus one'],
    ['Recovery continuity sample','20 of 20 outputs preserved in the retained supplement'],
    ['Prototype boundary','Metadata plaintext; no explicit site rotation; no complete backup'],
],[2.35,4.65],10.5)
h('A ninety second explanation')
p('Our baseline reproduces a paper that derives website passwords from a master password and account inputs. It avoids stored website-password entries, but every output depends directly on the remembered M. We improve recovery by generating a separate random root R. The browser encrypts R under MP-derived and device-secret protection, and also keeps an independently encrypted recovery wrapper. On recovery, we obtain the original R, create new device material and re-encrypt R under a new MP. Since site generation still receives the same R and saved account inputs, website passwords remain unchanged. Focused tests support that continuity. The application remains a local prototype with endpoint, recovery-secret, TOTP authorization, metadata and rotation limitations.')
h('Final self check')
p('Without notes, distinguish MP, R, kd, dk, AuthSalt and site salt. Explain one baseline generation, one normal Rootkey login and one reset. State what data loss prevents recovery. Answer why TOTP is not a KDF input and why an unchanged site edit does not create a new password.')

# 26
page('16 Sources and code map',True)
p('The guide separates published claims, current source behavior, retained test evidence and suggested future work. Source labels used throughout are defined below. The presentation itself remains unchanged.')
refs=[
    ('[DECK]','Supplied ICS_Password_Manager_Final_7_Slides_Updated.pptx in Downloads, reviewed 28 October 2026. Eight physical slides. Slides 1 to 5 describe the paper; 6 and 7 show improved workflows; 8 summarizes implementation results. Some older speaker-note scope statements are superseded by separately retained source and evaluation files.'),
    ('[PAPER]','S. Rajarajan, V. Vikash and K. Pival Harshita. A Two Factor Dynamic Password Scheme for Password Manager without Storing Passwords. ICSCSA 2026, pp. 30-34. Supplied p-6.pdf. DOI 10.1109/ICSCSA69367.2026.11708555.'),
    ('[V1]','ICS_Project/version_1: backend/app/services/original_password_generator.py, otp_service.py, backend/app/main.py, database.py, frontend and README.md. Implements the local original-paper baseline with documented interpretation choices.'),
    ('[RK]','rootkey-manager-project-2026-10-23: src/main.tsx (signup, signin, reset, save and EntryModal), src/crypto.ts (KDFs, wrappers and passwordFor), src/db.ts (IndexedDB), backend/server.mjs (TOTP and SQLite), package.json and vite.config.ts.'),
    ('[CHECKS]','Rootkey presentation/.build/verification-results.json and report/.build/verification-results.json. Dated 23 October 2026; 12 targeted checks with synthetic data in an isolated browser/backend.'),
    ('[EVAL]','Rootkey evaluation/: EVALUATION_RESULTS.md, V2_IMPLEMENTATION_AUDIT.md, source_snapshot_after.json, processed_results/operation_statistics.csv and session_statistics.csv, tables/totp_security_tests.csv, recovery_security_and_invariance.csv and authenticated_encryption_tamper_tests.csv, VALIDATION_REPORT.json and VALIDATION_REPORT_SUPPLEMENT_06.json. Four current core source hashes match the retained evaluation snapshot.'),
    ('[ARG]','RFC 9106, Argon2 Memory-Hard Function for Password Hashing and Proof-of-Work Applications. https://www.rfc-editor.org/rfc/rfc9106.html'),
    ('[HK]','RFC 5869, HMAC-based Extract-and-Expand Key Derivation Function. https://www.rfc-editor.org/rfc/rfc5869.html'),
    ('[GCM]','NIST SP 800-38D, Galois/Counter Mode and GMAC. https://csrc.nist.gov/pubs/sp/800/38/d/final'),
    ('[OTP]','RFC 6238, TOTP Time-Based One-Time Password Algorithm. https://www.rfc-editor.org/rfc/rfc6238.html'),
    ('[WEB]','W3C Web Cryptography API Recommendation, 26 January 2017. https://www.w3.org/TR/2017/REC-WebCryptoAPI-20170126/'),
]
for label,text in refs:
    a=lead(label,text)
    a.paragraph_format.space_after=Pt(6)
    for r in a.runs:r.font.size=Pt(9.5)

assert len(pages)==26
assert len(questions)==56
ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
with ZipFile(DECK) as z:
    assert len(ET.fromstring(z.read('ppt/presentation.xml')).findall('p:sldIdLst/p:sldId',ns))==8
doc.save(DOCX)
manifest={'docx':str(DOCX),'planned_pages':pages,'question_count':len(questions),'questions':questions,'figures':figures,'source_deck':str(DECK),'source_deck_sha256':hashlib.sha256(DECK.read_bytes()).hexdigest()}
(WORK/'.build/build-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(json.dumps({'docx':str(DOCX),'planned_pages':len(pages),'questions':len(questions),'figures':len(figures)}))
