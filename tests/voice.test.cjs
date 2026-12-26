// Exercise actual browser callbacks without microphone access in CI.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

function setup() {
  const nodes = new Map();
  const posts = [];
  const make = () => ({append(){},focus(){},value:'draft'});
  let rec;
  const context = vm.createContext({
    window:{
      addEventListener(){},
      isSecureContext:true,
      SpeechRecognition:class {
        constructor(){ rec=this; }
        start(){}
        stop(){}
      }
    },
    document:{
      querySelector(key){
        if(!nodes.has(key)) nodes.set(key,make());
        return nodes.get(key);
      },
      createElement:make,
    },
    navigator:{},
    fetch:async (path,opts)=>{
      posts.push([path, JSON.parse(opts.body)]);
      return {json:async()=>({answer:'Example',status:'answered',citations:[]})};
    },
  });
  for (const file of ['web/app.js','web/local.js']) vm.runInContext(fs.readFileSync(file,'utf8'),context);
  nodes.get('#mic').onclick();
  function report(transcript,isFinal=true){
    const result=Object.assign([{transcript}],{isFinal});
    rec.onresult({results:[result],resultIndex:0});
  }
  return {rec,report,posts,nodes};
}

test('a duplicate final event or end callback sends exactly once and leaves a typed draft alone',()=>{
  const {rec,report,posts,nodes}=setup();
  report('How do I',false);
  report('How do I request annual leave?');
  report('How do I request annual leave?');
  assert.equal(posts.length,0);
  rec.onend();
  report('late result');
  rec.onend();
  assert.deepEqual(posts,[['/chat',{text:'How do I request annual leave?'}]]);
  assert.equal(nodes.get('form input').value,'draft');
});

test('silence, empty final, interim and error never submit',()=>{
  for(const mode of ['silence','empty','interim','error']){
    const {rec,report,posts}=setup();
    if(mode==='empty')report('   ');
    if(mode==='interim')report('unfinished',false);
    if(mode==='error'){report('discard this');rec.onerror();report('late');}
    rec.onend();
    assert.equal(posts.length,0);
  }
});

test('a spoken confirmation can only call chat',()=>{
  const {rec,report,posts}=setup();
  report('Confirm ticket');
  rec.onend();
  assert.deepEqual(posts,[['/chat',{text:'Confirm ticket'}]]);
});
