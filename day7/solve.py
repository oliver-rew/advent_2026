#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
import fileinput
import math
import re
from dataclasses import dataclass
from collections import defaultdict, deque
import random

@dataclass(eq=True, frozen=True)
class CoordLoc:
    seq: str
    x: int
    y: int

    regex = re.compile(r"^(.*) is at (.*),(.*)$")
    
    @classmethod
    def parse(cls, s: str):
        match = cls.regex.match(s.strip())
        if not match:
            return None
        seq, x, y = match[1], int(match[2]), int(match[3])
        
        return cls(seq, x, y)

@dataclass(eq=True, frozen=True)
class OffsetLoc:
    seq: str
    ref: str
    x_off: int
    y_off: int

    regex = re.compile(r"^(.*) is (.*),(.*) from (.*)$")
    
    @classmethod
    def parse(cls, s: str):
        match = cls.regex.match(s.strip())
        if not match:
            return None
        seq, x_off, y_off, ref = match[1], int(match[2]), int(match[3]), match[4]
        
        return cls(seq, ref, x_off, y_off)

    def to_coord(self, ref: CoordLoc) -> CoordLoc:
        """converts this coffset to a CoordLoc when provide the coordinates of the offset"""
        assert self.ref == ref.seq
        return CoordLoc(self.seq, ref.x+self.x_off, ref.y+self.y_off)

@dataclass(eq=True, frozen=True)
class BetweenLoc:
    seq: str
    ref1: str
    ref2: str

    regex = re.compile(r"^(.*) is between (.*) and (.*)$")
    
    @classmethod
    def parse(cls, s: str):
        match = cls.regex.match(s.strip())
        if not match:
            return None
        seq, ref1, ref2 = match[1], match[2], match[3]
        
        return cls(seq, ref1, ref2)

    def to_coord(self, ref1, ref2):
        assert self.ref1 == ref1.seq and self.ref2 == ref2.seq
        return CoordLoc(self.seq, ref1.x + (ref2.x-ref1.x)//2, ref1.y + (ref2.y-ref1.y)//2)

# dict maps the sequence name to the list of non-coord location descriptors
loc_map = defaultdict(list)

# dict of sequence strings to CoordLoc (fully mapped)
coords = {}

def save_coord(loc):
    assert isinstance(loc, CoordLoc), f"{loc} {type(loc)}"
    if existing := coords.get(loc.seq):
        # print(f"WARN: saving {loc} again" )
        if loc != existing:
            raise Exception(f"new loc {loc} does not match existing {loc}")
        return
    # print(f"COORD:", loc)
    coords[loc.seq] = loc



# all seen sequence strings, so we can tell how many are found
all_seqs = set()

# parse all the descriptors
for line in fileinput.input():
    # save fully mapped coordslocs
    if desc := CoordLoc.parse(line):
        # duplicate are alright only if they are identical
        assert desc.seq not in coords or coords[desc.seq] == desc
        save_coord(desc)
        all_seqs.add(desc.seq)

    elif desc := OffsetLoc.parse(line):
        loc_map[desc.seq].append(desc)
        all_seqs.update([desc.seq, desc.ref])

        # invert the offset and add the deescroptor too
        inverted = OffsetLoc(seq=desc.ref, ref=desc.seq, x_off=desc.x_off*-1, y_off=desc.y_off*-1)
        loc_map[inverted.seq].append(inverted) 

    elif desc :=  BetweenLoc.parse(line):
        loc_map[desc.seq].append(desc)
        all_seqs.update([desc.seq, desc.ref1, desc.ref2])
        # TODO later on we could add more between locs if we find unmapped betweenloc descriptors with two mapped relations 
    else:
        raise Exception("wat")


    # print(line.strip(), "->", desc)

# add some synthetic descriptors based on known relationships

# Add inverted offset descriptors  # IN PROGRESS
for locs in loc_map.values()
    for loc in locs:
        if isinstance(loc, OffsetLoc):
            # invert the offset and add the inverted descriptor
            inverted = OffsetLoc(seq=loc.ref, ref=loc.seq, x_off=loc.x_off*-1, y_off=loc.y_off*-1)
            loc_map[inverted.seq].append(inverted) 



def find(loc, max_iters = 0):
    """takes list of location descriptors to search for"""
    # print("find", loc)
    q = deque([loc])

    # dedup set that holds hash of each loc currently in the queue
    # so we can detect and nerf loops
    dedup = set([loc])
    
    iters = 0
    while q:
        # Abort if we've been looking too long. Even with dedup and breadth first search, 
        # it can get into loops among multiple relations
        if max_iters and iters > max_iters:
            raise Exception(f"not found after {max_iters} iterations")
        iters += 1

        l = q.popleft()
        dedup.remove(l)
        assert set(q) == dedup, f"{set(q)} {dedup}"

        # print("find iter", len(q), l)
        if isinstance(l, OffsetLoc):
            # if the offsetloc's ref is mapped, map the offset
            if ref := coords.get(l.ref): 
                mapped = l.to_coord(ref)
                coords[mapped.seq] = mapped
                save_coord(mapped)

            # otherwise find the loc descriptors for BOTH the seq and ref and put them in the queue for processing
            elif locs := loc_map.get(l.ref, []) + loc_map.get(l.seq, []):
                # only add the current node (l) if not added in line above
                if l not in locs:
                    locs += [l]
                # only add the locs that aren't already in the queue
                locs = [i for i in locs if i not in dedup]
                q.extend(locs)
                dedup.update(locs)

            else:
                raise Exception(f"WAT: no locs for offset {l.seq} {l.ref}")

        elif isinstance(l, BetweenLoc):
            seq, ref1, ref2 = coords.get(l.seq), coords.get(l.ref1), coords.get(l.ref2) 
           
            # if both refs are mapped, map the seq
            if ref1 and ref2:
                mapped = l.to_coord(ref1, ref2)
                save_coord(mapped)
            # SANITY CHECK THAT THERE AREN'T ANY WITH A MAPPED SEQ AND REF1
            elif sum(1 for x in [seq, ref1, ref2] if x) > 1:
                raise Exception("WHAT HAPPENED")

            # otherwise find the loc descriptors for BOTH the seq and ref and put them in the queue for processing
            elif locs := loc_map.get(l.ref1, []) + loc_map.get(l.ref2, []) + loc_map.get(l.seq, []):
                # only add the current node (l) if not added in line above
                if l not in locs:
                    locs += [l]
                # only add the locs that aren't already in the queue
                locs = [i for i in locs if i not in dedup]
                q.extend(locs)
                dedup.update(locs)

            else:
                raise Exception(f"WAT: no locs for offset {l.seq} {l.ref1} {l.ref2}")
        else:
            raise Exception(l)



# TODO should handle already mapped shovel
if shovel := loc_map.get("SHOVEL"):
    assert len(shovel) == 1
    find(shovel[0])

loc = coords["SHOVEL"]
print("shovel:", loc)

if x := loc_map.get("X"):
    assert len(shovel) == 1
    find(shovel[0])

loc = coords["SHOVEL"]
print("shovel:", loc)
        

# exhaustively search for unmapped keys, continuing if new are found
last_coords = len(coords.keys())
while True:
    # find unmapped sequences that have some descriptors in loc_map
    unmapped = list(all_seqs - set(coords.keys()))
    print(f"search for {len(unmapped)} unmapped keys")
    unmapped.sort()

    for u in unmapped:
        locs = loc_map.get(u)
        if not locs:
            continue
        locs.sort(key=lambda x:x.seq)
    
        for loc in locs: 
            print("search", loc)
            try:
                find(loc, max_iters = 200) # tried up to 20k with no improvement
            except Exception as e:
                print(f"FAIL: {u} not found: {e}")

        # if u in coords:
        #     print("FOUND:", u)
    if len(coords.keys()) == last_coords:
        print(f"No improvement, {len(unmapped)} unknown sequences, done")
        break
    else:
        print(f"found {len(coords.keys())-last_coords} new coordinates")

    last_coords = len(coords.keys())

# sanity check remaining descriptors 
for locs in loc_map.values():
    for loc in locs:
        # if an offset loc every had a found seq/ref, it should have been mapped to the other
        if isinstance(loc, OffsetLoc):
            assert (loc.seq in coords) == (loc.ref in coords), f"WOAH OFFSET: {loc} {loc.seq in coords} {loc.ref in coords}"
        if loc.seq not in coords:
            print ("NOT FOUND", loc)
            # if between loc not found, it better not have >1 found ref/seq
            if isinstance(loc, BetweenLoc):
                found_refs = set([loc.seq, loc.ref1, loc.ref2]).intersection(set(coords.keys()))
                assert len(found_refs) < 2,f"WOAH BETWEEN: {loc}"



# Part 2: Find the X 

## IDEA: sort found coords by x then y, then walk and find continuous diagonal (+x,+y and +x,-y) lines. Then, find two lines with same center
exit()
locs = sorted(coords.values(), key=lambda x: (x.x,x.y))
min_x, min_y = math.inf, math.inf
max_x, max_y = 0, 0 # don't appear to be negative coords
for i, loc in enumerate(locs):
    if loc.x < min_x:
        min_x = loc.x
    if loc.y < min_y:
        min_y = loc.y
    if loc.x > max_x:
        max_x = loc.x
    if loc.y > max_y:
        max_y = loc.y

print("min x/y", min_x, min_y)
print("max x/y", max_x, max_y)






