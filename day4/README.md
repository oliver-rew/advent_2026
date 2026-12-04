## day 4

### tests
```
$ echo "??bg?v??"| ./solve.py
code '??bg?v' -> '['?', 'v', 'b', 'g']' (length 4)
##### Total: 4

$ echo "???????"| ./solve.py
##### Total: 1

$ echo "??b?????"| ./solve.py
code '??b' -> '['b']' (length 1)
##### Total: 1

$ echo "o??v???y"| ./solve.py
code 'o??v???y' -> '['o', '?', 'y', 'v', '?']' (length 5)
##### Total: 5

### part 1
```
cat input.txt| ./solve.py
code 'g?????r' -> '['g', '?', 'r', '?']' (length 4)
...
code '??yy' -> '['y']' (length 1)
##### Total: 7909
```

### part 2
```
cat input.txt | tr -d '\n' | ./solve.py
...
##### Total: 1989
```

