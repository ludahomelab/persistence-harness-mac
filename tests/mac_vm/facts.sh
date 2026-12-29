#!/bin/bash
# What this Mac is, for the log of a test.
sw_vers; uname -mv; sysctl -n machdep.cpu.brand_string hw.ncpu hw.memsize kern.hv_vmm_present 2>/dev/null
df -h / | tail -1; id; ifconfig | grep -E '^[a-z]|inet ' | head -30
system_profiler SPDisplaysDataType 2>/dev/null | head -25
ls -d /Applications/*Chrom* /Applications/Safari.app /Applications/Firefox.app /Library/Frameworks/Python.framework/Versions/* /Library/Developer/CommandLineTools 2>/dev/null
launchctl managername; csrutil status
