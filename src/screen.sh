#!/bin/bash
# resumable 2-way screen of data/pool.tsv with frozen config (effort 0.25, maxper 8)
cd /home/frost/personals-solver
for h in 0 1; do
  ( touch results/screen_$h.tsv
    python3 -c "
import sys
done={l.split('\t',1)[0] for l in open('results/screen_$h.tsv')}
for i,l in enumerate(open('data/pool.tsv')):
    if i%2==$h and l.split('\t',1)[0] not in done: sys.stdout.write(l)
" | nice -n19 ./bin_wordsa_batch data/quad_period.f32 data/words_period.tsv 2.0 3.0 0.25 8 1 >> results/screen_$h.tsv ) &
done
wait
