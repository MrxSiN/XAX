# usage: carry.sh <base> <out> : add the xax-bounded-stack-v1 carrier as a module member by a native batch
A=/tmp/claude-0/s/057629755247/scratchpad/a352
: > $A/empty.sel
$A/xaxc edit $1 $A/empty.sel $2.list < /dev/null || exit 9
{ head -1 $2.list; echo F0; echo 'define @bounded'; echo 'object 6 0x147861782d626f756e6465642d737461636b2d7631'; echo end; echo 'member @bounded'; } > $2.batch
$A/xaxc edit $1 $2.batch $2 < /dev/null
