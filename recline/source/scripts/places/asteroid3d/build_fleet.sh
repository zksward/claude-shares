#!/bin/sh
# Builds and compresses: build_fleet.sh saucer saucer scout   (file fleet_saucer.py, then the ships in it)
set -e
here=$(cd "$(dirname "$0")" && pwd); f=$1; shift
cd /home/user/space/fleet/work && nice /home/user/env/v/bin/python "$here/fleet_$f.py" "$@"
cd /home/user/space/fleet/node && nice node "$here/fleet_ktx.mjs" /home/user/space/fleet/work/tex /home/user/space/build/fleet | grep KB
cd /home/user/space/build/fleet && node -e 'const f=require("fs");const o="saucer sailer liner courier visitor voyager scout hauler iss webb cassini hubble juno".split(" ");f.writeFileSync("fleet.json",JSON.stringify(o.filter(n=>f.existsSync(n+".json")).map(n=>JSON.parse(f.readFileSync(n+".json")))))' && du -ch * | tail -1
