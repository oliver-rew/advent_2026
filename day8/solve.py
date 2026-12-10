#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
import fileinput
import re
from collections import deque
from time import time

seed, start, length = None, None, None

for line in fileinput.input():
    if match := re.match("^Seed: (.*)$", line.strip()):
        seed = match[1]
    elif match := re.match("^Password start: (.*)$", line.strip()):
        start = int(match[1])
    elif match := re.match("^Password length: (.*)$", line.strip()):
        length = int(match[1])

print("parms:", seed, start, length)
prefix = []

# calculate how many steps are needed to get the required sequence length
# TODO: there is almost certainly a way to math this :|
seq_len = len(seed)
max_steps = 1
while seq_len < start + length:
    max_steps +=1 
    seq_len += max_steps
print(f"max steps: {max_steps}; seq len: {seq_len}")

# calculate the minimum prefix length required to finish the final sequence length.
# this is a tiny fraction of the sequence length since steps just grow linearly
# while the sequences grows exponetially(quadratically?).
# TODO I think this is off by one (too big), but don't think it matters
minimum_prefix_len = len(seed) + 2*max_steps

print(f"min prefix len: {minimum_prefix_len}")

# build a prefix long enough to generate the full sequence
prefix = list(seed)
i = 0
while len(prefix) < minimum_prefix_len: 
    # print(f"step {i+1:3}: {''.join(prefix)}")
    step = i+1
    prefix += list(reversed(prefix[i:i+step]))
    i += 1

# We are assuming the password sits within the second to last and last steps. It can be 
# solved without this assumption, this just keeps it a little easier
assert length < (2*max_steps)-1


# generate a suffix with the second to last and last step appends
suffix = (list(reversed(prefix[(max_steps-2):(max_steps-2)+(max_steps-1)])) + 
          list(reversed(prefix[(max_steps-1):(max_steps-1)+max_steps])))

# find the sequence position of the first char in the suffix 
suffix_start_pos = seq_len - max_steps - (max_steps-1) + 1

# find where the password starts (0 indexed, not position) based on the target length and suffix position
pw_start_pos = start - suffix_start_pos - 1

# Extract the password!
pw = suffix[pw_start_pos:pw_start_pos+length]

print(f"Password: {"".join(pw)}")
