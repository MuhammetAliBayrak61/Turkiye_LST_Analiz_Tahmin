process.env.VITE_OFFLINE='true';
const {build}=await import('vite');
const outDir=process.env.LST_OFFLINE_OUT_DIR;
await build(outDir?{build:{outDir,emptyOutDir:true}}:undefined);
