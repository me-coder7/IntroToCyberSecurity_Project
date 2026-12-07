# Argon2 Worked-Example Reproduction Notes

## Paper inputs (page 32)

```text
U = alice123
D = example.com
M = MySecret!
S = A9F3C67D8B4E1290
L = 12
I = alice123example.comMySecret!A9F3C67D8B4E1290
claimed H = 7F9A8C12E3B54F9986D2AC0B3F72D912C88EABF0C2D1EE9F47AB1234C8D5E678
claimed P = Qx9MvL3tZp2G
```

The paper labels `S` as 128-bit represented in hexadecimal, but the shown value has 16 hexadecimal digits and therefore represents 8 bytes/64 bits if decoded as hex. It is 16 bytes only if treated as ASCII text.

## Paper-specified parameters

The prose on page 32 explicitly specifies Argon2id, memory cost 64 MB, time cost 3, parallelism 2, and output length 256 bits. Earlier wording says only “Argon2,” while the implementation paragraph resolves the variant to Argon2id.

## Missing invocation detail

Argon2 requires a separate salt argument. The paper puts `S` inside `I = U || D || M || S` but never states what byte string it supplied as Argon2's API salt. It also does not state text encoding, Argon2 version, whether the displayed `S` is text or decoded hex, or whether the implementation accidentally used the different field order printed later on page 33.

## Attempts

`python -m app.tools.reproduce_paper_example` executes all combinations of:

- variant: Argon2i, Argon2d, Argon2id;
- version: 0x13 (v1.3/19), 0x10 (v1.0/16);
- input order/form: `U||D||M||S`, `M||U||D||S`, `U||D||M`, `M||U||D`;
- API salt: UTF-8 text `S` (16 bytes), decoded hexadecimal `S` (8 bytes);
- memory: 65,536 KiB;
- time: 3;
- parallelism: 2;
- output: 32 bytes.

Total tested invocations: **48**.

Exact matches to the paper's claimed hash: **0**.

## Independent conversion check

Using the paper's shown hash bytes, the exact accumulator algorithm, and character ordering `ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789` gives:

```text
DqsDci5dbG0i
```

The paper claims:

```text
Qx9MvL3tZp2G
```

These do not agree. This is independent of the missing Argon2 salt argument because it starts from the paper's own printed hash.

## Chosen deterministic baseline interpretation

```text
variant: Argon2id
version: 0x13 (Argon2 v1.3)
secret/input: UTF-8(U || D || M || S)
API salt: UTF-8(S)
memory: 65,536 KiB
time: 3
parallelism: 2
hash length: 32 bytes
```

For the paper's sample text, that interpretation produces:

```text
H = 7600AED4553BDFF0EB1E08CF3D2F29C2255F7AEF96550C53B06B0B2BB299964B
P = 45NQLJybuVjH
```

This interpretation is used because it preserves the explicit equation, explicit Argon2id statement, exact parameters, and a deterministic role for the account salt in the mandatory Argon2 API position. It does not claim to recover the authors' undocumented call.

## Conclusion

The paper does not provide enough internally consistent low-level information to reproduce the published output byte-for-byte. No golden test asserts the claimed hash/password. The test suite instead verifies the paper-defined parameters, exact concatenation, exact conversion code, deterministic regeneration, and sensitivity to each input.

