"""Faithful implementation of the password-generation procedure in the paper."""

from __future__ import annotations

from argon2.low_level import Type, hash_secret_raw


CHARSET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
ARGON2_TIME_COST = 3
ARGON2_MEMORY_COST_KIB = 64 * 1024
ARGON2_PARALLELISM = 2
ARGON2_OUTPUT_LENGTH = 32
ARGON2_TYPE = Type.ID


def construct_input(
    website_user_id: str, domain: str, master_password: str, account_salt: str
) -> bytes:
    """Paper equation (1): I = U || D || M || S, with no separators."""

    return f"{website_user_id}{domain}{master_password}{account_salt}".encode("utf-8")


def derive_argon2_bytes(input_bytes: bytes, account_salt: str) -> bytes:
    """Run paper-specified Argon2id parameters.

    The paper does not state Argon2's separate API salt argument. This baseline uses
    the UTF-8 bytes of the same textual account salt S. See
    ARGON2_REPRODUCTION_NOTES.md for the reproduction investigation.
    """

    return hash_secret_raw(
        secret=input_bytes,
        salt=account_salt.encode("utf-8"),
        time_cost=ARGON2_TIME_COST,
        memory_cost=ARGON2_MEMORY_COST_KIB,
        parallelism=ARGON2_PARALLELISM,
        hash_len=ARGON2_OUTPUT_LENGTH,
        type=ARGON2_TYPE,
    )


def convert_bytes_to_password(
    derived: bytes, length: int, charset: str = CHARSET
) -> str:
    """Apply the paper's accumulator/XOR conversion algorithm verbatim."""

    if length <= 0:
        raise ValueError("Password length must be a positive integer")
    if not derived:
        raise ValueError("Derived byte sequence must not be empty")
    if not charset:
        raise ValueError("Character set must not be empty")

    accumulator = 0
    password: list[str] = []
    for index in range(length):
        accumulator ^= derived[index % len(derived)] + index
        character_index = accumulator % len(charset)
        password.append(charset[character_index])
    return "".join(password)


def generate_password(
    website_user_id: str,
    domain: str,
    master_password: str,
    account_salt: str,
    length: int = 10,
) -> str:
    """Compose paper stages: concatenate, Argon2id, then byte conversion."""

    input_bytes = construct_input(
        website_user_id, domain, master_password, account_salt
    )
    derived = derive_argon2_bytes(input_bytes, account_salt)
    return convert_bytes_to_password(derived, length)

