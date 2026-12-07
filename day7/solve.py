#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
import fileinput
import math
import re
from dataclasses import dataclass

@dataclass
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

@dataclass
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

@dataclass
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

# dict maps the sequence name to the location descriptor
loc_map = {}

# first, find the shovel.
# NOTE: the question says "there are a lot of extra unrelated instructions in there for non-shovel things", which
# I presume is a hint not to map everything first. I'm going to parse them all here first (just O(n)) but will only map them as needed later.
for line in fileinput.input():
    desc = OffsetLoc.parse(line) or CoordLoc.parse(line) or BetweenLoc.parse(line)
    assert desc
    loc_map[desc.seq] = desc

    # print(line.strip(), "->", desc)


def find(loc: str) -> CoordLoc:
    """recursively find the coordinates of the pass sequence"""
    l = loc_map[loc]
    if isinstance(l, CoordLoc):
        return l

    elif isinstance(l, OffsetLoc):
        ref = find(l.ref)
        return l.to_coord(ref)

    elif isinstance(l, BetweenLoc):
        ref1, ref2 = find(l.ref1), find(l.ref2)
        return l.to_coord(ref1, ref2)

shovel = loc_map["SHOVEL"]
loc = find(shovel.seq)
print(loc)
        

