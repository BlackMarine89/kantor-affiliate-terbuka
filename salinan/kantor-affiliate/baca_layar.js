ObjC.import('Vision');ObjC.import('Foundation');
function run(a){const h=$.VNImageRequestHandler.alloc.initWithURLOptions($.NSURL.fileURLWithPath(a[0]),$({}));const r=$.VNRecognizeTextRequest.alloc.init;r.recognitionLevel=0;r.usesLanguageCorrection=false;const e=Ref();
if(!h.performRequestsError($([r]),e))throw new Error('ocr');const o=[],n=r.results.count;for(let i=0;i<n;i++){const x=r.results.objectAtIndex(i),b=x.boundingBox;o.push([ObjC.unwrap(x.topCandidates(1).objectAtIndex(0).string),b.origin.x,1-b.origin.y-b.size.height,b.size.width,b.size.height])}return JSON.stringify(o)}
