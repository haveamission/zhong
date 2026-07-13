#!/usr/bin/env python3.11
"""
500-sample diff: baseline vs ASPECT-fixed (no LOC).
Uncapped reading counts. Derivation capture for changed items.
Classifies new readings by whether spine contains rbst-np-place-adp.
"""
import subprocess, sys, re, json

ACE = "/Users/andy/Desktop/Projects/GrammarRuleGen/ace/target/release/ace"
BASELINE_IMG = "/tmp/zhs_e7d6715.image"
FIXED_IMG = "/tmp/zhs_aspect_fixed_noloc.image"
TEST_FILE = "/Users/andy/Desktop/Projects/GrammarRuleGen/test_sample_500_spacy.txt"
YY_SCRIPT = "/Users/andy/Desktop/Projects/GrammarRuleGen/scripts/yy_batch2.py"

# Step 1: Run yy_batch2.py for both images with --no-split to get per-sentence results
# Actually, yy_batch2.py does comma-splitting. We need per-chunk results mapped back.
# But for reading count comparison, we use the standard pipeline.
# The issue: yy_batch2 aggregates chunks into per-sentence readings (min of chunk readings).
# For uncapped counts, we need to modify the approach.

# Simpler: run yy_batch2.py normally for both images, capture per-sentence readings.
# But yy_batch2 uses -1 flag. We need to modify or work around.

# Actually, yy_batch2 has --tsdb-stdout and captures readings from output.
# The -1 flag in yy_batch2 gives 1 result max but readings count is still total.
# Let me verify: the (:readings . N) field in tsdb output gives TOTAL readings found,
# not capped. The -1 just limits which derivations are unpacked.
# Actually no - -1 limits the search. Let me check by using -n with a high cap.

# For this diff, let's parse directly without yy_batch2 modification.
# We'll run the yy_batch2 pipeline but modify the ACE flags.

# Actually the simplest approach: run yy_batch2.py as-is for both images.
# The (:readings . N) count from ACE -1 is the number found before stopping.
# For a proper uncapped count, we'd need to remove -1. But that would be very slow.
# 
# Compromise: use -n 50 instead of -1. This gives up to 50 results and a more
# accurate readings count while still being feasible.
#
# But yy_batch2.py hardcodes -1. We need to patch it or run our own pipeline.
# Let's run our own pipeline using the same methodology.

print("This script needs to be run differently. See below.", file=sys.stderr)
