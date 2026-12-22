"""A 12-token feed-forward language model and a fitted multiplicative score term."""
from pathlib import Path
import json,os,math,time,struct,hashlib
import numpy as np
from corpus import here
cache=Path(os.environ['K2CACHE'])
scratch=cache/'v28'
ctx,dim,width,vocab=12,16,96,64256
def load(split):
    return json.loads((scratch/(split+'.json')).read_text())
def save(name,row):
    if 'rows' in row:
        header=json.dumps({k:v for k,v in row.items() if k!='rows'},indent=2)
        body=',\n'.join(json.dumps(r,separators=(',',':')) for r in row['rows'])
        text=header.rstrip()[:-1].rstrip()+',\n  "rows": [\n'+body+'\n  ]\n}'
    else:
        text=json.dumps(row,indent=2)
    (here/'results'/(name+'.json')).write_text(text+'\n')
def padded(ids):
    return ([vocab]*ctx+ids)[-ctx:]
def basis():
    a=np.arange(64)[:,None]*(2*np.pi/64)*np.arange(1,33)[None,:]
    return np.rint(127*np.stack([np.cos(a),np.sin(a)],axis=2)).astype(np.int32)
def features(a,b):
    v=basis().astype('int64')
    return (v[a,:,:,None]*v[b,:,None,:]).reshape(-1)
def arithmetic(p):
    s=p.split()
    return len(s)==4 and s[0].isdigit() and s[1] in ['+','-'] and s[2].isdigit() and s[3]=='='
def truth(p):
    a,op,b,_=p.split()
    return int(a)+int(b) if op=='+' else int(a)-int(b)
def quant(x):
    s=float(np.max(np.abs(x)))/127
    return np.rint(x/s).clip(-127,127).astype('int8'),s
def hsh(data):
    return hashlib.sha256(data).hexdigest()
