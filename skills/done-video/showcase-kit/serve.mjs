// The real portal code with made-up data and a stand-in sign-in (no real account is touched).
import {createServer} from 'node:http'; import {readFileSync,statSync,createReadStream,existsSync} from 'node:fs'; import {randomBytes} from 'node:crypto';
import {createHandler} from './app/portal/src/app.js'; import {seal} from './app/portal/src/session.js'; import {openWarehouseFile} from './app/portal/src/warehouse.js';
const port=+process.argv[2]||4310, host=`127.0.0.1:${port}`, key=randomBytes(32), config={origin:`http://${host}`,host,aliasHosts:new Set(),issuer:'http://demo.invalid',sessionKey:key,yakShaver:null};
const slug='should-ai-review-our-code-first', file=n=>`data/reports/${n}`;
const reports={getBlobClient:n=>({getProperties:async()=>{if(!existsSync(file(n))){const e=new Error('404');e.statusCode=404;throw e}return{contentLength:statSync(file(n)).size,contentType:'text/html; charset=utf-8',etag:'"1"',lastModified:new Date()}},download:async()=>({readableStreamBody:createReadStream(file(n))})}),listBlobsFlat:async function*(){}};
const db=openWarehouseFile('data/walrus.db'), h=createHandler({config,auth:{begin:async()=>{throw 0}},reports,warehouse:{get:async()=>db},logger:{info(){},warn:console.warn,error:console.error}});
const sess=seal(key,'session',{sub:'demo',email:'ai.alex@acme.example',name:'Alex Smith',iss:config.issuer},43200);
createServer((q,r)=>{if(q.url.startsWith('/auth/login')){r.writeHead(302,{Location:'/'});return r.end()} q.headers.cookie=`__Host-walrus_session=${sess}`; return h(q,r)}).listen(port,'127.0.0.1',()=>console.log('up',port));
