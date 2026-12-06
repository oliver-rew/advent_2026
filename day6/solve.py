#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
import fileinput
from collections import defaultdict
import math

# dict mapping node num to set of adjacent nodes
nodes = defaultdict(set)

# map out the node list
for line in fileinput.input():
    src, dsts = line.split("-")
    src = int(src)
    dsts = {int(dst) for dst in dsts.split(",")}
    for dst in dsts:
        # bidirectional
        nodes[src].add(dst)
        nodes[dst].add(src)

size = int(math.sqrt(len(nodes)))
assert size ** 2 == len(nodes) # make sure it's actually a sqaure
assert size % 2 == 1 # it better be odd if we're finding the center

corners = [s for s,d in nodes.items() if len(d) == 2]
edges = [s for s,d in nodes.items() if len(d) == 3]
fill = [s for s,d in nodes.items() if len(d) == 4]

print("size", size)
assert len(corners) == 4
assert len(edges) == (size-2) * 4 # corners not included in edges
assert len(fill) == len(nodes) - len(edges) - len(corners)

print(nodes)

# build the empty grid
grid = [[math.nan] * size for _ in range(size) ]
print(grid)

# the problem doesnt define a rotation, so for consistency we will consider the top left
# to be the smallest corner and next one in the row to be its small neighbor
top_left = min(corners)
right_of_top_left = min(nodes[top_left])
assert right_of_top_left in edges 

# seed the grid and rotation
grid[0][0] = top_left
grid[0][1] = right_of_top_left

# tracks which nodes we've already mapped
mapped = {top_left, right_of_top_left}

# map nodes left to right, top to bottom
for i in range(size):
    for j in range(size):
        print("===========", i,j)
        initially_seeded = i == 0 and j < 2
        first_or_last_row = i == 0 or i == size-1 
        first_column = j == 0
        last_column = j == size-1 #TODO remove
        
        # skip the initially seeded nodes
        if initially_seeded:
            continue

        # in first column, candidates come from above
        if first_column:
            candidates = [n for n in nodes[grid[i-1][j]] if n not in mapped]

        # in all other columns, they come from the left
        else:
            candidates = [n for n in nodes[grid[i][j-1]] if n not in mapped]
        print(candidates)

        # in first or last row (traversing top or bottom) ...
        if first_or_last_row:
            # NOTE: first row, first two columns handled by initially_seeded above

            # in first col, we selected non-mapped candidates from the above edge, which there
            # should only be ones because nodes above and right of above were mapped
            if first_column:
                next_node = candidates

            # in the last col, the next is the candidate in the corner AKA just two neighbors
            elif last_column:
                next_node = [c for c in candidates if len(nodes[c]) == 2]
            # in a middle column, the next is the candidate on the edge AKA three neighbors
            else:
                next_node = [c for c in candidates if len(nodes[c]) == 3]

        # in middle rows the next node is the...
        else:
            # in first col, we selected non-mapped candidates from the above node, which there
            # should only be one because nodes above and right of above were mapped
            if first_column:
                next_node = candidates

            
            # in all other columns, we selected non-mapped candidates from the left. The left node will 
            # have both a below and right unmapped neighbor, so to select the one on the right we select
            # the candidate with two mapped neighbors (above and left) and not just one (above)
            else:
                assert len(candidates) == 2 # should only have two, right and below of the left node
                # select the next_node from the candidates with just two mapped neighbors
                next_node = [c for c in candidates if len(nodes[c].intersection(mapped)) == 2]

        assert len(next_node) == 1, next_node

        grid[i][j] = next_node[0]
        mapped.add(next_node[0])

print(len(mapped))
print(grid)

print("center", grid[size//2][size//2])




