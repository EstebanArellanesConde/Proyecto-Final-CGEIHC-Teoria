import numpy as np

def viewport(clip, width, height):
    ndc=clip[:,:3]/clip[:,3,None]
    return np.column_stack(((ndc[:,0]+1)*width/2,(1-ndc[:,1])*height/2,ndc[:,2]))
