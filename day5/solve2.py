#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
import fileinput
from itertools import combinations
import re
import sys

print(sys.getrecursionlimit())  # default is 1000
sys.setrecursionlimit(5000) # I hit >4k!!!

# TODO predecode ops so we don't have to do it every time

def do_op(op, num):
    print(f"num={num}, op={op}")
    if op.isdigit():
        return int(op) if num == 0 else int(str(num) + str(op)) # could certainly be faster
    elif op[0] == "*":
        return num * int(op[1:])
    elif op[0] == "/":
        return int(num / int(op[1:]))
    elif op == "oct":
        # who knew python had an oct() operator! it returns a string prepended with "0o"
        return int(oct(num)[2:])
    elif op == "bksp":
        return 0 if num < 10 else int(str(num)[:-1])
    elif m := re.match(r"(^\d+)->(\d+)", op):
        return int(str(num).replace(m[1], m[2]))
    else:
        raise ValueError(f"wat {op}")


for line in fileinput.input():
    # split line into discrete operations
    ops = line.strip().replace("[", "").replace("]", "").split(" ")
    print("code", ops)

    # set to hold the numbers we can find
    nums = set()

    def f(num=0, depth=0):
        print(f"f(num={num}, depth={depth})")
        if num in nums:
            print("BREAK")
            return

        print("add", num)
        nums.add(num)

        for op in ops:
            next_num = do_op(op, num)
            next_num = num if next_num > 9999 else next_num
            f(next_num, depth+1)

    f()
    print(sorted(list(nums)))
    print("sum", sum(nums))




        


