#!/usr/bin/env python3
"""Generate test public keys for secp256k1 collision search algorithm.

Given a midpoint private key C, offsets d1 and d2 are used to derive:
    A = (C + d1) * G
    B = (C + d2) * G
"""

import secrets
from ecdsa import SECP256k1

curve = SECP256k1
G = curve.generator
n = curve.order


def privkey_to_compressed_hex(key_int: int) -> str:
    point = key_int * G
    prefix = "02" if point.y() % 2 == 0 else "03"
    return prefix + format(point.x(), "064x")


def main():
    c_priv = secrets.randbelow(n - 1) + 1
    offset1 = 12345
    offset2 = 67890

    a_priv = (c_priv + offset1) % n
    b_priv = (c_priv + offset2) % n

    a_pub = privkey_to_compressed_hex(a_priv)
    b_pub = privkey_to_compressed_hex(b_priv)
    c_pub = privkey_to_compressed_hex(c_priv)

    print("=== Public Keys (compressed hex) ===")
    print(f"A = {a_pub}")
    print(f"B = {b_pub}")
    print(f"C = {c_pub}")
    print()
    print("=== Private Keys (decimal) ===")
    print(f"a = {a_priv}")
    print(f"b = {b_priv}")
    print(f"c = {c_priv}")
    print(f"offset1 (a-c) = {offset1}")
    print(f"offset2 (b-c) = {offset2}")
    print()

    a_point = a_priv * G
    b_point = b_priv * G
    c_point = c_priv * G

    offset1_g = offset1 * G
    offset2_g = offset2 * G

    print("=== Verification ===")
    print(f"A == C + offset1*G : {a_point == c_point + offset1_g}")
    print(f"B == C + offset2*G : {b_point == c_point + offset2_g}")
    print(f"offset1*G repr     : ({offset1_g.x()}, {offset1_g.y()})")
    print(f"offset2*G repr     : ({offset2_g.x()}, {offset2_g.y()})")


if __name__ == "__main__":
    main()
