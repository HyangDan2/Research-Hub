import sys,xml.etree.ElementTree as E
def r(p):
    d={}
    for c in E.parse(p).iter('testcase'):
        k=c.get('classname')+'::'+c.get('name'); bad=[x.tag for x in c if x.tag in('failure','error')]
        d[k]='bad' if bad else ('skip' if c.find('skipped') is not None else 'ok')
    return d
a,b=r(sys.argv[1]),r(sys.argv[2])
print('new bad',[k for k,v in b.items() if v=='bad' and a.get(k)!='bad']); print('fixed',[k for k,v in a.items() if v=='bad' and b.get(k)=='ok']); print('gone',len([k for k in a if k not in b]), 'added',len([k for k in b if k not in a]))
