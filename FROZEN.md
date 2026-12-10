# Frozen solver configuration (2026-12-10, chosen on dev only, before any test or real-data run)

- **Solver.** `src/wordsa.c`: character quadgrams plus λ × word log-probability, with an OCR one-substitution tolerance (penalty 1.5). Search uses parallel tempering with 8 replicas.
- **Language model.** Built from 592,820 clean lines of *New York Herald* OCR (batch dlc_houseleek_ver01): 46M letters, 59,631 words.
- **Selection.** Families are mono, Vigenère p1–8 and Beaufort p1–8. The winner maximises score − PEN × key parameters.
- **Frozen values.** λ = 2.0, PEN = 3.0, effort = 1.0 (mono 4 restarts × 600 sweeps; poly 2 × 300 per period).
- **Dev result** (60 items, key recovery: ≥ 90% of letters correct on the clean ciphertext): 56/60. The λ = 4 probe also gave 56/60.
- **Benchmark plaintexts.** PERSONAL ads from a different batch (dlc_juneberry_ver01), with a dev/test split by ad.
- **Independent benchmark.** Clay (1881) is never used in training or tuning.

## Re-screen and verification protocol (frozen 2026-12-10, before any survivor was inspected)

**Screen.** `bin_wordsa_batch` runs with effort 0.25 and max period 8 over `data/pool.tsv`: 68,031 candidates of 40–200 letters with distinct-word ratio ≥ 0.5, drawn from the agony-ciphers Herald 1844–1879 pools and Papers Past 1860–1881. Dev recall at this effort: 56/60, the same as at full effort.

**Survivor.** A candidate survives if its dictionary-word rate is ≥ 0.6 **and** it is not an identity reading. Identity means:
- a Vigenère or Beaufort key that maps text to itself, **or**
- at least 50% of decrypted words equal to the printed words.

**Verification**, per survivor:
1. The real text is re-solved at full effort (1.0). Thirty controls are solved at effort 0.25: 20 letter-shuffled and 10 type-shuffled (repetition kept).
2. **C1.** The real best score per letter beats every control's best score per letter by ≥ 0.15.
3. **C2.** The real dictionary rate is ≥ 0.6 and beats every control's dictionary rate by ≥ 0.3.
4. **C3. Blind second solve.** A separate agent gets only the ciphertext and recovers the same plaintext, without our key or reading.
5. **C4. Context.** The reading makes sense for the ad, its date and its column.

All four must pass before anything is claimed.
