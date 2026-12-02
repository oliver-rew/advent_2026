## day2
Bash is weird and apparently acts different in a shell and a script, so just gonna put the raw command here to get the answer via a shell

### part 1
```
$ CUR=r; SUM=0; cat input.txt | sed 's/\(.\)/\1\n/g' | while read NEXT; do grep $CUR$NEXT lut.txt ; CUR=$NEXT; done | awk '{print $2}' | while read OP; do SUM=$(expr $SUM + $OP); done; echo $SUM
3270
```

### part 2
there's definitiely an optimization where we simply count the number of instances and do a little math, but handling that and the edge cases in bash would be annoying
```
CUR=r; SUM=0; cat input.txt | sed 's/\(.\)/\1\n/g; s/r/1r/g; s/v/2v/g; s/b/3b/g; s/g/4g/g; s/y/5y/g; s/o/6o/g;' | sort -n | sed 's/^.//g' | while read NEXT; do grep $CUR$NEXT lut.txt ; CUR=$NEXT; done | awk '{print $2}' | while read OP; do SUM=$(expr $SUM + $OP); done; echo $SUM
5431
```
