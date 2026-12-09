#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
from __future__ import annotations
import fileinput
import math
import re
from dataclasses import dataclass, field
from collections import defaultdict, deque
import random
from itertools import combinations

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

    def to(self, other) -> tuple[int,int]:
        """
        returns the X/Y offset from self to other
        Ex. if self=(5,5) and other=(15,15), then (10,10) is returned 
        """
        return (other.x-self.x, other.y-self.y)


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

@dataclass
class Node:
    # sequence string
    seq: str 
    # edges dict of node seq string to x/y offset
    edges: dict[str, tuple[int,int]] = field(default_factory=dict)
    # actual coordinate of node
    x: int = math.inf
    y: int = math.inf
    is_anchored: bool = False

    def anchor(self, x, y):
        print("anchoring", self.seq, "at", x,y)
        assert x != math.inf and y != math.inf
        # assert we dont try to anchor it with different coords after already anchoring it
        assert self.x == math.inf or self.x == x, f"node {self.seq} already at x={self.x}, tried to anchor at x={x}"
        assert self.y == math.inf or self.y == y
        self.x = x
        self.y = y
        self.is_anchored = True

    def anchored(self) -> bool:
        return self.is_anchored
        
    def to(self, other) -> tuple[int,int]:
        """
        returns the X/Y offset from self to other
        Ex. if self=(5,5) and other=(15,15), then (10,10) is returned 
        """
        return (other.x-self.x, other.y-self.y)


# graph node dict mapping sequence string to node
nodes = {}

offset_rels = []
between_rels = []
coord_rels = []


## Algo
# - seed nodes and save relations (separately) while parsing input
# - walk offset relations and add edges to node graph (bidirectional)
# - walk between relations and path find from each node to other node in relations. If path found, add single edge between betweenrel nodes. NOTE: maybe have to run this more than once to leverage edges made in earlier runs? Try that.
# - walk coord relations, from each one traverse all edges, anchoring all nodes encountered.
# - ...
# - profit




def parse_input():
    # parse all the relations (separately), seeding the node graph and 
    for line in fileinput.input():
        print("line", line, line[0])
        print("linex", line[0])
        if line[0] == "#" :
            print("skip comment", line.strip())
            continue
        if not line.strip():
            print("skip blank")
            continue
        if rel := CoordRel.parse(line):
            coord_rels.append(rel)
            nodes[rel.seq] = Node(seq=rel.seq)
        elif rel := OffsetRel.parse(line):
            offset_rels.append(rel)
            nodes[rel.seq] = Node(seq=rel.seq)
            nodes[rel.ref] = Node(seq=rel.ref)
        elif rel := BetweenRel.parse(line):
            between_rels.append(rel)
            nodes[rel.seq] = Node(seq=rel.seq)
            nodes[rel.ref1] = Node(seq=rel.ref1)
            nodes[rel.ref2] = Node(seq=rel.ref2)
        else:
            raise Exception("wat")

    # after seeding, anchor all the coord_rels
    for rel in coord_rels:
        nodes[rel.seq].anchor(rel.x, rel.y)

def add_offset_edges():
    # map offset relations to edges (birdirection) in the node graph
    for rel in offset_rels:
        seq_node = nodes[rel.seq]
        ref_node = nodes[rel.ref]
        # offset relations are parsed as:
        # 'SEQ is X,Y from REF', so...
        # ...the edge from seq to ref is -X,-Y and...
        seq_node.edges[rel.ref] = (-rel.x,-rel.y,)
        # ...the edge from ref to seq X,Y
        ref_node.edges[rel.seq] = (rel.x,rel.y,)

def anchor_nodes():
    """
    exhaustively attempts to anchor unanchored nodes by starting from anchored nodes
    and traversing the graph to unanchored nodes
    """
    def anchor(node_seq, x, y, visited: set = None):
        if not visited:
            visited = set()

        if node_seq in visited:
            return
        visited.add(node_seq)

        node = nodes[node_seq]

        if node.anchored():
            # print("existing anchor", node_seq)
            assert node.x == x and node.y == y
        else:
            node.anchor(x,y)

        for neighbor, off in node.edges.items():
            anchor(neighbor, node.x+off[0], node.y+off[1], visited)

    anchored = [n for n in nodes.values() if n.anchored()]
    before = len(anchored)

    # start the anchoring process from anchored nodes
    for n in anchored:
        anchor(n.seq, n.x, n.y)

    after = len([n for n in nodes.values() if n.anchored()])
    print(f"anchored {after-before} new nodess")


def find_path(src_str:str, dst:str, seen: set[str] = None) -> list:
    """
    Recursively attempts to find a path from src to dst. Src changes on every recursive call,
    dst stays the say until found. seen is a set of nodes we've already visited to avoid loops.
    Returns a list of nodes from src to dst
    """
    # print("find_path", src_str, dst, seen)
    # init the seen set
    if not seen:
        seen = set()

    if src_str in seen:
        return []

    seen.add(src_str)
    src = nodes[src_str]
    for nxt in src.edges.keys():
        if nxt == dst:
            return [src_str, dst]

        path = find_path(nxt, dst, seen)
        if path:
            return [src_str] + path

    return []


def resolve_betweens():
    print("resolve betweens")
    for rel in between_rels:
        # attempt several ways to resolve the betweenrelations
        # - two of the 3 nodes are already located -> locate 3rd node
        # - one of the 3 nodes is already located and a path exists between any of the two nodes -> locate other 3 nodes
        # - a path of unlocated nodes is found between two of the relation nodes -> add edges to the node graph

        seq, ref1, ref2 = nodes[rel.seq], nodes[rel.ref1], nodes[rel.ref2]

        num_anchored = sum([n.anchored() for n in [seq, ref1, ref2]])

        if num_anchored == 3:
            # fully anchored
            continue
        elif num_anchored == 2:
            anchored = [n for n in nodes.values() if n.anchored()]
            if seq.anchored() and ref1.anchored():
                # offset from ref1 to seq is the same offset as seq to ref2
                x_off, y_off = ref1.to(seq)
                ref2.anchor(x=seq.x+x_off, y=seq.y+y_off)
            elif seq.anchored() and ref2.anchored():
                # offset from ref2 to seq is the same offset as seq to ref1
                x_off, y_off = ref2.to(seq)
                ref1.anchor(x=seq.x+x_off, y=seq.y+y_off)
            elif ref1.anchored() and ref2.anchored():
                # offset from ref1 to ref2 is twice the offset from ref1 to seq
                x_off, y_off = ref1.to(ref2)
                seq.anchor(x=ref1.x+(x_off//2), y=ref1.y+(y_off//2))
            else:
                raise Foo
            assert ref1.to(seq) == seq.to(ref2) and ref2.to(seq) == seq.to(ref1)
        else:
            # try to find a path between two unanchored nodes in the between relation.
            # we don't try anchored ones because if they were anchored and a path existing
            # to an unanchored one, the anchoring codes is broken. 
            unanchored = [n.seq for n in [seq, ref1, ref2] if not n.anchored()]

            for src, dst in combinations(unanchored, 2):
                path = find_path(src, dst)
                if path:
                    print(f"path {src} -> {dst}: {path}")
                # NOTE: I got this far, but didn't find any paths (though did test that it worked on test inputs), 
                # so didn't both with the following logic to use the paths



parse_input()

add_offset_edges()

# initially anchor the nodes based on coordlocs and mapped edges
anchor_nodes()

for _ in range(10):
    resolve_betweens()
    anchor_nodes()

print("shovel", nodes["SHOVEL"])
print("X", nodes["X"])

# sanity check all offset rels with any anchor are mapped
for rel in offset_rels:
    seq, ref = nodes[rel.seq], nodes[rel.ref]
    assert (seq.anchored() and ref.anchored()) or (not seq.anchored() and not ref.anchored())
 
for node in nodes.values():
    pass
    # print("node", node)

