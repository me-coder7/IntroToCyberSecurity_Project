"""Try plausible Argon2 interpretations against the paper's worked example."""

from __future__ import annotations

from itertools import product

from argon2.low_level import ARGON2_VERSION, Type, hash_secret_raw

from app.services.original_password_generator import convert_bytes_to_password


PAPER_U = "alice123"
PAPER_D = "example.com"
PAPER_M = "MySecret!"
PAPER_S = "A9F3C67D8B4E1290"
PAPER_HASH = "7F9A8C12E3B54F9986D2AC0B3F72D912C88EABF0C2D1EE9F47AB1234C8D5E678"
PAPER_PASSWORD = "Qx9MvL3tZp2G"


def main() -> int:
    target = PAPER_HASH.lower()
    input_forms = {
        "U||D||M||S": f"{PAPER_U}{PAPER_D}{PAPER_M}{PAPER_S}".encode(),
        "M||U||D||S": f"{PAPER_M}{PAPER_U}{PAPER_D}{PAPER_S}".encode(),
        "U||D||M": f"{PAPER_U}{PAPER_D}{PAPER_M}".encode(),
        "M||U||D": f"{PAPER_M}{PAPER_U}{PAPER_D}".encode(),
    }
    salt_forms = {
        "S as UTF-8 text (16 bytes)": PAPER_S.encode(),
        "S decoded as hex (8 bytes)": bytes.fromhex(PAPER_S),
    }
    versions = {"v=19": ARGON2_VERSION, "v=16": 0x10}
    variants = {"Argon2i": Type.I, "Argon2d": Type.D, "Argon2id": Type.ID}

    attempts = []
    for (input_name, input_bytes), (salt_name, salt_bytes), (
        version_name,
        version,
    ), (variant_name, variant) in product(
        input_forms.items(), salt_forms.items(), versions.items(), variants.items()
    ):
        digest = hash_secret_raw(
            secret=input_bytes,
            salt=salt_bytes,
            time_cost=3,
            memory_cost=64 * 1024,
            parallelism=2,
            hash_len=32,
            type=variant,
            version=version,
        ).hex()
        attempts.append((input_name, salt_name, version_name, variant_name, digest))

    matches = [attempt for attempt in attempts if attempt[-1] == target]
    print(f"Tested {len(attempts)} plausible Argon2 invocations.")
    print(f"Exact hash matches: {len(matches)}")
    for match in matches:
        print(match)

    converted = convert_bytes_to_password(bytes.fromhex(PAPER_HASH), 12)
    print(f"Paper hash converted by printed pseudocode: {converted}")
    print(f"Paper claimed password: {PAPER_PASSWORD}")
    print(f"Conversion agrees: {converted == PAPER_PASSWORD}")

    chosen = next(
        attempt
        for attempt in attempts
        if attempt[0] == "U||D||M||S"
        and attempt[1] == "S as UTF-8 text (16 bytes)"
        and attempt[2] == "v=19"
        and attempt[3] == "Argon2id"
    )
    print(f"Chosen baseline digest: {chosen[-1].upper()}")
    print(
        "Chosen baseline password: "
        + convert_bytes_to_password(bytes.fromhex(chosen[-1]), 12)
    )
    return 0 if not matches else 1


if __name__ == "__main__":
    raise SystemExit(main())

