# pr.sh <branch> <base> <title> <bodyfile>
python3 - "$@" <<'P' > /tmp/pr.json
import json,sys; print(json.dumps(dict(head=sys.argv[1],base=sys.argv[2],title=sys.argv[3],body=open(sys.argv[4]).read())))
P
gh api -X POST repos/MrxSiN/XAX/pulls --input /tmp/pr.json -q '.number,.html_url'
