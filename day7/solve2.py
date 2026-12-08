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

    def to(self, other) -> tuple[int,int]:
        """
        returns the X/Y offset from self to other
        Ex. if self=(5,5) and other=(15,15), then (10,10) is returned 
        """
        return (other.x-self.x, other.y-self.y)


@dataclass(eq=True, frozen=True)
class OffsetLoc:
    seq: str # sequence string
    ref: str # reference sequence string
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

    def to_coord(self, seq: CoordLoc = None, ref: CoordLoc = None) -> CoordLoc:
        """converts this coffset to a CoordLoc when provide the coordinates of the offset"""
        assert sum(1 for x in [seq, ref] if x) == 1 # exactly one arg
        if ref:
            assert self.ref == ref.seq
            return CoordLoc(self.seq, ref.x+self.x_off, ref.y+self.y_off)
        elif seq:
            assert self.seq == seq.seq
            # return CoordLoc(self.seq, ref.x+self.x_off, ref.y+self.y_off)


@dataclass(eq=True, frozen=True)
class BetweenLoc:
    seq: str # sequence strin
    ref1: str # reference seq strings
    ref2: str

    regex = re.compile(r"^(.*) is between (.*) and (.*)$")
    
    @classmethod
    def parse(cls, s: str):
        match = cls.regex.match(s.strip())
        if not match:
            return None
        seq, ref1, ref2 = match[1], match[2], match[3]
        
        return cls(seq, ref1, ref2)

    # def to_coord(self, ref1, ref2):
    #     assert self.ref1 == ref1.seq and self.ref2 == ref2.seq
    #     return CoordLoc(self.seq, ref1.x + (ref2.x-ref1.x)//2, ref1.y + (ref2.y-ref1.y)//2)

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



# parse all the descriptors
for line in fileinput.input():
    # save fully mapped coordslocs
    if desc := CoordLoc.parse(line):
        # duplicate are alright only if they are identical
        assert desc.seq not in coords or coords[desc.seq] == desc
        save_coord(desc)

    # save offsets by both the seq and ref seq strings
    elif desc := OffsetLoc.parse(line):
        loc_map[desc.seq].append(desc)
        loc_map[desc.ref].append(desc)


    elif desc :=  BetweenLoc.parse(line):
        # save between locs by seq and refs
        loc_map[desc.seq].append(desc)
        loc_map[desc.ref1].append(desc)
        loc_map[desc.ref2].append(desc)
    else:
        raise Exception("wat")





def find(loc, max_iters = 20000):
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
        if iters > max_iters:
            raise Exception(f"not found after {max_iters} iterations")
        iters += 1

        l = q.popleft()
        dedup.remove(l)
        assert set(q) == dedup, f"{set(q)} {dedup}"

        # print("find iter", len(q), l)

        if isinstance(l, OffsetLoc):
            # check if there are coords for the seq or ref
            seq, ref = coords.get(l.seq), coords.get(l.ref)

            # if seq and ref mapped, nothing to do
            if seq and ref:
                continue

            # if just one mapped, map the other 
            elif seq:
                # generate ref coord from seq coord and offset
                ref_coord = CoordLoc(seq=l.ref, x=seq.x-l.x_off, y=seq.y-l.y_off)
                save_coord(ref_coord)
            elif ref:
                # generate seq coord from ref coord and offset
                seq_coord = CoordLoc(seq=l.seq, x=ref.x+l.x_off, y=ref.y+l.y_off)
                save_coord(seq_coord)

            # if neither mapped, keep digging
            else:
                # get all the locs that reference the seq and ref
                locs = loc_map.get(l.ref, []) + loc_map.get(l.seq, [])
                assert locs # there better be at least one

                # dedup them (preferving order) because there should be duplicates
                locs = list(dict.fromkeys(locs))

                # we better find the current when we query all for the ref and seq
                assert l in locs 
                
                # make none of these are already in the queue
                locs = [i for i in locs if i not in dedup]

                q.extend(locs)
                dedup.update(locs)


        elif isinstance(l, BetweenLoc):
            seq, ref1, ref2 = coords.get(l.seq), coords.get(l.ref1), coords.get(l.ref2) 


            # if all three are mapped, nothing to do
            if all([seq, ref1, ref2]):
                continue

            # If just two are mapped, we can easily find the third
            elif len([i for i in [seq, ref1, ref2] if i]) == 2:
                # if seq (center) and ref1 (one side), then the position of ref2 
                # is the position of seq plus the offset from ref1 to seq.
                if seq and ref1:
                    x_off,y_off = ref1.to(seq)
                    ref2 = CoordLoc(seq=l.ref2, x=seq.x+x_off, y=seq.y+y_off)
                    save_coord(ref2)

                # if seq (center) and ref2 (one side), then the position of ref1
                # is the position of seq plus the offset from ref2 to seq.
                elif seq and ref2:
                    x_off,y_off = ref2.to(seq)
                    ref1 = CoordLoc(seq=l.ref1, x=seq.x+x_off, y=seq.y+y_off)
                    save_coord(ref1)
                
                # if ref1 (one side) and ref2 (other size), then the position of seq
                # is the position of ref1 plus half the offset from ref1 to ref2
                elif ref1 and ref2:
                    x_off, y_off = ref1.to(ref2)
                    seq = CoordLoc(seq=l.seq, x=ref1.x+(x_off//2), y=ref1.y+(y_off//2))
                    save_coord(seq)
                else:
                    raise Exception("NOOO")

            # if only one mapped, get the loc descriptors for the unmapped refs/seq and traverse
            # FUTURE: there is one more thing we can try, I just hope we don't need to: if just one
            # seq/ref is mapped AND there is an offset loc which references ANY two of the 3 seq,ref1,ref2
            # then we can fully map the between loc
            else:
                # get all the locs that reference the seq and ref
                locs = loc_map.get(l.ref1, []) + loc_map.get(l.ref2, []) + loc_map.get(l.seq, [])
                assert locs # there better be at least one

                # dedup them (preferving order) because there should be duplicates
                locs = list(dict.fromkeys(locs))

                # we better find the current when we query all for the ref and seq
                assert l in locs 
                
                # make none of these are already in the queue
                locs = [i for i in locs if i not in dedup]

                q.extend(locs)
                dedup.update(locs)

        else:
            raise Exception(l)



# TODO should handle already mapped shovel
if shovel := loc_map.get("SHOVEL"):
    assert len(shovel) == 1
    find(shovel[0])

loc = coords["SHOVEL"]
print("shovel:", loc)

x_locs = loc_map.get("X")
assert x_locs
for loc in x_locs:
    find(loc)

loc = coords["X"]
print("X:", loc)

exit()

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
