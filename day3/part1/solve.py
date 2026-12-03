#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
import fileinput
from itertools import combinations

matches = set()
squares = 0
for row, line in enumerate(fileinput.input()):
    # list of tree indices
    trees = [i for i, c in enumerate(line) if c == "#"]
    # possible top or bottom corner combinations
    corners = list(combinations(trees, 2))

    # for each corner combination, record it as a possible top corners to check later, and check if it's a bottom
    # corners combination for a previously recorded top
    for c in corners:
        # generate a signature for the square bottom that will match this top.
        # first element is the matching row, which is the current row plus the distance between the two top corner elements
        # second and third elements are just the corner indices
        bot_match_sig = (row + c[1]-c[0], c[0], c[1])

        # generate a signature to match with a previous top that made a bottom match signature.
        top_match_sig = (row, c[0], c[1])
        
        matches.add(bot_match_sig)

        # see if we match a top and record it. 
        if top_match_sig in matches:
            squares += 1

print(squares)
