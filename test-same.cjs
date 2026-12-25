'use strict'
/* The files that more than one repository has are the same bytes in each. A repository that is not here is left out.
   OPENFACT_REPOS is the folder with the three station repositories, OPENFACT_CORE the folder of openfact-core. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path')
const repos=process.env.OPENFACT_REPOS||path.join(__dirname,'..'),core=process.env.OPENFACT_CORE||path.join(repos,'openfact-core')
const there=(repo,file)=>path.join(repos,'openfact-'+repo,file)
for(const [file,...others] of [
 ['bench/client.cjs',path.join(core,'station/client.cjs')],
 ['Pi/client.py',path.join(core,'station/client.py')],
 ['Pi/connect.py',there('box-station','connect.py')],
 ['bench/connect.cjs',there('tabletop-factory','Workstation/app/connect.cjs')],
 ['browser.cjs',there('tabletop-factory','Workstation/browser.cjs')],
 ['connection-tests.cjs',there('tabletop-factory','Workstation/connection-tests.cjs')]
])for(const other of others){
 const here=fs.existsSync(other)
 if(here)assert(fs.readFileSync(path.join(__dirname,file)).equals(fs.readFileSync(other)),file+' is not the same as '+other)
 console.log((here?'same      ':'not here  ')+file+' and '+other)
}
