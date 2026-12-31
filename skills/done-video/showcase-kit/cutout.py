"""Removes the plain studio background behind the cartoon, so it can stand on any colour. Changes only video/public/puppet/clean.png."""
import os
from PIL import Image, ImageFilter; import numpy as np; from scipy import ndimage as N
HOME=os.path.expanduser(os.environ.get("DONE_VIDEO_HOME","~/.done-video"))
im=Image.open(HOME+"/avatar/puppet/clean.png").convert("RGB"); a=np.asarray(im).astype(int); h,w=a.shape[:2]
bg=np.abs(a-np.median(a[:12,:12].reshape(-1,3),0)).max(2)<=22   # everything the colour of the top left corner ...
lab,_=N.label(bg); keep={lab[2,2],lab[2,w-3],lab[h-3,2],lab[h-3,w-3]}-{0}   # ... that is joined to a corner of the picture
out=N.binary_dilation(np.isin(lab,list(keep)),iterations=2)
im.putalpha(Image.fromarray(((~out)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1))); im.save("video/public/puppet/clean.png")
print("background removed:",round(out.mean(),2),"of the picture (about 0.3 to 0.6 is right)")
