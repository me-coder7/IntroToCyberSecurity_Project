from __future__ import annotations

import pytest

from app.services.original_password_generator import (
    ARGON2_MEMORY_COST_KIB,
    ARGON2_OUTPUT_LENGTH,
    ARGON2_PARALLELISM,
    ARGON2_TIME_COST,
    construct_input,
    convert_bytes_to_password,
    derive_argon2_bytes,
    generate_password,
)


BASE = {
    "website_user_id": "william757",
    "domain": "axis.bank.in",
    "master_password": "research-master",
    "account_salt": "0123456789abcdef0123456789abcdef",
    "length": 10,
}


def test_argon2_parameters_are_paper_values():
    assert ARGON2_MEMORY_COST_KIB == 64 * 1024
    assert ARGON2_TIME_COST == 3
    assert ARGON2_PARALLELISM == 2
    assert ARGON2_OUTPUT_LENGTH == 32


def test_construct_input_is_direct_utf8_concatenation():
    assert construct_input("alice123", "example.com", "MySecret!", "A9F3") == (
        b"alice123example.comMySecret!A9F3"
    )


def test_conversion_matches_paper_pseudocode_for_known_bytes():
    derived = bytes.fromhex(
        "7F9A8C12E3B54F9986D2AC0B3F72D912C88EABF0C2D1EE9F47AB1234C8D5E678"
    )
    assert convert_bytes_to_password(derived, 12) == "DqsDci5dbG0i"
    # The paper prints Qx9MvL3tZp2G, which does not follow its own shown pseudocode
    # with its own shown hash and the documented A-Z/a-z/0-9 ordering.


def test_default_length_is_ten_and_generation_is_deterministic():
    arguments = {key: value for key, value in BASE.items() if key != "length"}
    first = generate_password(**arguments)
    second = generate_password(**arguments)
    assert len(first) == 10
    assert first == second


@pytest.mark.parametrize(
    ("field", "different_value"),
    [
        ("website_user_id", "william758"),
        ("domain", "www.axis.bank.in"),
        ("master_password", "different-master"),
        ("account_salt", "fedcba9876543210fedcba9876543210"),
        ("length", 12),
    ],
)
def test_changing_each_derivation_input_changes_output(field, different_value):
    original = generate_password(**BASE)
    changed = dict(BASE)
    changed[field] = different_value
    assert generate_password(**changed) != original


def test_derived_value_is_32_bytes():
    input_bytes = construct_input(
        BASE["website_user_id"],
        BASE["domain"],
        BASE["master_password"],
        BASE["account_salt"],
    )
    assert len(derive_argon2_bytes(input_bytes, BASE["account_salt"])) == 32


def test_non_positive_length_is_rejected():
    with pytest.raises(ValueError):
        convert_bytes_to_password(b"abc", 0)

