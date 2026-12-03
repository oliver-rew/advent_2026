#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
import fileinput
from itertools import combinations

# Bleh, we could run combinations() on every possible tree, would that be faster???   

# record all the tree positions in all rows
rows = []
for row, line in enumerate(fileinput.input()):
    # list of tree indices
    trees = [i for i, c in enumerate(line) if c == "#"]
    rows.append(trees)

corners = set()

combs = 0

# for each tree in each row, look for pairs of corners _from_ the top left corner(top left when unrotated, but can be rotated <90 CW). 
# i.e. we are looking for trees in any column to the right of the current tree column, in the current and every below row.
for i, row in enumerate(rows):
    # print("row", i)
    # for each tree, assume it's the top left and find the top right
    for tree_col in row:
        # print("  tree col", tree_col)
        # search for combinations in the current row and below
        for j, r2 in enumerate(rows[i:]):
            # print("    row2", j)
            # search for combinations in the next column and further right
            for t2 in r2:
                # print("      tree col 2", t2)
                if t2 > tree_col:
                    # generate the left and right corner pairs that make a line
                    line = ((i, tree_col), (i+j, t2), )
                    # print("      line", line)

                    # first, check if we've previously record this as a line that makes rectangle, and record it
                    if line in corners:
                        # print("      MATCH", line)
                        combs += 1

                    # calculate the 1d distances between the top line corners
                    y_dist, x_dist = j + i - i, t2 - tree_col # + i - i just for understanding
                    # print("      y dist:", y_dist, "x_dist:", x_dist)

                    # calculate the bottom line that makes a square with the bottom line
                    bot_line = ((i+x_dist,tree_col-y_dist),(i+j+x_dist, t2-y_dist),)

                    # see if any of the bottom line is out of range
                    if bot_line[0][0] >= len(rows) or bot_line[1][0] >= len(rows) or bot_line[0][1] < 0 or bot_line[1][1] < 0:
                        # print("      bot line out of range")
                        continue
                    # print("      bot line", bot_line)

                    corners.add(bot_line)

print(combs)
