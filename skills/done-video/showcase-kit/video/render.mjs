import {bundle} from '@remotion/bundler'; import {selectComposition, renderMedia} from '@remotion/renderer';
const [out,scale,crf,conc]=[process.argv[2],+process.argv[3],+process.argv[4],+process.argv[5]];
const serveUrl=await bundle({entryPoint:'src/index.ts',symlinkPublicDir:true}); const composition=await selectComposition({serveUrl,id:'Film'}); const t=Date.now(); let last=0;
await renderMedia({serveUrl,composition,codec:'h264',outputLocation:out,scale,crf,concurrency:conc,muted:true,imageFormat:'jpeg',jpegQuality:95,pixelFormat:'yuv420p',colorSpace:'bt709',x264Preset:'medium',onProgress:({renderedFrames:f})=>{if(f-last>=300){last=f;console.log(f,Math.round((Date.now()-t)/1000)+'s')}}}); console.log('done',Math.round((Date.now()-t)/1000)+'s');
