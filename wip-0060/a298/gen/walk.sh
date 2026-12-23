#!/bin/sh
# print loop head offsets: backward branch targets mod 64
x86_64-w64-mingw32-objdump -d -M intel --no-show-raw-insn "$1" | awk '/prefetcht0/{p=NR} {print}' 
