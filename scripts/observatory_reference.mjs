// Run offline after installing dependencies in the pinned upstream checkout.
import {readFileSync, writeFileSync} from "node:fs";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";
const [checkout,output]=process.argv.slice(2);
const suite=JSON.parse(readFileSync(new URL("../benchmarks/archived/header-cases.json",import.meta.url)));
const get=(p)=>import(pathToFileURL(resolve(checkout,p)));
const {emptyRequests}=await get("test/helpers.js");
const functions={};
for(const [id,name] of Object.entries(suite.files)){
  const file=name.replace("test/","src/analyzer/tests/").replace(".test.js",".js");
  const module=await get(file);
  functions[id]=Object.entries(module).find(([key])=>key.endsWith("Test"))[1];
}
const result=suite.cases.map(c=>{
  const request=emptyRequests();
  for(const [name,value] of Object.entries(c.headers)){
    request.responses.auto.headers[name]=value;
    request.responses.https.headers[name]=value;
  }
  const observation=functions[c.control](request);
  if(observation.pass!==c.expectedPass)throw Error("Reference disagrees with test label at "+c.id);
  return {id:c.id,pass:observation.pass,outcome:observation.result};
});
writeFileSync(output,JSON.stringify(result,null,2)+"\n");
console.log(result.length+" upstream reference outcomes matched.");

