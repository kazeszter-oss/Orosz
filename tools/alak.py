import csv,json,re
D='/home/claude/dict/';A='/home/claude/app/'
n=lambda s:s.replace("'",'').lower().replace('ё','е')
W=json.load(open(A+'words.json'));wi={}
for w in W: wi.setdefault(n(w[0]),w)
K={};FO={};OVR={}
for l in open('/home/claude/app/tools/kieg.txt'):
    a,b=l.rstrip('\n').split('=',1)
    if a[0]=='!':
        a=a[1:]; OVR[n(a)]=(a,b); K.pop(n(a),None)
        if n(a) not in wi: K[n(a)]=(a,b)
        continue
    if '=' in b: b,FO[n(a)]=b.split('=',1)
    if n(a) not in wi: K.setdefault(n(a),(a,b))
C={}
for f in('nouns','verbs','adjectives','others'):
    for r in csv.DictReader(open(D+f+'.csv'),delimiter='\t'):
        C.setdefault(n(r['bare']),[]).append((f,r))
NEM={'bare','accented','translations_en','translations_de','aspect','partner','gender','animate','indeclinable','sg_only','pl_only','superlative'}
def tisz(x):
    x=x.strip().strip('*').replace('(','').replace(')','')
    x=re.sub(r"[^а-яёА-ЯЁ'\-]",'',x)
    if len(re.findall('[аеёиоуыэюя]',x,re.I))==1: x=x.replace("'",'')
    if 'ё' in x.lower(): x=x.replace("'",'')
    return x
def alakok(k,bare):
    o=[]
    for f,r in C.get(k,[]):
        if r['bare'].lower()!=bare.replace("'",'').lower(): continue
        if f=='nouns' and r['pl_nom']: r={'pl_nom':r['pl_nom'],**{a:b for a,b in r.items() if a!='pl_nom'}}
        for c,v in r.items():
            if c in NEM or not v: continue
            if c=='comparative' and ' ' in v: v=v.split(',')[0]
            for x in re.split(r'[,;/]',v):
                x=tisz(x)
                if len(x)>1 or x in 'яе': o.append(x)
    return o
KEZI={ # névmások, számnevek, létige
"я":"меня' мне мной мно'ю","ты":"тебя' тебе' тобо'й тобо'ю","он":"его' ему' им нём него' нему' ним","она":"её ей е'ю неё ней не'ю","мы":"нас нам на'ми","вы":"вас вам ва'ми","они":"их им и'ми них ним ни'ми",
"кто":"кого' кому' кем ком","что":"чего' чему' чем чём","никто":"никого' никому' нике'м","ничто":"ничего' ничему' ниче'м","себя":"себе' собо'й собо'ю",
"быть":"бу'ду бу'дешь бу'дет бу'дем бу'дете бу'дут будь бу'дьте был была' бы'ло бы'ли","есть":"","два":"две двух двум двумя'","три":"трёх трём тремя'","четыре":"четырёх четырём","один":"одна' одно' одни' одного' одному' одни'м одно'м одно'й одну' одни'х",
"сам":"сама' само' са'ми самого' самому' сами'м само'м само'й саму' сами'х","чей":"чья чьё чьи чьего' чьей","наш":"на'ша на'ше на'ши на'шего на'шему на'шим на'шем на'шей на'шу на'ших на'шими","ваш":"ва'ша ва'ше ва'ши ва'шего ва'шему ва'шим ва'шем ва'шей ва'шу ва'ших ва'шими","должен":"должна' должно' должны'","весь":"весь всего' всему' всем всём вся всей всю все всех все'ми"}
W.append(["он","ő (férfi)"]);
ki=[];seen=set();ures=[]
for k,acc,hu in [(k,w[0],0) for k,w in wi.items() if not re.search(r'[ ?!.]',k)]+[(k,None,v[1]) for k,v in K.items()]:
    if acc is None:
        c=C.get(k)
        a0=K[k][0]
        if k in FO: ki.append([a0,hu,FO[k]]); continue
        if not c and "'" not in a0 and 'ё' not in a0 and a0 not in('Русь','мне','мной','нас','нам','вас','вам','ей','им'): ures.append(k); continue
        if not c: ki.append([a0,hu,'']); continue
        c=[z for z in c if z[1]['bare'].lower()==a0.lower()] or c
        if "'" in a0 and not any(r['accented'].split(',')[0].strip()==a0 for _,r in c): print('hangsúly?',a0,[r['accented'] for _,r in c])
        acc=tisz(c[0][1]['accented'].split(',')[0]) or c[0][1]['bare']
    fo=[x for x in KEZI.get(k,'').split() if x] if k in KEZI else alakok(k,acc)
    if k=='весь': pass
    s=[]
    for x in fo:
        if x.replace("'",'').lower()!=acc.replace("'",'').lower() or x!=acc:
            if n(x)==k and not ("'" in x and x!=acc and "'" in acc): continue
            if x not in s: s.append(x)
    if k in OVR and hu==0: hu=OVR[k][1]
    if hu==0 and not s: continue
    ki.append([acc,hu,' '.join(s)])
for k in('его','ее','их'):
    if k not in wi: ki.append([{'его':"его'",'ее':'её','их':'их'}[k],{'его':'övé, az ő … (férfié); őt','ее':'övé, az ő … (nőé); őt','их':'övék, az ő …-ük; őket'}[k],''])
json.dump(ki,open(A+'alak.json','w'),ensure_ascii=False,separators=(',',':'))
import os,gzip
print(len(ki),'kieg',sum(1 for x in ki if x[1]),'alak',sum(len(x[2].split()) for x in ki),os.path.getsize(A+'alak.json'),len(gzip.compress(open(A+'alak.json','rb').read())))
print('nincs a szótárban:',ures)
