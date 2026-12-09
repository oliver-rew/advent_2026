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


    elif desc := BetweenLoc.parse(line):
        # save between locs by seq and refs
        loc_map[desc.seq].append(desc)
        loc_map[desc.ref1].append(desc)
        loc_map[desc.ref2].append(desc)
    else:
        raise Exception("wat")


def resolve_offset(l: OffsetLoc) -> bool:
    # check if there are coords for the seq or ref
    seq, ref = coords.get(l.seq), coords.get(l.ref)

    # if seq and ref mapped, nothing to do
    if seq and ref:
        return True

    # if just one mapped, map the other 
    elif seq:
        # generate ref coord from seq coord and offset
        ref_coord = CoordLoc(seq=l.ref, x=seq.x-l.x_off, y=seq.y-l.y_off)
        save_coord(ref_coord)
        return True
    elif ref:
        # generate seq coord from ref coord and offset
        seq_coord = CoordLoc(seq=l.seq, x=ref.x+l.x_off, y=ref.y+l.y_off)
        save_coord(seq_coord)
        return True
    else:
        return False

def resolve_between(l: BetweenLoc) -> bool:
    seq, ref1, ref2 = coords.get(l.seq), coords.get(l.ref1), coords.get(l.ref2) 

    # find OffsetLocs where both the seq and ref are in this BetweenLoc. This is only used in one
    # case below, but just do it here for now
    related_offsets = loc_map.get(l.seq, []) + loc_map.get(l.ref1, []) +  loc_map.get(l.ref2, [])
    related_offsets = [o for o in related_offsets if isinstance(o, OffsetLoc)]
    related_offsets = [o for o in related_offsets if len(set([l.seq,l.ref1,l.ref2]).intersection([o.seq,o.ref])) > 1 ]

    # count how many of the seq, ref1, and ref2 are mapped
    mapped_descs = len([i for i in [seq, ref1, ref2] if i])

    # if all three are mapped, nothing to do
    if mapped_descs == 3:
        return True

    # If just two are mapped, we can easily find the third
    elif mapped_descs == 2:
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
        return True

    elif mapped_descs == 1 and related_offsets:
        # this didn't work in BFS
        raise Exception("YAYAY")
    else:
        return False

# Used to check we don't visit a node we've already visited futher down the stack
visited = set()
def find(l, depth = 0):
    """takes list of location descriptors to search for"""
    depth += 1
    p = "|" * depth + " "
    print(p + "find", l)
    # mark l as visited
    visited.add(l)
    
    # print("find iter", len(visited), l)
    next_locs = []

    if isinstance(l, OffsetLoc):
        if resolve_offset(l):
            print(p + "RESOVLED FIRST ATTEMPT", l)
            return

        # if not resolved on first attempt, keep digging
        # get all the locs that reference the seq and ref
        next_locs = loc_map.get(l.ref, []) + loc_map.get(l.seq, [])
        if not next_locs:
            print(p + "DEADEND", l)
            return

        for loc in next_locs:
            # only search in nodes we haven't visited yet
            if loc not in visited:
                find(loc, depth)

        if resolve_offset(l):
            print(p + "RESOVLED SECOND ATTEMPT", l)
        else:
            print(p + "FAILED to resolve:", l)
        return


    elif isinstance(l, BetweenLoc):
        if resolve_between(l):
            print(p + "RESOVLED FIRST ATTEMPT", l)
            return
            
        # if not resolved on first attempt, get all the locs that reference 
        # the seq and refs and keep digging
        next_locs = loc_map.get(l.ref1, []) + loc_map.get(l.ref2, []) + loc_map.get(l.seq, [])

        if not next_locs:
            print(p + "DEADEND", l)
            return

        for loc in next_locs:
            # only search in nodes we haven't visited yet
            if loc not in visited:
                find(loc, depth)

        if resolve_between(l):
            print(p + "RESOLVED SECOND ATTEMPT", l)
        else:
            print(p + "FAILED to resolve:", l)
        return

    else:
        raise Exception(l)


def findx(loc, max_iters = 20000):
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

            # find OffsetLocs where both the seq and ref are in this BetweenLoc. This is only used in one
            # case below, but just do it here for now
            related_offsets = loc_map.get(l.seq, []) + loc_map.get(l.ref1, []) +  loc_map.get(l.ref2, [])
            related_offsets = [o for o in related_offsets if isinstance(o, OffsetLoc)]
            related_offsets = [o for o in related_offsets if len(set([l.seq,l.ref1,l.ref2]).intersection([o.seq,o.ref])) > 1 ]
            print("related", l, related_offsets)
        
            # count how many of the seq, ref1, and ref2 are mapped
            mapped_descs = len([i for i in [seq, ref1, ref2] if i])

            # if all three are mapped, nothing to do
            if mapped_descs == 3:
                continue

            # If just two are mapped, we can easily find the third
            elif mapped_descs == 2:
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
                continue

            elif mapped_descs == 1 and related_offsets:
                raise Exception("YAYAY")
                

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


# for seq in ["X"]:
# for seq in ["SHOVEL"]:
for seq in ["SHOVEL", "X"]:
    for loc in loc_map.get(seq):
        for _ in range(5):
            print("TRY", len(coords))
            visited = set()
            find(loc)
            # sanity check remaining descriptors 
            for locs in loc_map.values():
                for loc in locs:
                    if loc in visited:
                        # if an offset loc every had a found seq/ref, it should have been mapped to the other
                        if isinstance(loc, OffsetLoc):
                            if (loc.seq in coords) != (loc.ref in coords):
                                print(f"WOAH OFFSET: {loc} {loc.seq in coords} {loc.ref in coords}")
                        if isinstance(loc, BetweenLoc):
                            found_refs = set([loc.seq, loc.ref1, loc.ref2]).intersection(set(coords.keys()))
                            if len(found_refs) == 2:
                                print(f"WOAH BETWEEN: {loc} {found_refs}")


    found = coords.get(seq) 
    if found:
        print("FOUND", found)

    else:
        print("NOT FOUND", seq)


