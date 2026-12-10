# personals-solver

A solver for **short (40–200 letters), word-divided, OCR-damaged** classical ciphertexts, the kind printed in 19th-century newspaper "personal" (agony) columns. It comes with a benchmark that has a frozen dev/test split.

*Developed with AI assistance (Claude, Anthropic). Code, data provenance, frozen settings and every result are in this repo for audit.*

## Method
- **Language model.** Character quadgrams and word frequencies from 592,820 clean lines of *New York Herald* OCR (Chronicling America bulk batch `dlc_houseleek_ver01`): 46M letters, 59,631 words.
- **Scoring.** Quadgram log-probability plus λ × word log-probability for each ciphertext word. A word one OCR substitution away from a dictionary word gets a penalised word score (wildcard hash table).
- **Search.** Parallel tempering with 8 replicas and restarts. Families: monoalphabetic, Vigenère periods 1–8 and Beaufort periods 1–8 (Caesar and Atbash are special cases). The winning family is chosen by penalised score: score − 3 × key parameters.
- **Frozen settings** (chosen on dev only): `FROZEN.md`, with hashes in `FROZEN.sha256`.

## Benchmark
- **Plaintexts.** Clean PERSONAL-column ads from a *different* Herald batch (`dlc_juneberry_ver01`), split by ad into dev and test.
- **Encipherment.** Caesar, Atbash, monoalphabetic, Vigenère and Beaufort (periods 2–6).
- **OCR noise.** Applied at 0%, 3% and 6% (`src/noise.py`): confusable-letter substitutions plus deletions.
- **Metric.** Key recovery: the recovered key decrypts the undamaged ciphertext with ≥ 90% of letters correct.

| Test set (held out; settings frozen on dev) | Recovered |
|---|---|
| All (300) | **279/300 (93%)** |
| Caesar / Atbash | 65/65 · 62/62 |
| Monoalphabetic | 51/56 |
| Vigenère / Beaufort (periods 2–6) | 51/59 · 50/58 |
| OCR noise 0% / 3% / 6% | 112/114 · 92/98 · 75/88 |
| Length < 80 / 80–140 / 140+ letters | 109/120 · 114/119 · 56/61 |

**Comparison** with the earlier battery (agony-ciphers), on the same 120 test items. The common metric is decryption similarity ≥ 0.85.

| | New solver | Old battery |
|---|---|---|
| All | **110/120** | 103/120 |
| Monoalphabetic | **26/26** | 19/26 |
| Vigenère | 15/23 | 15/23 |
| 6% noise | **29/37** | 25/37 |

**Real ads.** Clay (1881), *The Agony Column of the Times*, 34 enciphered ads with known readings, never used for training or tuning:

| | New solver | Old battery |
|---|---|---|
| Score | 28/34 | 30/34 |

The old battery's reference readings were produced by simple-key decryption, which biases this comparison towards it. Neither solver reads the short individual "Fanny" ads alone (1/5).

**Limitations.**
- Homophonic and nomenclator systems are **not** supported. Short Latin-letter personals almost never use them, and at 40–200 letters they are not identifiable.
- Playfair is out of reach at these lengths: the earlier battery's recovery was 0/40.
- The language model is US newspaper English of the 1840s–70s.

## Usage
```
gcc -O2 -o bin_wordsa_batch src/wordsa_batch.c -lm
printf 'id1\tHPU OPUFT TPSSZ ZPV XFSF TP JMM\n' | ./bin_wordsa_batch data/quad_period.f32 data/words_period.tsv 2.0 3.0 1.0 8 1
```
The output columns are: id, family + period, score, penalised score, dictionary-word rate, plaintext, key.

The quadgram file `quad_period.f32` is attached to the v1.0.0 release. Rebuild the language model with `src/build_lm.py`, using the corpus from `.github/workflows/corpus.yml`. Rebuild the benchmark with `src/bench.py`.

## Re-screen of real candidate pools (protocol frozen in `FROZEN.md` before inspection)

The pool held 68,031 candidate ads of 40–200 letters: *New York Herald* 1844–1879 (23,011) and Papers Past (NZ) 1860–1881 (45,020).

| Stage | Count |
|---|---|
| Survivors after the screen (dictionary rate ≥ 0.6, not an identity reading) | 610 |
| Passed both control criteria (30 shuffled controls) | 4 |
| **Verified new decryptions** | **0** |

All four control-passing items were false positives:
- three were OCR-garbled English "solved" by near-identity keys;
- one was a repetitive table.

They led to a disclosed conservative rule (R1). R1 rejects 0 of 345 true keys.

**Interpretation.** The solver's benchmark recall is about 93% on simulated ads, but candidate generation upstream still limits recall on real pages (see agony-ciphers). Enciphered personals were rare in these pools; within the pools, we found no undiscovered substitution or Vigenère personal.
