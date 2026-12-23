# scratch: build the base stores of the #352 fixtures with the reference constructors (input construction only)
import sys
W='/home/user/wt/resource-bounds/compiler'
sys.path[:0]=[W+'/reference',W+'/src',W+'/tests',W]
from xax_compiler import *
from xax_graph_builder import GraphBuilder, program_store
from test_xax_recursion import factorial_group, caller
B32=bits_type(32)
OUT=sys.argv[1]
def write(name,reader):
    data=reader.data if hasattr(reader,'data') else reader._data
    open('%s/%s.xax'%(OUT,name),'wb').write(data)
def store(entry,objects,name):
    write(name,program_store(entry,x86_64_windows_general_target(),objects))

def add_callee():
    g=graph_fragment([Block((B32,B32),(Node(Operation.ADD_WRAP,(ValueRef.parameter(0,0),ValueRef.parameter(0,1)),(B32,)),),Terminator.return_((ValueRef.node_result(0,0),)))])
    return g,function(g,(B32,B32),(B32,))

# direct calls only: accepted with the carrier
g,callee=add_callee()
cg=graph_fragment([Block((B32,B32),(Node(Operation.CALL_DIRECT,(ValueRef.parameter(0,0),ValueRef.parameter(0,1)),(B32,),entity=callee),),Terminator.return_((ValueRef.node_result(0,0),)))])
entry=function(cg,(B32,B32),(B32,))
store(entry,[B32,g,callee,cg,entry],'base-direct')
# recursion
group,objects=factorial_group()
member=group_member_function(group,0)
entry,extra=caller(member)
store(entry,[*objects,*extra,member,entry],'base-recursion')
# indirect call
opaque=call_interface_type((B32,B32),(B32,))
fnptr=call_interface_pointer_type((B32,B32),(B32,))
contract=call_contract((B32,B32),(B32,),may_return=True,may_trap=False)
g,callee=add_callee()
nodes=(Node(Operation.FUNCTION_ADDRESS,(),(fnptr,),entity=callee),
       Node(Operation.CALL_INDIRECT,(ValueRef.node_result(0,0),ValueRef.parameter(0,0),ValueRef.parameter(0,1)),(B32,),entity=contract))
ig=graph_fragment([Block((B32,B32),nodes,Terminator.return_((ValueRef.node_result(0,1),)))])
entry=function(ig,(B32,B32),(B32,))
store(entry,[B32,opaque,fnptr,g,callee,contract,ig,entry],'base-indirect')
# a function address that leaves the program, in a callee of the entry
g,callee=add_callee()
ag=graph_fragment([Block((),(Node(Operation.FUNCTION_ADDRESS,(),(fnptr,),entity=callee),),Terminator.return_((ValueRef.node_result(0,0),)))])
give=function(ag,(),(fnptr,))
cg=graph_fragment([Block((),(Node(Operation.CALL_DIRECT,(),(fnptr,),entity=give),),Terminator.return_((ValueRef.node_result(0,0),)))])
entry=function(cg,(),(fnptr,))
store(entry,[B32,opaque,fnptr,g,callee,ag,give,cg,entry],'base-callback')
print('ok')
