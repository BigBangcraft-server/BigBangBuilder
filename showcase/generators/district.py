# A bounded neighbourhood generator. Cities share their world-space arterial grid.
s=scene
B=s.box;P=s.block
i,j=params.get('tile',[0,0])
palette=params.get('district','harbor')
s.bounds([0,-4,0],[64,48,64])
s.part('ground')
stone='stone_bricks'
wood='stripped_spruce_log'
leaf='flowering_azalea_leaves[persistent=true]'
B((0,-2,0),(63,-1,63),'stone')
B((0,0,0),(63,0,63),'moss_block')
s.part('avenue',uses=['ground'])
for a,b,m in [(27,36,'polished_andesite'),(28,35,'stone_bricks'),(30,33,'smooth_stone')]:
    B((a,0,0),(b,0,63),m)
    B((0,0,a),(63,0,b),m)
for t in (4,23,40,59):
    for q in (28,35):
        P(t,0,q,'ochre_froglight')
        P(q,0,t,'ochre_froglight')
for name,a,b in [('across',[0,0,32],[63,0,32]),('along',[32,0,0],[32,0,63])]:
    s.route(name,a,b)
def pole(x,z):
    B((x,1,z),(x,3,z),wood)
    P(x,4,z,'ochre_froglight')
    P(x,5,z,'dark_oak_slab')
for x in (26,37):
    for z in (26,37):pole(x,z)
def tree(x,z,h=6,blossom=False):
    B((x,1,z),(x,h,z),'dark_oak_log')
    for t,r in [(h-1,2),(h,2),(h+1,1),(h+2,0)]:
        for a in range(-r,r+1):
            for b in range(-r,r+1):
                if a*a+b*b<=r*r+1:P(x+a,t,z+b,'cherry_leaves[persistent=true]' if blossom else leaf)
def roof(x,z,r,d,h,shape,mat):
    for u in range(-r-1,r+2):
        for v in range(-d-1,d+2):
            k=r+1-abs(u)
            edge=d+1-abs(v)
            if shape=='hip':k=min(k,edge)
            if shape=='cross':k=max(k,edge if abs(v)<=3 else 0)
            y=h+k*2//3
            if abs(v)==d and abs(u)<=r:B((x+u,h,z+v),(x+u,y,z+v),'spruce_planks')
            P(x+u,y,z+v,mat)
            if abs(u)>r or abs(v)>d:P(x+u,y-1,z+v,'dark_oak_planks')
def lot(index,x,z,side):
    part='house'+str(index)
    s.part(part,uses=['avenue'])
    r=rng.randint(5,9);d=rng.randint(5,8);h=rng.randint(5,8)
    front=z+side*d
    variant=rng.choice(['hip','gable','gable','cross'])
    roofmat=rng.choice({'harbor':['dark_prismarine','warped_planks'],'market':['bricks','red_terracotta'],'heights':['polished_deepslate','deepslate_tiles'],'grove':['dark_oak_planks','mud_bricks']}[palette])
    white=rng.choice(['calcite','smooth_sandstone','white_terracotta','quartz_bricks'])
    B((x-r,0,z-d),(x+r,0,z+d),'spruce_planks')
    for t in [-1,1]:
        B((x-r,1,z+t*d),(x+r,h-1,z+t*d),white)
        B((x+t*r,1,z-d),(x+t*r,h-1,z+d),white)
        for u in range(-r+1,r):
            if abs(u) in [2,3,r-1]:B((x+u,2,z+t*d),(x+u,3,z+t*d),'yellow_stained_glass')
        for v in range(-d+1,d):
            if v%4 in (0,1):B((x+t*r,2,z+v),(x+t*r,3,z+v),'yellow_stained_glass')
        for a in [-r,0,r]:B((x+a,1,z+t*d),(x+a,h-1,z+t*d),wood)
        B((x-r,h-1,z+t*d),(x+r,h-1,z+t*d),'dark_oak_planks')
        B((x+t*r,h-1,z-d),(x+t*r,h-1,z+d),'dark_oak_planks')
    B((x-r+1,h-1,z-d+1),(x+r-1,h-1,z+d-1),'birch_planks')
    P(x,h-1,z,'shroomlight')
    roof(x,z,r,d,h,variant,roofmat)
    B((x-1,0,front+side),(x+1,0,32),'coarse_dirt')
    B((x-1,0,27),(x+1,0,36),'stone_bricks')
    s.cut((x-1,1,front),(x+1,3,front))
    B((x-2,4,front+side),(x+2,4,front+2*side),roofmat)
    for a in (-2,2):
        B((x+a,1,front+2*side),(x+a,3,front+2*side),wood)
        P(x+a,3,front+side,'lantern[hanging=true]')
    for a in (-1,1):
        B((x+a*3,1,front+side),(x+a*(r-1),1,front+side),leaf)
    # Hearth, sleeping alcove, workbench and reading table
    B((x-r+1,1,z-d+1),(x-r+1,3,z+d-1),'bookshelf')
    B((x+r-2,1,z-side*(d-1)),(x+r-1,1,z-side*(d-3)),'cyan_wool')
    B((x+r-2,2,z-side*(d-1)),(x+r-1,2,z-side*(d-1)),'white_carpet')
    B((x-3,1,z-1),(x-2,1,z+1),'spruce_planks')
    P(x-3,2,z,'lantern')
    P(x+2,1,z,'crafting_table')
    B((x-1,0,z-1),(x+1,0,z+1),'red_wool')
    if rng.random()<.65:
        B((x+r-2,h-1,z-side*2),(x+r-1,h+3,z-side*2),stone)
    s.room('interior'+str(index),part,[x-r,1,z-d,x+r,h-1,z+d])
    s.route('portal'+str(index),(x,0,32),(x,0,z))
def park(x,z):
    B((x-8,0,z-8),(x+8,0,z+8),'cut_sandstone')
    s.revolve(x,z,[(6,1),(6,2)],'stone_bricks',wall=1)
    s.revolve(x,z,[(5,1),(5,1)],'light_blue_stained_glass')
    s.revolve(x,z,[(2,1),(1,5),(3,6)],'smooth_quartz')
    P(x,7,z,'sea_lantern')
    for a in [-1,1]:
        for b in [-1,1]:pole(x+a*7,z+b*7)
def beacon(x,z):
    s.revolve(x,z,[(6,1),(5,3),(4,16),(5,18)],stone,wall=2)
    B((x-5,18,z-5),(x+5,18,z+5),'smooth_sandstone')
    B((x-2,19,z-2),(x+2,22,z+2),'shroomlight')
    for a in [-3,3]:
        for b in [-3,3]:B((x+a,19,z+b),(x+a,22,z+b),wood)
    s.revolve(x,z,[(6,23),(0,30)],'dark_prismarine')
    B((x,31,z),(x,32,z),'gold_block')
    s.cut((x-1,1,z-6),(x+1,3,z+6))
    B((x-1,0,z-6),(x+1,0,z+6),'smooth_stone')
def landmark(x,z,side,style,index):
    part="civic"+str(index)
    s.part(part,uses=['avenue'])
    r=8
    floor="polished_diorite"
    B((x-r,0,z-r),(x+r,0,z+r),floor)
    B((x-r,1,z-r),(x+r,6,z+r),"smooth_quartz" if style=="modern" else "stone_bricks" if style=="castle" else "white_terracotta")
    s.cut((x-r+1,1,z-r+1),(x+r-1,6,z+r-1))
    for sign in [-1,1]:
        for a in range(-6,7):
            if abs(a)%4!=0:
                color="light_blue_stained_glass" if style=="modern" else "orange_stained_glass"
                B((x+a,2,z+sign*r),(x+a,5,z+sign*r),color)
                B((x+sign*r,2,z+a),(x+sign*r,5,z+a),color)
    B((x-r,7,z-r),(x+r,7,z+r),"spruce_planks")
    for a in [-5,0,5]:
        for b in [-5,0,5]:P(x+a,7,z+b,"sea_lantern")
    if style=="castle":
        for a in [-8,8]:
            for b in [-8,8]:
                s.revolve(x+a,z+b,[(3,1),(2,3),(2,10),(3,11)],"stone_bricks",wall=1)
                s.revolve(x+a,z+b,[(3,12),(0,18)],"deepslate_tiles")
                P(x+a,19,z+b,"gold_block")
                for y in (4,8):
                    for u in (-2,2):P(x+a+u,y,z+b,"shroomlight")
        for t in range(-7,8,2):
            for side2 in [-8,8]:
                P(x+side2,8,z+t,stone)
                P(x+t,8,z+side2,stone)
        B((x-4,8,z-4),(x+4,12,z+4),"polished_andesite")
        roof(x,z,5,5,13,'hip','deepslate_tiles')
        B((x,16,z),(x,22,z),'spruce_log')
        B((x,20,z),(x+4,22,z),'red_wool')
    elif style=="modern":
        B((x-10,7,z-10),(x+10,7,z+10),"smooth_quartz")
        B((x-8,8,z-8),(x+1,10,z+8),'cyan_stained_glass')
        B((x-9,11,z-9),(x+2,11,z+9),'smooth_quartz')
        B((x-10,1,z-8),(x-8,12,z-5),'stripped_jungle_log')
        for a in [-6,-3,0,3,6]:P(x+a,7,z,'sea_lantern')
        for a in [3,5,7]:B((x+a,8,z-5),(x+a,8,z+5),leaf)
    else:
        for a in [-8,-4,0,4,8]:
            for b in (-8,8):
                B((x+a,1,z+b),(x+a,7,z+b),'red_terracotta')
                B((x+b,1,z+a),(x+b,7,z+a),'red_terracotta')
        for y0,rr in [(7,11),(13,8),(18,5)]:
            if y0>7:B((x-rr+2,y0-3,z-rr+2),(x+rr-2,y0,z+rr-2),'red_terracotta')
            for a in range(-rr,rr+1):
                for b in range(-rr,rr+1):
                    k=rr-max(abs(a),abs(b))
                    rise=k*k//(2*rr)+max(0, min(abs(a),abs(b))-rr+2)
                    P(x+a,y0+rise,z+b,'dark_prismarine')
                    if not k:P(x+a,y0+rise-1,z+b,'dark_oak_planks')
        B((x,20,z),(x,24,z),'gold_block')
    B((x-2,0,z+side*7),(x+2,0,32),floor)
    s.cut((x-1,1,z+side*8),(x+1,4,z+side*8))
    for a in [-5,5]:
        B((x+a,1,z-4),(x+a,1,z+4),'dark_oak_planks')
        for b in [-4,0,4]:
            P(x+a,2,z+b,'lantern')
    B((x-5,1,z-side*6),(x+5,4,z-side*6),'bookshelf')
    # Keep the rear aisle accessible between the circular tower walls.
    if style=="castle":
        s.cut((x-1,1,z-side*6),(x+1,3,z-side*6))
        for a in [-1,1]:
            for b in [-1,1]:
                s.cut((x+6*a,1,z+6*b),(x+7*a,3,z+7*b))
    B((x-1,0,z-side*5),(x+1,0,z+side*7),'red_wool')
    s.room('salon'+str(index),part,[x-r,1,z-r,x+r,6,z+r])
    s.route('portal'+str(index),(x,0,32),(x,0,z))
def wild(x,z,kind,index):
    s.part('parkland'+str(index),uses=['ground'])
    if kind=='ridge':
        for a,b,r in [(0,0,10),(-5,4,6),(4,-4,7)]:
            height=r+rng.randrange(2,8)
            for y in range(1,height+1):
                radius=max(1,round(r*(1-y/height)**.8))
                s.revolve(x+a,z+b,[(radius,y),(radius,y)],'stone' if y<height-3 else 'snow_block')
    elif kind=='plaza':
        park(x,z)
    elif kind=='farm':
        B((x-9,0,z-9),(x+9,0,z+9),'coarse_dirt')
        for a in range(-8,9,3):
            B((x+a,0,z-8),(x+a,0,z+8),'blue_terracotta')
            for b in range(-8,9):
                P(x+a+1,1,z+b,rng.choice(['pumpkin','melon','hay_block']))
        for a in [-9,9]:
            for b in [-9,9]:pole(x+a,z+b)
    else:
        for a,b in [(-5,-6),(0,6),(-8,4),(2,1),(5,-4),(7,7),(-2,-1),(9,0)]:
            tree(x+a,z+b,rng.randrange(5,12),palette=='grove')
        s.revolve(x-3,z+1,[(4,0),(4,0)],'light_blue_stained_glass')
size=params.get("side",512)//64
m=size//2
for index,(x,z,side) in enumerate([(13,13,1),(50,13,1),(13,50,-1),(50,50,-1)]):
    orchard_zone=(i+j+index)%3==0
    if j==m-1 and i in (m-1,m):
        if index==0:landmark(x,z,side,'castle',index)
        elif index==3:landmark(x,z,side,'modern',index)
        else:wild(x,z,'plaza',index)
    elif i==size-1 and index%2==1:wild(x,z,'ridge',index)
    elif palette=='grove' and index==0:landmark(x,z,side,'pagoda',index)
    elif i==0 and index%2==0 and j%2==0:wild(x,z,'farm',index)
    elif (i*5+j*3+index)%7==0:wild(x,z,'forest',index)
    elif (i*3+j+index*2)%11==0:wild(x,z,'plaza',index)
    elif (i*7+j*5+index*4)%19==1:
        s.part('beacon'+str(index),uses=['ground']);beacon(x,z)
        s.route('tower'+str(index),(x,0,32),(x,0,z))
    elif palette=='market' and index==(i+j)%4:landmark(x,z,side,'modern',index)
    else:lot(index,x+rng.randint(-1,1),z+rng.randint(-1,1),side)
s.part('orchard')
for x in (2,23,40,61):
    for z in (2,24,39,61):
        if rng.random()>.35:tree(x,z,rng.randint(4,9),palette=='grove')
# A meandering canal across two adjoining districts. Shared coordinates at the seam.
s.part('canal')
for x in range(64):
    t=i*64+x
    center=round(1.4*math.sin(t/24))
    for a in range(-2,3):
        z=(m*64+center+a)-64*j
        if not 0<=z<64:continue
        if abs(x-32)<=5:
            B((x,-1,z),(x,0,z),'stone_bricks')
        else:
            B((x,0,z),(x,21,z),'air')
            P(x,0,z,'prismarine_bricks' if abs(a)==2 else 'cyan_stained_glass')
            P(x,-1,z,'light_blue_concrete')
