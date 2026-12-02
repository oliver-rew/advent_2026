#!/bin/bash
# I got about 90% of the way to the solution in python when I thought "Doh! Who 
# needs python, I could do this in two seconds with a bash oneliner". I then wrote
# everything up the the 'awk' in about 15 seconds, and spent alomst 15 minutes 
# trying to figure out how to do simple multiplication in bash 🤦

echo "Most common:"
cat input.txt | sort | uniq -c | sort -n | tail -3 | awk '{print $2}' | xargs | sed 's/ / \\\\* /g' | while read PROB; do bash -c "expr $PROB"; done

echo "Least common:"
cat input.txt | sort | uniq -c | sort -n | head -3 | awk '{print $2}' | xargs | sed 's/ / \\\\* /g' | while read PROB; do bash -c "expr $PROB"; done
