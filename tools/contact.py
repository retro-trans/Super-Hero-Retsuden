"""Contact sheet: py -3.11 tools/contact.py OUT.png COLS IMG..."""
import sys
from PIL import Image
ims=[Image.open(p).convert('RGB') for p in sys.argv[3:]]; c=int(sys.argv[2])
w,h=ims[0].size; r=(len(ims)+c-1)//c
o=Image.new('RGB',(w*c,h*r))
for i,m in enumerate(ims): o.paste(m.resize((w,h)),(i%c*w,i//c*h))
o.save(sys.argv[1])
