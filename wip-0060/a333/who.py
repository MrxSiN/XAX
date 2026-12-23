import json, sys
exec(open("report.py").read().replace('sys.argv[1]', '"base.report"').replace('sys.argv[2]', '"drv.list"'))
for h in json.load(open(sys.argv[1])):
    print(h["w"], find(h["pc"] - 0x400000), hex(h["pc"]), h["value"])
