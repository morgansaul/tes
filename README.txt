== Secp256k1 Collision Search (C++ with OpenSSL) ==

Files:
  collision_search.cpp  - main C++ program
  test_keys.py          - Python script to generate test keys

To compile on Vastai (Ubuntu):

  # Install OpenSSL dev headers if needed:
  apt-get update && apt-get install -y libssl-dev

  # Compile:
  g++ -std=c++17 -O3 -march=native -mtune=native -funroll-loops \
      -pthread -lssl -lcrypto \
      -o collision_search collision_search.cpp

  # Run quick test (small steps + few cycles):
  python test_keys.py
  ./collision_search 10 3
  
  # Full run (10B steps, 70 cycles, 8 threads):
  ./collision_search 10000000000 70 8

The program prompts for 3 compressed hex public keys (A, B, C).
Copy-paste them from the test_keys.py output (or your own keys).
