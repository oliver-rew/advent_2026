#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["sympy"]
# ///
import fileinput
import re
from dataclasses import dataclass, field
import random

@dataclass(eq=True, frozen=True)
class CoordRel:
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
class OffsetRel:
    seq: str # sequence string
    ref: str # reference sequence string
    # x and y offsets
    x: int
    y: int

    regex = re.compile(r"^(.*) is (.*),(.*) from (.*)$")
    
    @classmethod
    def parse(cls, s: str):
        match = cls.regex.match(s.strip())
        if not match:
            return None
        seq, x_off, y_off, ref = match[1], int(match[2]), int(match[3]), match[4]
        
        return cls(seq, ref, x_off, y_off)


@dataclass(eq=True, frozen=True)
class BetweenRel:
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

offset_rels = []
between_rels = []
coord_rels = []
nodes = set()

def parse_input():
    # parse all the relations (separately), seeding the node graph and 
    for line in fileinput.input():
        if rel := CoordRel.parse(line):
            coord_rels.append(rel)
            nodes.add(rel.seq)
        elif rel := OffsetRel.parse(line):
            offset_rels.append(rel)
            nodes.add(rel.seq)
            nodes.add(rel.ref)
        elif rel := BetweenRel.parse(line):
            between_rels.append(rel)
            nodes.add(rel.seq)
            nodes.add(rel.ref1)
            nodes.add(rel.ref2)
        else:
            raise Exception("wat")

from sympy import Symbol, Eq, solve

parse_input()

symbs = {}

def get_symb(symb):
    if symb in symbs:
        return symbs[symb]
    s = Symbol(symb)
    symbs[symb] = s
    return s

eqs = []
# generate equations for all relations
for rel in coord_rels:
    x, y = get_symb(f"{rel.seq}x"), get_symb(f"{rel.seq}y")
    eqs.append(Eq(x, rel.x))
    eqs.append(Eq(y, rel.y))

for rel in offset_rels:
    seqx, seqy, refx, refy = get_symb(f"{rel.seq}x"), get_symb(f"{rel.seq}y"), get_symb(f"{rel.ref}x"), get_symb(f"{rel.ref}y")
    eqs.append(Eq(seqx-refx, rel.x))
    eqs.append(Eq(seqy-refy, rel.y))

for rel in between_rels:
    seqx, seqy = get_symb(f"{rel.seq}x"), get_symb(f"{rel.seq}y")
    ref1x, ref1y = get_symb(f"{rel.ref1}x"), get_symb(f"{rel.ref1}y")
    ref2x, ref2y = get_symb(f"{rel.ref2}x"), get_symb(f"{rel.ref2}y")
    eqs.append(Eq(seqx-ref1x,ref2x-seqx))
    eqs.append(Eq(seqy-ref1y,ref2y-seqy))


solution = solve(eqs, set(symbs.values()))
print("SHOVEL", solution[get_symb("SHOVELx")], solution[get_symb("SHOVELy")])
print("X", solution[get_symb("Xx")], solution[get_symb("Xy")])

