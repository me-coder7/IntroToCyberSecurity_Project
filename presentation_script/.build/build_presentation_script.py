from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import hashlib
import json
import math
import re

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output'
OUT.mkdir(parents=True,exist_ok=True)
DECK=Path(r'C:\Users\mohan sai praneeth\Downloads\ICS_Password_Manager_Final_7_Slides_Updated.pptx')
RK=Path(r'C:\Users\mohan sai praneeth\Downloads\rootkey-manager-project-2026-10-23')

SLIDES=[
    {
        'title':'Dynamic password manager',
        'cue':'Start with the password-reuse problem. Then point to the conventional-manager diagram and the paper’s regeneration diagram.',
        'script':[
            'Hello everyone. Our project is about a dynamic password manager that regenerates website passwords when they are needed.',
            'People use many online services, and remembering a different, strong password for every account is difficult. Reusing passwords creates another problem: a leak at one service may put other accounts at risk.',
            'A conventional password manager helps by storing website passwords in an encrypted vault. The paper we selected explores another approach. It retains account information and regenerates the website password using a secret supplied by the user.',
            'Our reference is A Two Factor Dynamic Password Scheme for Password Manager without Storing Passwords, by Rajarajan and co-authors. We implemented its method as Version 1, studied its limitations, and developed the Rootkey improvement.',
            'The main improvement is recovery. We want a user to reset a forgotten master password while preserving the website passwords already registered at external services.',
        ],
        'transition':'First, let us look at how the original paper generates a website password.',
        'note':'Use the actual slide order. The supplied file contains eight slides despite its filename. Read the Spoken script and Transition aloud; the cues and notes are for rehearsal. Presenter assignments are intentionally blank.',
        'evidence':'Latest deck, physical slide 1; selected paper; Version 1 and Rootkey source.',
    },
    {
        'title':'Original paper password generation',
        'cue':'Follow the diagram from the four input boxes through concatenation, Argon2id and conversion to the website password.',
        'script':[
            'The original method takes four inputs. U is the website username or user ID. D is the domain. M is the master password remembered by the user. S is a random salt created for that account.',
            'The application joins these values in the order shown and passes the result through Argon2id. Argon2id is a password-based key derivation function. Its memory and processing requirements make each password guess more expensive than a fast hash would.',
            'The paper reports 64 megabytes of memory, a time cost of three, parallelism of two, and a 256-bit output. Our baseline implements the memory setting as 64 mebibytes.',
            'Those derived bytes are then converted into characters, using the requested password length. The paper’s default length is ten characters. The generated password is used at the external website and is not retained as a website-password entry by the manager.',
            'The important property is determinism. The same username, domain, master password, salt and length reproduce the same password. Therefore, the account inputs must remain available and consistent.',
        ],
        'transition':'Now that the generation method is clear, the next slide shows how a user goes through the complete original workflow.',
        'note':'Pronounce Argon2id as “Argon two eye dee.” Read the concatenation symbol as “joined together.” The 256-bit derived output is not a claim that a ten-character website password has 256 bits of entropy. Rootkey uses parallelism 1, so do not describe both implementations’ settings as identical.',
        'evidence':'Latest deck, physical slide 2; paper Section III; Version 1 original_password_generator.py.',
    },
    {
        'title':'Original paper workflow',
        'cue':'Move left to right through registration, adding a website account, and generating its password. Finish at the salt-replacement note.',
        'script':[
            'The original workflow has three main stages.',
            'First, the user registers or authenticates using a mobile number and an OTP. In our local Version 1 implementation, the development OTP is displayed in the backend terminal. We are not claiming that this demonstration sends a real SMS.',
            'Second, the user adds a website account by entering the website username and domain. The application creates a random account salt and saves the metadata needed for regeneration.',
            'Third, the user selects the account and supplies the master password. The manager runs the generation process from the previous slide, and the user copies the resulting password to the website.',
            'For a website-password change, the original scheme replaces the account salt, derives a new password, and requires the user to update the external website separately.',
            'Notice the distinction between access and generation. The OTP grants access to the manager, while the master password supplies the generation secret. Passing the OTP does not reconstruct a forgotten master password.',
        ],
        'transition':'The next slide summarizes the outcomes reported by the paper before we discuss the limitation we chose to improve.',
        'note':'Version 1 sends M to its FastAPI backend for generation. It has no persisted master-password verifier; a wrong generation-time M normally produces a different output. Website updates remain manual.',
        'evidence':'Latest deck, physical slide 3; Version 1 main.py, database.py and OTPService.',
    },
    {
        'title':'Results reported by the paper',
        'cue':'Point to the Python prototype and then the four reported properties. Keep the authors’ results separate from our results.',
        'script':[
            'The paper presents a Python prototype and describes the properties listed here.',
            'First, website passwords are generated without keeping website-password entries in the manager’s database. Second, unchanged inputs reproduce the same output. Third, account-specific salts separate the account computations. Fourth, replacing a salt supports generating a new password for an account.',
            'Mobile OTP is also part of the access-authentication workflow. The generated password must still be set on the actual website by the user.',
            'These are the qualitative results reported by the authors. They should not be presented as a measured speedup, a cracking-success percentage, or proof that the system prevents every attack.',
            'Our question was whether we could retain deterministic generation while improving what happens when the user forgets or changes the master password.',
        ],
        'transition':'That brings us to the original scheme’s main limitation: every website password depends directly on the same remembered master password.',
        'note':'The paper’s prototype is the authors’ work. The baseline reproduction, Rootkey implementation and later evaluation are our project’s separate evidence.',
        'evidence':'Latest deck, physical slide 4; paper prototype and Sections III to VI.',
    },
    {
        'title':'Limitations of the original scheme',
        'cue':'Point from the central master password to the different website accounts, then explain the offline-checking condition.',
        'script':[
            'The central weakness is the direct dependency on the master password. It appears in every account’s password-generation input.',
            'If the user forgets that value, the original scheme has no independent recovery method for reproducing the existing website passwords. OTP access alone does not solve this. If the user starts using a different master password, the inputs change, so the generated website passwords normally change as well.',
            'There is also a conditional offline-guessing risk. Suppose an attacker obtains the username, domain, salt and length, along with one corresponding website password from a separate leak. The attacker can try candidate master passwords, run the same generation process, and compare the outputs.',
            'Argon2id increases the cost of each guess, but a weak human master password may still be guessed. A known salt is not an extra secret, and a leaked site password does not automatically reveal the master password.',
            'The scheme also expects users to adopt its generated passwords; it is not a vault for arbitrary user-chosen password entries. Our improvement focuses on recovery and preserving existing outputs when master-password protection changes.',
        ],
        'transition':'To address this shared dependency, we introduce a random root key that remains stable even when the user resets the master password.',
        'note':'The absence of a stored M alone does not make recovery impossible in every design. The original scheme lacks an independent recovery mechanism; Rootkey adds one. Offline guessing requires the stated attacker information.',
        'evidence':'Latest deck, physical slide 5; paper Sections V and VI; baseline and Rootkey threat analysis.',
    },
    {
        'title':'Improved version workflow',
        'cue':'Explain the three columns in order: account setup, normal login, and adding a website account. Pause after explaining the stable root.',
        'script':[
            'Our improved design separates the website-generation secret from the human master password. We generate a random 256-bit root key, R, and use that root to derive website passwords.',
            'During account setup, the application also creates a separate random device secret. It processes the master password with Argon2id and uses HKDF to derive a root-encryption key from the password-derived material and the device secret.',
            'AES-256-GCM then encrypts R. A separate recovery code derives another key that protects a second encrypted copy of the same R. The user saves that recovery code privately.',
            'The encrypted root wrappers are stored in browser IndexedDB. A non-extractable browser CryptoKey protects the device secret. The browser CryptoKey and the random byte secret have separate roles; the byte secret participates in the key derivation.',
            'During normal login, the interface verifies an authenticator code if TOTP is enabled. The browser retrieves the device material, processes the entered master password, derives the primary encryption key, and decrypts R. The unlocked root stays in application memory during the session.',
            'When adding a website account, the user enters a domain and username, chooses password settings, and creates an account salt. Rootkey uses R and those account inputs through HKDF, HMAC and deterministic formatting to generate the website password.',
            'The account settings are saved for regeneration, while the generated password itself is not persisted. The master password protects access to R; it is no longer the direct input for every website password.',
        ],
        'transition':'The next slide shows why keeping this same root allows a master-password reset without changing the existing website passwords.',
        'note':'Say HKDF and AES-GCM as letters. TOTP is an optional backend gate, not root-key material. Account metadata are plaintext; the database label here refers to browser IndexedDB for the root wrappers. A non-extractable key has not been shown to be hardware-bound.',
        'evidence':'Latest deck, physical slide 6; Rootkey App.signup, App.signin, crypto.ts and db.ts.',
    },
    {
        'title':'Password generation and changes',
        'cue':'Explain master-password recovery first, then the website-password-change column. Clearly distinguish the two operations.',
        'script':[
            'There are two different changes on this slide: changing how the root is protected, and changing a website’s generated password.',
            'For the implemented recovery flow, the user supplies the recovery code and a new master password. The normal interface also checks TOTP when it is enabled. The application derives the recovery key and decrypts the saved recovery wrapper to obtain the original R.',
            'It then creates fresh device material, derives a new primary encryption key from the new master password, and encrypts the same R again. The website-account settings remain unchanged. Therefore, the inputs to website generation are unchanged, and the existing website passwords can be reproduced.',
            'The old human master password is not recovered. We recover the root and give it new protection. Recovery also requires the saved encrypted vault data; the downloaded recovery code alone is not a complete backup.',
            'For website-password changes, the diagram shows the intended fresh-salt workflow. The current Rootkey save function retains an existing entry’s salt, so explicit salt rotation remains an implementation gap. Saving unchanged settings reproduces the same output. Any external website update must still be completed manually.',
            'The broader old-key or device-based master-password-change route shown in the diagram is also planned; the path demonstrated by the current application is recovery-code based.',
        ],
        'transition':'Finally, let us summarize what the implemented prototype demonstrates and the limits of those results.',
        'note':'Do not claim the slide’s planned routes or salt rotation are already implemented. The code is shown once at setup but is currently reusable, since reset retains its recovery wrapper. New MP rejection of the old MP concerns the updated current primary wrapper, not erasure of stolen old backups.',
        'evidence':'Latest deck, physical slide 7; Rootkey App.reset, App.save and EntryModal.',
    },
    {
        'title':'Implementation results',
        'cue':'Follow the results bullets, emphasizing recovery continuity. Finish with the project contribution and a concise limitation.',
        'script':[
            'Our main result is continuity during recovery. The application recovers and re-encrypts the same root, allowing unchanged website-account settings to reproduce their existing passwords after a master-password reset.',
            'The old master password is rejected against the updated primary wrapper, while the new master password unlocks it. Normal login also supports TOTP when enabled, together with the master password and browser device material. An authenticator code alone does not decrypt the root.',
            'The application can download the recovery code, and it regenerates website passwords without persisting them as vault entries. Deterministic generation depends on preserving the same root and effective account settings.',
            'The retained presentation checks exercise these lifecycle and interface behaviors. They are focused prototype results, not a comprehensive security audit. Browser compromise, recovery-secret theft and loss of local vault data remain important risks.',
            'Our contribution is separating website-password continuity from the remembered master password. We preserve the generating root while changing its primary protection. That is the improvement demonstrated by this project.',
            'Thank you. We are ready for your questions.',
        ],
        'transition':'Pause here and invite questions. If a demonstration is requested, show recovery with a synthetic account and unchanged website settings.',
        'note':'This is physical slide 8 even though its displayed label is 7. Keep the final claim tied to unchanged account inputs and available vault data. Do not present TOTP as the only unlock factor or claim all stored fields are encrypted.',
        'evidence':'Latest deck, physical slide 8; retained verification-results.json; Rootkey source and evaluation records.',
    },
]

doc=Document()
section=doc.sections[0]
section.page_width,section.page_height=Inches(8.5),Inches(11)
section.top_margin,section.bottom_margin=Inches(.65),Inches(.6)
section.left_margin=section.right_margin=Inches(.75)
section.header_distance,section.footer_distance=Inches(.22),Inches(.25)
for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3']:
    st=doc.styles[name];st.font.name='Arial';st.font.color.rgb=RGBColor(0,0,0)
    fonts=st.element.get_or_add_rPr().get_or_add_rFonts()
    for attr in ['ascii','hAnsi','eastAsia','cs']:fonts.set(qn('w:'+attr),'Arial')
    for border in st.element.xpath('.//w:pBdr'):border.getparent().remove(border)
    for color in st.element.xpath('.//w:color'):
        color.set(qn('w:val'),'000000')
        for attr in ['themeColor','themeTint','themeShade']:color.attrib.pop(qn('w:'+attr),None)
normal=doc.styles['Normal']
normal.font.size=Pt(11.5)
normal.paragraph_format.line_spacing=1.10
normal.paragraph_format.space_after=Pt(7)
normal.paragraph_format.widow_control=True
doc.styles['Heading 1'].font.size=Pt(20)
doc.styles['Heading 1'].font.bold=True
doc.styles['Heading 1'].paragraph_format.space_after=Pt(8)
for name in ['Heading 2','Heading 3']:
    st=doc.styles[name];st.font.size=Pt(11.5);st.font.bold=True
    st.paragraph_format.space_before=Pt(7);st.paragraph_format.space_after=Pt(4)
    st.paragraph_format.keep_with_next=True

def field(p,instruction):
    b=OxmlElement('w:fldChar');b.set(qn('w:fldCharType'),'begin')
    i=OxmlElement('w:instrText');i.set(qn('xml:space'),'preserve');i.text=instruction
    s=OxmlElement('w:fldChar');s.set(qn('w:fldCharType'),'separate')
    e=OxmlElement('w:fldChar');e.set(qn('w:fldCharType'),'end')
    for element in [b,i,s]:p.add_run()._r.append(element)
    p.add_run('1');p.add_run()._r.append(e)

header=section.header.paragraphs[0]
header.text='PASSWORD MANAGER PRESENTATION SCRIPT'
for r in header.runs:r.font.name='Arial';r.font.size=Pt(8.5);r.font.color.rgb=RGBColor(0,0,0)
footer=section.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
footer.add_run('Page ');field(footer,' PAGE ');footer.add_run(' of ');field(footer,' NUMPAGES ')
for r in footer.runs:r.font.size=Pt(9)

def paragraph(text,size=None,italic=False):
    a=doc.add_paragraph(text)
    for r in a.runs:
        if size:r.font.size=Pt(size)
        r.italic=italic
    return a
def heading(text):return doc.add_paragraph(text,'Heading 2')
def word_count(text):return len(re.findall(r"\b[\w’'-]+\b",text))

total_words=0
for index,slide in enumerate(SLIDES,1):
    t=doc.add_paragraph(f'Slide {index}  {slide["title"]}','Heading 1')
    if index>1:t.paragraph_format.page_break_before=True
    paragraph('Presenter  ____________________________________',10.5)
    spoken=' '.join(slide['script'])
    # The final invitation is a cue rather than additional speech.
    transition_spoken='' if index==len(SLIDES) else slide['transition']
    words=word_count(spoken+' '+transition_spoken)
    slide['spoken_word_count']=words
    total_words+=words
    seconds=math.ceil(words/125*60/5)*5
    paragraph(f'Estimated speaking time  {seconds//60} min {seconds%60:02d} sec at about 125 words per minute',10)
    heading('Pointing cue')
    paragraph(slide['cue'],10.5,True)
    heading('Spoken script')
    for block in slide['script']:paragraph(block)
    heading('Transition' if index<len(SLIDES) else 'After the final slide')
    paragraph(slide['transition'])
    heading('Presenter note')
    paragraph(slide['note'],10)
    evidence=paragraph('Evidence  '+slide['evidence'],8.5)
    evidence.paragraph_format.space_before=Pt(4)

doc.core_properties.title='Password Manager Presentation Script'
doc.core_properties.subject='Spoken script for each of the eight slides in the latest supplied deck'
doc.core_properties.author='Password Manager Project Team'
doc.core_properties.keywords='presentation script Version 1 Rootkey recovery'

with ZipFile(DECK) as z:
    ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
    assert len(ET.fromstring(z.read('ppt/presentation.xml')).findall('p:sldIdLst/p:sldId',ns))==len(SLIDES)==8
snapshot=json.loads((RK/'evaluation/source_snapshot_after.json').read_text())
for name in ['src/main.tsx','src/crypto.ts','src/db.ts','backend/server.mjs']:
    assert hashlib.sha256((RK/name).read_bytes()).hexdigest()==snapshot['V2'][name]
out=OUT/'Password_Manager_Presentation_Script.docx'
doc.save(out)
manifest={
    'source_deck':str(DECK),'source_deck_sha256':hashlib.sha256(DECK.read_bytes()).hexdigest(),
    'expected_pages':8,'slide_count':len(SLIDES),'total_spoken_words':total_words,
    'estimated_minutes_at_125_words_per_minute':round(total_words/125,1),
    'presenter_assignments':'Blank for the team to divide later',
    'slides':SLIDES,
}
(ROOT/'.build/build-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
print(json.dumps({'docx':str(out),'slides':len(SLIDES),'spoken_words':total_words,'minutes_without_pauses':round(total_words/125,1)}))
