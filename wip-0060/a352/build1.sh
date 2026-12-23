# usage: build1.sh <driver store> <prefix>
set -e
A=/tmp/claude-0/s/057629755247/scratchpad/a352
W=/home/user/wt/resource-bounds/compiler/bootstrap/evolution
XAXC=$A/xaxc sh $W/request-tool/request.sh $1 $W/request-tool/x86_64-linux-elf-exec-v1.target $2.req < /dev/null
$A/xaxc resolve $2.req $2.res < /dev/null
$A/xaxc build $2.res $2.bin $2.prov < /dev/null
chmod +x $2.bin
