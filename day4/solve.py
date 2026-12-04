#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
import fileinput
from itertools import combinations

# from max length (start len minus trailing ???) to min length (num of unique chars),
# mod chars into lower pos, keep shortest

total = 0

# first, 
codes = [line for line in fileinput.input()]
# # print(codes)

for code in codes:
    # print(">========")
    # print(">code", code)
    # first, sanitize each code and strip all trailing ? because they don't matter
    code = code.rstrip().rstrip("?")
    # print(">stripped", code)

    if not code:
        total += 1
        # print(">PASS any code")
        continue
    

    # max instructions will be the starting length of the (rstriped) code 
    max_ins = len(code)
    # theoretical min is the number of unique non-? chars
    min_ins = len(set(code.replace("?", "")))
    # print(">max/min", max_ins, min_ins)

    # start from the max and try to compress it
    min_code = list(code)

    # from max-1 to min, find the small code that works
    for test_len in range(max_ins-1, min_ins-1, -1):
        shortened = list(code[:test_len])
        # print(">  try test len shortened", test_len, shortened)

        # for each char in the substring past the test length, try to compress it into the test len
        for i in range(max_ins-1, test_len-1, -1):
            # compress the char into a lower position
            new_idx = i % test_len

            # compressing char from src to dst
            src = code[i] 
            dst = shortened[new_idx] 
            
            # print(f">    {i} -> {new_idx} src={src} dst={dst}")
            
            # If the dest or src is not a wildcard, and they aren't the same char, this test length will not work.
            # This logic can deifnitely be reduced, but it's giving me a headache thinking about it :)
            if src != dst and dst != "?" and src != "?":
                # print(">  FAIL")
                break

            # if src is not a wildcard, move the src to dst so mark the position
            if src != "?":
                shortened[new_idx] = src
            # print(">    SHORTENED", shortened)
            
        else:
            # if the compression loop completed, we found a new minimum length
            min_code = shortened
            # print(">  PASS", min_code, len(min_code))

    print(f"code '{code}' -> '{"".join(min_code)}' (length {len(min_code)})")
    total += len(min_code)

print("##### Total:", total)


