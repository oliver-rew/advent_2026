package main

import (
	"fmt"
	"slices"
	"time"
)

// TODO: int better be 64 bits
const maxLen = 50_000_000

func main() {
	solve("abcde", 60, 8)
	solve("nbwqgjfk", 1309, 16)
	solve("nbwqgjfk", 1309+100000000000000, 16)

}

func solve(seed string, start, length int) {
	prefix := []byte(seed)
	suffix := []byte(seed)
	sLen := len(prefix)
	fmt.Printf("prefix: %s, suffix: %s, sLen: %d; %d\n", prefix, suffix, sLen, len(prefix))

	startTime := time.Now()
	lastReport := startTime

	for i := 0; sLen < start+length; i++ {
		step := i + 1
		// extract and reverse the next suffix. Must clone it, otherwise, it's actually part of prefix
		next := slices.Clone(prefix[i : i+step])
		slices.Reverse(next)

		// append the next sequence to the prefix as long as it's less than the max length
		if len(prefix) < maxLen {
			prefix = append(prefix, next...)
		}

		// always append to suffix, but drop chars from left when it hits max len
		suffix = append(suffix, next...)
		if len(suffix) > maxLen {
			suffix = suffix[len(suffix)-maxLen:]
		}

		sLen += len(next)
		// fmt.Printf("%v %s %s %s\n", step, next, prefix, suffix)

		if time.Since(lastReport) > 2 * time.Second {
			_ = startTime
			finishedPercent := float64(sLen) / float64(start+length)
			elapsed := time.Since(startTime)
			fmt.Printf("Remaining: %.2fh; Step: %d; sLen: %d; Prefix Len: %d\n", elapsed.Hours()/finishedPercent, step, sLen, len(prefix))
			lastReport = time.Now()
		}
	}

	// fmt.Printf("end suffix: %s\n", suffix)

	suffStart := start - (sLen - len(suffix)) - 1
	pw := suffix[suffStart : suffStart+length]

	fmt.Printf("PW: %s\n", pw)

}
