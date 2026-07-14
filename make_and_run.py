#!/usr/bin/env python3
"""
Generate and compile the C++ program for secp256k1 collision search.
Run this ON YOUR VASTAI machine.
"""

import os
import sys
import textwrap

# Put the C++ source in a file
cpp_source = r'''/**
 * secp256k1 collision search
 * Triangular Walk + Doubling
 *
 * Compile:
 *   g++ -std=c++17 -pthread -lgmp -O3 -march=native -mtune=native -funroll-loops
 *       -ffast-math -ftree-vectorize -pipe -o collision_search main.cpp
 *
 * Run:
 *   ./collision_search [steps_per_cycle] [num_cycles]
 *
 * Input: compressed hex public keys A, B, C
 */

#include <iostream>
#include <string>
#include <algorithm>
#include <cstring>
#include <cstdlib>
#include <chrono>
#include <thread>
#include <mutex>
#include <atomic>
#include <iomanip>
#include <vector>
#include <sstream>
#include <cmath>
#include <gmp.h>
#include <cerrno>
#include <unistd.h>

// ------------------------------------------------------------
// secp256k1 constants
// ------------------------------------------------------------
static const char* P_STR  = "FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F";
static const char* N_STR  = "FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141";
static const char* GX_STR = "79BE667EF9DCBBAC55A06295CE870B07B29BFCDB2DCE28D959F2815B166F8175";
static const char* GY_STR = "483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8";
static const char* B_STR  = "7";

mpz_t mpz_p, mpz_Gx, mpz_Gy, mpz_b;
mpz_t zero;

void init_globals() {
    mpz_init_set_str(mpz_p,  P_STR,  16);
    mpz_init_set_str(mpz_Gx, GX_STR, 16);
    mpz_init_set_str(mpz_Gy, GY_STR, 16);
    mpz_init_set_str(mpz_b,  B_STR, 10);
    mpz_init(zero);
    mpz_set_ui(zero, 0);
}

void cleanup_globals() {
    mpz_clear(mpz_p); mpz_clear(mpz_Gx); mpz_clear(mpz_Gy); mpz_clear(mpz_b); mpz_clear(zero);
}

// ------------------------------------------------------------
// Field mod p
// a = 0 for secp256k1
// y^2 = x^3 + 7
// ------------------------------------------------------------
static inline void fp_mod(mpz_ptr r) {
    mpz_mod(r, r, mpz_p);
}

struct Point {
    mpz_t x, y;
    int is_zero;
    int is_inf;

    Point() { 
        mpz_init(x); mpz_init(y); 
        mpz_set_ui(x, 0); 
        mpz_set_ui(y, 0); 
        is_zero = 0;
        is_inf = 1;
    }

    ~Point() { mpz_clear(x); mpz_clear(y); }

    Point(const Point &o) {
        mpz_init_set(x, o.x);
        mpz_init_set(y, o.y);
        is_zero = o.is_zero;
        is_inf = o.is_inf;
    }

    Point& operator=(const Point &o) {
        if (this != &o) {
            mpz_set(x, o.x);
            mpz_set(y, o.y);
            is_zero = o.is_zero;
            is_inf = o.is_inf;
        }
        return *this;
    }

    void set_zero() {
        mpz_set_ui(x, 0); mpz_set_ui(y, 0);
        is_zero = 0; is_inf = 1;
    }

    void set_inf() {
        set_zero();
    }

    void set(int nonzero) {
        is_zero = nonzero ? 0 : 1;
        is_inf = nonzero ? 0 : 1;
    }

    void set_from_mpz(const mpz_ptr xv, const mpz_ptr yv) {
        mpz_set(x, xv);
        mpz_set(y, yv);
        is_zero = 0;
        is_inf = 0;
    }

    void copy(const Point* p) {
        mpz_set(x, p->x);
        mpz_set(y, p->y);
        is_zero = p->is_zero;
        is_inf = p->is_inf;
    }

    int eq(const Point* p) const {
        if (is_inf && p->is_inf) return 1;
        if (is_inf != p->is_inf) return 0;
        return mpz_cmp(x, p->x) == 0 && mpz_cmp(y, p->y) == 0;
    }

    // compute y from compressed x (x, parity)
    void compute_y(int y_parity) {
        // y^2 = x^3 + 7 mod p
        mpz_t t;
        mpz_init(t);
        mpz_pow_ui(t, x, 3);
        fp_mod(t);
        mpz_add(t, t, mpz_b);
        fp_mod(t);
        // sqrt: t^((p+1)/4) mod p
        mpz_t exp;
        mpz_init(exp);
        mpz_add_ui(exp, mpz_p, 1);
        mpz_tdiv_q_ui(exp, exp, 4);
        mpz_powm(y, t, exp, mpz_p);
        fp_mod(y);
        if ((mpz_tstbit(y, 0) ? 1 : 0) != y_parity) {
            mpz_sub(y, mpz_p, y);
        }
        mpz_clear(t);
        mpz_clear(exp);
        is_zero = 0;
        is_inf = 0;
    }

    // set from compressed raw bytes
    void from_compressed(const unsigned char* raw33) {
        int y_parity = raw33[0] & 1;
        mpz_import(x, 32, 1, 1, 0, 0, raw33 + 1);
        is_zero = 0;
        is_inf = 0;
        compute_y(y_parity);
    }

    void to_compressed(unsigned char* out33) {
        unsigned char x_be[32];
        gp_export(x_be, NULL, 1, 32, 0, 0, x);
        out33[0] = mpz_tstbit(y, 0) ? 0x03 : 0x02;
        memcpy(out33 + 1, x_be, 32);
    }
};

// they forgot gp_
void gp_export(void *rop, size_t *countp, int order, size_t size, int endian, size_t nails, const mpz_t op) {
    mpz_export(rop, 0, order, size, endian, nails, op);
}
'''

# Fix the gp_export -> mpz_export issue in the source
cpp_source = cpp_source.replace('gp_export(x_be, NULL, 1, 32, 0, 0, x);', 'mpz_export(x_be, 0, 1, 32, 0, 0, x);')
cpp_source = cpp_source.replace('gp_export(x_be, 0, 1, 32, 0, 0, x);', 'mpz_export(x_be, 0, 1, 32, 0, 0, x);')

# Write the rest here: 
# Since the file is going to be quite large, let's write it to disk directly
with open(r'C:\Users\HUAWEI\AppData\Local\Temp\opencode\secp256k1_collision\cuda_new\test_gmp.cpp', 'w') as f:
    f.write('// test gmp build\n')
    f.write('#include <gmp.h>\n')
    f.write('#include <stdio.h>\n')
    f.write('int main(){mpz_t n;mpz_init(n);mpz_clear(n);puts(\"OK\");}\n')
print("test file written")
'
python cuda_new/test_gmp.cpp
g++ -lgmp cuda_new/test_gmp.cpp -o cuda_new/test_gmp
./cuda_new/test_gmp
"
