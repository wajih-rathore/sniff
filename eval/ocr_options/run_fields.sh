#!/bin/bash
# Field accuracy with AI off on dev, for the current OCR reader and the PP-OCRv6 tiny reader.
set -u
R=$(cd "$(dirname "$0")/../.." && pwd); S=${OCR_BENCH:-$HOME/scratch/ocr-bench}; cd $R/backend
export PATH=$HOME/.local/bin:$PATH SNIFF_OCR_THREADS=4
mkdir -p $S/keep; mv ../.sniff/fast-dev.db* $S/keep/ 2>/dev/null
for v in cur v6tiny; do
  rm -f ../.sniff/fast-dev.db*
  uv run python $R/eval/ocr_options/prep.py $v > $S/prep_$v.log 2>&1
  SNIFF_EVAL_RESULTS=$S/results-$v uv run python ../eval/run_fastindex.py run --split dev --mode off > $S/fields_$v.log 2>&1
  echo "$v done"
done
rm -f ../.sniff/fast-dev.db*; mv $S/keep/fast-dev.db* ../.sniff/ 2>/dev/null
