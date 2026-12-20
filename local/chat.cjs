'use strict';
const {createChat} = require('./engine.cjs');
const args = process.argv.slice(2);
const json = args[0] === '--json';
if(json) args.shift();
const ask = createChat();

function send(text) {
  const result = ask(text);
  console.log(json ? JSON.stringify(result) : result.answer);
}
if(args[0] === '--help'){
  console.log('node chat.cjs [--json] ["question" ["follow-up" …]]');
  console.log('With no arguments, read one turn per line. Use Ctrl+D to finish.');
} else if(args.length){
  try { args.forEach(send); }
  catch (error) { console.error(error.message); process.exitCode = 1; }
} else {
  const readline = require('node:readline');
  const rl = readline.createInterface({input: process.stdin, crlfDelay: Infinity});
  const prompt = () => { if(process.stdin.isTTY && !json) process.stdout.write('You > '); };
  prompt();
  rl.on('line', text => {
    if(text.trim()){
      try { send(text); }
      catch (error) { console.error(error.message); process.exitCode = 1; }
    }
    prompt();
  });
}
