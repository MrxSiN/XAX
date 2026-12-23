# scratch: applies the int32 edits to BBC's fold.bf; fields by name, comments free of the eight characters
import re
F=dict(A=0,V=1,D=2,I=3,E=4,CK=5,NC=6,RUN=7,P=8,S=9,T=10,LL=9,LR=10,M=11,K=12,X=13,Y=14,Z=15)
def bf(src,at,end):
    out='';p=F[at]
    for t in re.findall(r'@\w+|[><]\d+|.',src.replace(' ','').replace('\n','')):
        if t[0]=='@': d=F[t[1:]]-p; out+='>'*d if d>0 else '<'*-d; p+=d
        elif t[0] in '<>' and len(t)>1: out+=t[0]*int(t[1:])
        else: out+=t
    assert p==F[end],(p,end); return out
s=open('/home/user/BBC/compiler/fold.bf').read()
def rep(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
L=lambda src,at,end,c: bf(src,at,end)+'  '+c+'\n'
nz=lambda c,t,act: f'@{c}[-@{t}+@{c}]@{t}[[-@{c}+@{t}]{act}@{t}]'
rep('centre visited  is the cursor  RUN set\n','centre visited  is the cursor  RUN set\n'+L('@X,[-@RUN+@X]@RUN','RUN','RUN','the profile byte makes RUN one for byte cells and two for int32 cells'))
rep('[<<<<<<<<<<<<+>>>>>>>>>>>>->]<<  plus','[<<<<<<<<<<<<+>>>>>>>>>+>>>->]<<  plus  M is one')
rep('[<<<<<<<<<<<<->>>>>>>>>>>>->]<<  minus','[<<<<<<<<<<<<->>>>>>>>>++>>>->]<<  minus  M is two')
pre=''
pre+=L('@RUN-[-@X+@RUN]+@X[-@RUN+','X','RUN','int32 cells  decide whether the segment must end before this byte')
pre+=L('@M[-@Z+@M[-@Z-','RUN','Z','a minus  first take it back to see the old delta')
pre+=L('@D+'+nz('D','X','@Y+')+nz('CK','X','@Y[-]'),'Z','X','Y is a positive run')
pre+=L('@D[-@X+@Z+@D]@Z[-@D+@Z]@X'+'-'*129+'@M+@X[[-]@M-@X]@M[-@Y+@M]','X','M','or a run of minus 127')
pre+=L('@M+@Y[-@K'+'+'*11+'@M-@Y]@M[-@D-@CK[-]+@M]','M','M','kind 11 ends the segment first  otherwise CK marks a negative run')
pre+=L('@M]@Z[-@D-'+nz('CK','X','@Y+'),'M','X','a plus  Y is a negative run')
pre+=L('@D[-@X+@M+@D]@M[-@D+@M]@X'+'-'*127+'@M+@X[[-]@M-@X]@M[-@Y+@M]','X','M','or a run of 127')
pre+=L('@M+@Y[-@K'+'+'*10+'@M-@Y]@M[-@D+@M]@Z]@M]','M','M','kind 10 ends the segment first')
pre+=L('@K[-@X+@Z+@K]@Z[-@K+@Z]@X-@M+@X[[-]@M-@X]@M[-'+nz('LL','X','@K'+'+'*11)+'@M]','M','M','a move right after a move left is kind 12')
pre+=L('@K[-@X+@Z+@K]@Z[-@K+@Z]@X--@M+@X[[-]@M-@X]@M[-'+nz('LR','X','@Y+')+nz('D','X','@Y+')+'@Y[[-]@K'+'+'*11+'@Y]@M]','M','M','a move left after a move right or a changed cell is kind 13')
pre+=L('@X]@M[-]@X','M','X','M cleared  back to X')
rep('[-]  clear X\n','[-]  clear X\n'+pre)
rep('<<-[-]<<<]  S is 2 for delta one and 1 for delta minus one\n','<<-[-]<<<]  S is 2 for delta one and 1 for delta minus one\n'+L('@RUN-[-@X+@RUN]+@X[-@RUN+@S--[-@T+@S]@T[[-@S+@T]@S++@T]@X]@T','T','T','int32 cells fold only delta minus one'))
rep('[>[-]>>>>>[-]+>[-]>>>>>[-','[>[-]>>>>>[-]+>[->>>>>>>>>>>>>>>>+<<<<<<<<<<<<<<<<]>>>>>[-'); rep('reset the window and carry K right','reset the window and carry RUN and K right')
rep('>>>[>>>>>>>>>[-','>>>[>>>>[-<<<<<<<<<<<<<<<<+>>>>>>>>>>>>>>>>]>>>>>[-'); rep('carry K back to the centre','carry RUN and K back to the centre')
rep('<<+>>>>>->+>>>>>  new centre cursor with RUN','<<+>>>>>->>>>>>  new centre cursor')
rep('[<<<<<<<->>>>>>>->]<<+++++++[-]  an open is pending  an end stops\n','[<<<<<<<[-]>>>>>>>->]<<  an open is pending  an end stops\n'
 +'--->+<[>-]>['+bf('@D+@Y','Y','Y')+'->]<<->+<[>-]>['+bf('@D-@CK+@Y','Y','Y')+'->]<<  kinds 10 and 11 are the first change of the new segment\n'
 +'->+<[>-]>[<<<+>>>->]<<->+<[>-]>[<<<++>>>->]<<+++++++++++++[-]  M is one for kind 12 and two for kind 13\n'
 +L('@K[-]@M[-@X+@M[-@X-@Y+@M]]@X','X','X','K cleared here since the cursor moves  X is a move right  Y a move left')
 +bf('@X[-@RUN[->16+<16]@NC+>16-@V[-]+@LR+@X]','X','X')+'  the new segment starts with a move right\n'
 +bf('@Y[-@RUN[-<16+>16]@NC+<16-@V[-]+@LL+@Y]@X','X','X')+'  or left\n')
# notes in the header
rep('# Input  the filtered primitive','# Input  one profile byte  zero for byte cells and one for checked int32 cells  then\n#        the filtered primitive')
rep('#   7 RUN  main loop flag  travels with the cursor','#   7 RUN  main loop flag  travels with the cursor  two for int32 cells')
rep('#   5 CK   a turning point was left here and needs a bounds check','#   5 CK   a turning point was left here and needs a bounds check\n#          for int32 cells the run of changes here is negative')
rep('# 9 a close folded into multiply form\n','''# 9 a close folded into multiply form
# 10 plus  11 minus  12 right  13 left  each ends an int32 segment and starts the next
#
# An int32 cell never wraps  every step is checked  so the order of failures counts
# An int32 segment moves one way only and each cell has changes of one sign  at most 127
# A segment that moves left ends at the first cell it changes  because the slots are
# emitted from the left  Then every bounds check and every overflow check comes in the
# order of the program  Only a loop that is a single minus folds  to a clear
''')
for l in s.split('\n'):
    if l.startswith('#') or '  ' in l:
        c=l if l.startswith('#') else l.split('  ',1)[1]
        assert not re.search(r'[><+\-.,\[\]]',c),l
open('fold.bf','w').write(s)
