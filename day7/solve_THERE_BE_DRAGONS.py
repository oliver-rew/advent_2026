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
        if loc.seq != existing.seq and loc.x != existing.x and loc.y != existing.y:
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
        # inverted = OffsetLoc(seq=desc.ref, ref=desc.seq, x_off=desc.x_off*-1, y_off=desc.y_off*-1)
        # loc_map[inverted.seq].append(inverted) 

    elif desc :=  BetweenLoc.parse(line):
        loc_map[desc.seq].append(desc)
        all_seqs.update([desc.seq, desc.ref1, desc.ref2])
        # TODO later on we could add more between locs if we find unmapped betweenloc descriptors with two mapped relations 
    else:
        raise Exception("wat")

    # print(line.strip(), "->", desc)

# add some synthetic descriptors based on known relationships


def invert_offsets():
    # Add inverted offset descriptors  
    inverted_descriptors = []
    for locs in loc_map.values():
        for loc in locs:
            if isinstance(loc, OffsetLoc):
                # invert the offset to make a new descriptor
                inverted = OffsetLoc(seq=loc.ref, ref=loc.seq, x_off=loc.x_off*-1, y_off=loc.y_off*-1)
                inverted_descriptors.append(inverted)

    for desc in inverted_descriptors:
        loc_map[desc.seq].append(desc)


# generate synthetic offset descriptors 
def remap_betweens():

    new_offsets = []
    for locs in loc_map.values():
        for loc in locs:
            if isinstance(loc, BetweenLoc):
                s, r1, r2 = loc.seq, loc.ref1, loc.ref2
                
                # get all the offsetlocs for seqs/refs from the between loc
                descs = loc_map.get(s, []) + loc_map.get(r1, []) + loc_map.get(r2, [])
                descs = [d for d in descs if isinstance(d, OffsetLoc)]
                
                # SOMETHINGIS MESSED UP HERE. this log makes no sense:
                # BETWEEN BetweenLoc(seq='GG', ref1='X', ref2='DFVGMW') [OffsetLoc(seq='GG', ref='PPSS', x_off=119, y_off=227), OffsetLoc(seq='DFVGMW', ref='JBSNB', x_off=-131, y_off=-33)] [OffsetLoc(seq='DFVGMW', ref='GG', x_off=119, y_off=227), OffsetLoc(seq='DFVGMW', ref='PPSS', x_off=238, y_off=454), OffsetLoc(seq='DFVGMW', ref='DFVGMW', x_off=-131, y_off=-33), OffsetLoc(seq='DFVGMW', ref='JBSNB', x_off=-262, y_off=-66)]
                
                # Also, we should initially map all sequences/refs to all locs that reference them, then resolve them in find(). This would mean we dont need inverted offset locs
                #
                # remap the offsets to new synthetic offsets
                new_offs = []
                for d in descs:
                    # for each offsetloc with two of the three seqs/refs from the between loc,
                    # create two more offset descriptors based on the relationships defined by
                    # the between loc

                    # Example: if offset is s to r1, create r2 to s and r2 to r1
                    if s == d.seq and r1 == d.ref:
                        new_offs.extend([OffsetLoc(seq=r2, ref=s, x_off=d.x_off, y_off=d.y_off),
                                    OffsetLoc(seq=r2, ref=r1, x_off=2*d.x_off, y_off=2*d.y_off)])

                    elif r1 == d.seq and s == d.ref:
                        new_offs.extend([OffsetLoc(seq=s, ref=r2, x_off=d.x_off, y_off=d.y_off),
                                    OffsetLoc(seq=r1, ref=r2, x_off=2*d.x_off, y_off=2*d.y_off)])

                    elif s == d.seq and r2 == d.ref:
                        new_offs.extend([OffsetLoc(seq=r1, ref=s, x_off=d.x_off, y_off=d.y_off),
                                    OffsetLoc(seq=r1, ref=r2, x_off=2*d.x_off, y_off=2*d.y_off)])

                    elif r2 == d.seq and s == d.ref:
                        new_offs.extend([OffsetLoc(seq=s, ref=r1, x_off=d.x_off, y_off=d.y_off),
                                    OffsetLoc(seq=r2, ref=r1, x_off=2*d.x_off, y_off=2*d.y_off)])
                    # r1 -> r2 and r2 -> r1 corner to corner offsets generate slightly different from above 
                    elif r1 == d.seq and r2 == d.ref:
                        new_offs.extend([OffsetLoc(seq=r1, ref=s, x_off=d.x_off/2, y_off=d.y_off/2), 
                                    OffsetLoc(seq=r2, ref=s, x_off=-d.x_off/2, y_off=-d.y_off/2)])
                    elif r2 == d.seq and r1 == d.ref:
                        new_offs.extend([OffsetLoc(seq=r2, ref=s, x_off=d.x_off/2, y_off=d.y_off/2), 
                                    OffsetLoc(seq=r1, ref=s, x_off=-d.x_off/2, y_off=-d.y_off/2)])
                    else:
                        print(f"no matching offsets found", d)
                
                print("BETWEEN", loc, s, r1, r2, descs, new_offs)
                new_offsets.extend(new_offs)

    for desc in new_offsets:
        loc_map[desc.seq].append(desc)

for _ in range(20):
    # invert offsets first
    invert_offsets()
    remap_betweens()
    # dedup
    for seq, locs in loc_map.items():
        loc_map[seq] = list(dict.fromkeys(locs))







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
                locs = list(dict.fromkeys(locs)) # one more dedup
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

            # otherwise find the loc descriptors for BOTH the seq and ref and put them in the queue for processing
            elif locs := loc_map.get(l.ref1, []) + loc_map.get(l.ref2, []) + loc_map.get(l.seq, []):
                # only add the current node (l) if not added in line above
                if l not in locs:
                    locs += [l]
                # only add the locs that aren't already in the queue
                locs = [i for i in locs if i not in dedup]
                locs = list(dict.fromkeys(locs)) # one more dedup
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
            # print("search", loc)
            try:
                find(loc, max_iters = 500) # tried up to 20k with no improvement
            except Exception as e:
                pass
                # print(f"FAIL: {u} not found: {e}")

        if u in coords:
            print("FOUND:", locs)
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


print(loc_map.get("X"))
loc = coords["X"]
print("X:", loc)
