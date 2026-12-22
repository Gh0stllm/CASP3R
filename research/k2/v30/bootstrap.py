"""Shared inputs for the v30 private chain replay."""
from fit30 import here,store,cache,np,json,save,read as record
import sys
v29=here.parent/'v29'
sys.path.insert(0,str(v29))
import replay29 as prev
from replay29 import (Run,sha,u,clock,spec,slot,chain,live,matrix_groups,deploy,control,v25,
                     v,CAP,evm,read,artifact,limit,install,extract,estimate,construction)
