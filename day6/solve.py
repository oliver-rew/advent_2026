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

# separate dict for part two to map node num to coordinates. Could combin
# with above, but that's ok
pos_map = {} 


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
print("nodes", len(nodes))
print("size", size)
assert len(corners) == 4
assert len(edges) == (size-2) * 4 # corners not included in edges
assert len(fill) == len(nodes) - len(edges) - len(corners)

# print(nodes)

# build the empty grid
grid = [[math.nan] * size for _ in range(size) ]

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

# FUTURE: ...while staring at the tiles in my shower, I thought of a mild (~4x) optimization to below.
# Instead of visiting every grid position, we could start at a corner and visit exactly one quarter of
# the grid by moving outward from previously visited nodes until we reach the center. Not gonna do that for now...

# map nodes left to right, top to bottom
for i in range(size):
    for j in range(size):
        first_row = i == 0
        last_row = i == size-1
        first_column = j == 0
        last_column = j == size-1
        middle_row = not (first_row or last_row)
        middle_column = not (first_column or last_column)
        initially_seeded = first_row and j < 2

        ## Cadidate Cases (always selecting only unmapped)

        # - first row, first two columns: preseeded
        if initially_seeded:
            continue

        # - middle or last row, first column: from above
        elif (middle_row or last_row) and first_column:
            next_node = [n for n in nodes[grid[i-1][j]] if n not in mapped]

        # - first/last row, middle columns: from left node with 3 neighbors
        elif (first_row or last_row) and middle_column:
            next_node = [n for n in nodes[grid[i][j-1]] if n not in mapped and len(nodes[n]) == 3]

        # - first/last row, last column: from left node with 2 neighbors
        elif (first_row or last_row) and last_column:
            next_node = [n for n in nodes[grid[i][j-1]] if n not in mapped and len(nodes[n]) == 2]

        # - middle row, middle and last column, from left, candidate with 2 mapped neighbors (above and left)
        elif middle_row and (middle_column or last_column):
            next_node = [n for n in nodes[grid[i][j-1]] if n not in mapped and len(nodes[n].intersection(mapped)) == 2]
        else:
            raise ValueError(f"wat {i} {j}")
        
        assert len(next_node) == 1, next_node
        next_node = next_node[0]

        grid[i][j] = next_node
        pos_map[next_node] = (i,j,)
        mapped.add(next_node)

# print(len(mapped))
# print(grid)

def rotate_grid(g):
    # straight from stack overflow, how retro!
    return list(zip(*g[::-1]))

def hflip_grid(g):
    return [row[::-1] for row in g]

def vflip_grid(g):
    return g[::-1]

# X,Y
target_1 = (47,30)
target_2 = (29,59)
target_3 = (47,30)

# print the grid
def print_grid():
    pmap = {}
    for i, row in enumerate(grid):
        for j, column in enumerate(row):
            print(f"{column:4} | ", end="")
            pmap[column] = (i,j,)

        print()
    print(1, pmap[1])
    print(2, pmap[2])
    print(3, pmap[3])
    print(2026, pmap[2026])

    y1,x1 = pmap[1]
    x_off, y_off = target_1[0] - x1, target_1[1] - y1

    for n in pmap.keys():
        cur = pmap[n]
        pmap[n] = (cur[0] + y_off, cur[1] + x_off)
    print("mapped")
    print(1, pmap[1])
    print(2, pmap[2])
    print(3, pmap[3])
    print(2026, pmap[2026])




            

print("rot 0")
print_grid()
print("rot 90")
grid = rotate_grid(grid)
print_grid()
print("rot 180")
grid = rotate_grid(grid)
print_grid()
print("rot 270")
grid = rotate_grid(grid)
print_grid()
print("vert flip")
grid = vflip_grid(grid)
print_grid()


print("center", grid[size//2][size//2])
