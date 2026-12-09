## Day 7
This one was rough. When I read the problem I immediately though this was a graph traversal problem and indeed I was able to get the answer to part 1 like that pretty quickly (see the first two solve\*.py files). Since I got part 1 liek that, I figured part 2 two could be solved that way and spent nearly two day trying and failing to do that. After after failing for a while, I figured I had the wrong algo/DS for the problem, but couldn't think of anything else and kept trying. At wits end, last night I decided to read the AoC reddit, looking for a clue and indeed, as soon as I heard the idea of treating the relationships as equations it became immediately clear how to solve. Wish I'd gotten it on my own, but oh well. 
```
time cat input.txt| ./solve4.py
SHOVEL 13254 10308
X 16192 19655
cat input.txt  0.00s user 0.00s system 62% cpu 0.006 total
./solve4.py  126.23s user 0.92s system 99% cpu 2:07.16 total
```
