#!/usr/bin/env python3
"""Generate test keys for secp256k1 collision search (C++ program).
Run this on Vastai to get test keys.
"""

import random
from ecdsa import SECP256k1
from ecdsa.ellipticcurve import Point, INFINITY

G = SECP256k1.generator
ORDER = SECP256k1.order
P = SECP256k1.curve.p()

def compress(pt):
    x = pt.x(); y = pt.y()
    prefix = b'\x02' if y%2 == 0 else b'\x03'
    return (prefix + x.to_bytes(32, 'big')).hex()

# Small test: collision at triangular offset 55 (step 10)
priv_c = random.randint(1, ORDER - 1)
C = priv_c * G

# A is at offset 55 from C (triangular number = 10*11/2)
offset_A = 55
A = C + (offset_A * G)

# B is at offset 100 from C
offset_B = 100
B = C + (offset_B * G)

print("Test keys (collision at triangular step 10, offset 55):")
print(f"A: {compress(A)}")
print(f"B: {compress(B)}")
print(f"C: {compress(C)}")
print()
print("Verify A = C + 55*G:", A == C + (55 * G))
print("Verify B = C + 100*G:", B == C + (100 * G))
