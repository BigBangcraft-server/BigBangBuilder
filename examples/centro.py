# Executed by the Builder SDK. Front faces north (negative Z).
s=scene
s.bounds([-19,-2,-10],[39,38,37])
B=s.box
P=s.block
W='smooth_quartz'
T='quartz_bricks'
D='dark_oak_planks'
Q='quartz_pillar'
G='yellow_stained_glass'
R='red_terracotta'
wood='stripped_spruce_log'
h=params.get('tower',21)
wing=params.get('wing',8)
main=params.get('main',6)
def arc(x,y,z,r,mat):
    for i in range(-r,r+1):
        a=round(math.sqrt(r*r-i*i))
        B((x+i,y+a,z),(x+i,y+a+1,z),mat)
def roof(x,z,r,length,y):
    # Curved red eaves, pale verge and a dark wooden frame
    for i in range(-r,r+1):
        k=abs(i)
        rise=round((r-k)*0.45+0.045*(r-k)**2)
        level=y+rise
        B((x+i,y-1,z+1),(x+i,level,z+1),T)
        B((x+i,y-1,z+length-1),(x+i,level,z+length-1),T)
        B((x+i,level-1,z),(x+i,level-1,z+length),D)
        B((x+i,level,z),(x+i,level,z+length),R)
        for j in [z-1,z+length]:
            B((x+i,level-1,j),(x+i,level,j),'bricks')
            P(x+i,level-2,j,W)
        if k:
            B((x+i,level+1,z-1),(x+i,level+1,z+length),'brick_stairs[facing='+('west' if i>0 else 'east')+']')
        else:
            B((x,level+1,z-1),(x,level+1,z+length),'bricks')
            B((x,level+2,z-1),(x,level+2,z+length),'brick_slab')
def lancet(x,z,y):
    B((x-1,y,z),(x+1,y+3,z),G)
    B((x,y,z),(x,y+4,z),D)
    B((x-1,y+2,z),(x+1,y+2,z),D)
    for side in (-1,1):
        B((x+2*side,y-1,z-1),(x+2*side,y+3,z-1),Q)
    arc(x,y+3,z-1,2,W)
    B((x-2,y-1,z-1),(x+2,y-1,z-1),'smooth_sandstone')
def shrub(x,z):
    P(x,1,z,'cut_sandstone')
    P(x,2,z,'flowering_azalea_leaves[persistent=true]')
    if (x+z)%3==0:P(x,3,z,'azalea_leaves[persistent=true]')
s.part('garden')
B((-16,-2,-6),(16,-1,22),'stone_bricks')
B((-16,0,-6),(16,0,22),'moss_block')
B((-14,0,-4),(14,0,20),'smooth_sandstone')
B((-4,0,-8),(4,0,4),'polished_diorite')
for side in (-1,1):
    for x in range(5,15):
        shrub(x*side,-4)
    for z in range(-3,20):shrub(side*15,z)
    for z in (-5,5,17):
        x=side*(5 if z<0 else 16)
        B((x,1,z),(x,2,z),'stone_bricks')
        P(x,3,z,'lantern')
s.part('great_hall',uses=['garden'])
B((-13,0,2),(13,0,19),'birch_planks')
B((-12,0,3),(12,0,18),'polished_diorite')
B((-1,0,1),(1,0,12),'red_wool')
for x in [-13,13]:
    B((x,1,2),(x,8,19),T)
    for z in (4,10,16):
        B((x,2,z),(x,5,z+2),G)
        B((x,1,z-1),(x,7,z-1),wood)
        B((x,4,z),(x,4,z+2),D)
for z in (2,19):
    B((-13,1,z),(13,8,z),W)
    for x in (-13,-5,5,13):
        B((x,1,z-1),(x,8,z),Q)
        B((x-1,1,z-1),(x+1,1,z-1),'smooth_sandstone')
    for x in (-9,9):lancet(x,z,2)
s.cut((-2,1,2),(2,6,2))
B((-13,8,2),(13,8,19),'spruce_planks')
for z in (4,9,14,18):
    B((-12,7,z),(12,7,z),D)
    for x in (-9,-4,0,4,9):
        P(x,7,z,'shroomlight')
        P(x,6,z,'lantern[hanging=true]')
s.part('wings',uses=['great_hall'])
for side in [-1,1]:
    roof(9*side,1,5,20,wing)
    lancet(9*side,1,3)
    B((9*side-2,2,-1),(9*side+2,2,-1),'flowering_azalea_leaves[persistent=true]')
    for x in (6,12):
        B((x*side,1,0),(x*side,6,0),Q)
        B((x*side,7,-1),(x*side,7,1),D)
        P(x*side,6,-1,'lantern[hanging=true]')
        B((x*side,2,-1),(x*side,4,-1),'red_wool')
        P(x*side,3,-1,'white_wool')
    for x in (7,11):shrub(x*side,-1)
s.part('nave',uses=['wings'])
B((-5,9,2),(5,14,19),T)
roof(0,0,main,21,15)
lancet(0,0,13)
for sign in [-1,1]:
    B((sign*4,7,-1),(sign*4,12,-1),Q)
    for i in range(3):
        B((sign*(4+i),8-i,-1),(sign*(4+i),9-i,-1),'flowering_azalea_leaves[persistent=true]')
s.part('portico',uses=['great_hall'])
for side in (-1,1):
    x=side*3
    B((x,1,-3),(x,6,1),Q)
    B((x,1,-4),(x,1,1),'smooth_sandstone')
    B((x,5,-4),(x,5,1),T)
    P(x,4,-4,'ochre_froglight')
for z in range(-3,2):arc(0,4,z,3,W)
roof(0,-3,4,5,8)
arc(0,4,-4,3,T)
P(0,6,-3,'lantern[hanging=true]')
s.part('emblem',uses=['portico'])
B((-11,14,-4),(-4,14,-4),D)
B((-4,9,-4),(-4,14,0),D)
P(-11,14,-4,'gold_block')
for x in (-9,-7):
    B((x,11,-4),(x,13,-4),'chain')
for i in range(-3,4):
    for j in range(-3,4):
        d=i*i+j*j
        if d<=11:P(-8+i,8+j,-4,D if d>7 else 'red_concrete' if not i*j else W)
s.part('bell_tower',at=[params.get('tower_x',9),0,params.get('tower_z',13)],uses=['wings'])
B((-3,9,-3),(3,h-5,3),T)
B((-4,h-6,-4),(4,h-6,4),'smooth_sandstone')
for x in (-3,3):
    for z in (-3,3):
        B((x,h-5,z),(x,h,z),Q)
        P(x,h-1,z,'gold_block')
for j in range(h-4,h-1):
    B((-1,j,-1),(1,j,1),'shroomlight')
for i in [-2,0,2]:
    for k in (-2,2):
        B((i,h-4,k),(i,h-1,k),D)
        B((k,h-4,i),(k,h-1,i),D)
B((-4,h,-4),(4,h,4),W)
for j in range(5):
    r=4-j
    B((-r,h+j+1,-r),(r,h+j+1,r),'bricks' if j<4 else 'oxidized_copper')
B((0,h+6,0),(0,h+7,0),'oxidized_copper')
P(0,h+8,0,'end_rod')
s.part('trim',uses=['bell_tower','portico'])
for i in [-1,1]:
    for z in [3,9,15,19]:
        B((i*14,1,z),(i*14,6,z),wood)
        B((i*14,1,z),(i*14,2,z),'cut_sandstone')
        B((i*14,7,z),(i*14,7,z+1),D)
        P(i*14,6,z+1,'lantern[hanging=true]')
    B((i*5,8,-1),(i*5,12,-1),wood)
    B((i*5,13,-2),(i*5,13,1),D)
    P(i*5,12,-2,'lantern[hanging=true]')
    for x in [5,6,7,8,9,10,11,12]:
        if x not in (8,10):
            B((x*i,7-(x%3),-2),(x*i,7,-2),'flowering_azalea_leaves[persistent=true]')
    for z in [3,8,13,18]:
        B((i*5,10,z),(i*5,14,z),wood)
    for z in range(2,20):
        if z%5 in (0,1,2): P(i*5,12,z,'yellow_stained_glass')
    B((i*2,1,-5),(i*2,1,-5),'chiseled_sandstone')
    P(i*2,2,-5,'flowering_azalea_leaves[persistent=true]')
    for x in range(5,15):
        if x%3==0:
            P(i*x,3,-4,'flowering_azalea_leaves[persistent=true]')
for x in range(-4,5):
    if abs(x)>2: B((x,10,-4),(x,10,-3),'azalea_leaves[persistent=true]')
for z in [-8,-7]:
    B((-4,-2,z),(4,-1,z),'stone_bricks')
s.part('reception',uses=['great_hall'])
B((-5,1,12),(5,1,12),'red_terracotta')
B((-5,2,12),(5,2,12),'smooth_quartz_slab')
for x in [-5,0,5]:P(x,1,12,'sea_lantern')
B((-6,1,16),(6,6,16),T)
B((-2,4,15),(2,4,15),'red_concrete')
B((0,2,15),(0,6,15),'red_concrete')
for x in (-5,5):
    B((x-1,1,15),(x+1,4,15),'bookshelf')
    P(x,5,15,'lantern')
s.part('furniture',uses=['great_hall'])
for z in (5,10,15):
    for x in (-12,12):
        P(x,1,z,'spruce_planks')
        P(x,2,z,'lantern')
    B((8,1,z),(10,1,z+1),'cyan_wool')
    B((11,1,z),(11,1,z+1),'white_wool')
    B((11,2,z),(11,2,z+1),'white_carpet')
    B((-11,1,z),(-9,1,z),'spruce_stairs[facing=north]')
    B((-10,1,z+2),(-9,1,z+2),'dark_oak_slab[type=top]')
    P(-10,2,z+2,'lantern')
for x in [-7,7]:
    for z in (7,13,18):
        B((x,1,z),(x,7,z),Q)
        P(x,5,z,'ochre_froglight')
B((-12,1,8),(-12,3,8),'dark_oak_planks')
P(-11,2,8,'sea_lantern')
P(-11,1,8,'cyan_terracotta')
s.room('espera','furniture',[-12,1,3,-6,6,17])
s.room('enfermaria','furniture',[6,1,3,12,6,17])
s.room('recepcao','reception',[-6,1,11,6,6,17])
for name,a,b in [('entrada',(0,0,-6),(0,0,5)),('balcao',(0,0,4),(0,0,11)),('cura',(0,0,5),(7,0,5)),('espera',(0,0,4),(-10,0,4)),('pc',(0,0,9),(-8,0,9)),('repouso',(0,0,11),(7,0,11))]:s.route(name,a,b)
if params.get('courtyard'):
    s.part('arcade',uses=['portico','trim'])
    leaf='flowering_azalea_leaves[persistent=true]'
    green='azalea_leaves[persistent=true]'
    for side in [-1,1]:
        x=side*3
        s.cut((x,1,-3),(x,4,1))
        for z in [-3,1]:
            B((x,1,z),(x,5,z),Q)
            B((x,1,z),(x,1,z),'chiseled_quartz_block')
            P(x,5,z,'smooth_sandstone')
        B((x,4,-2),(x,4,0),'dark_oak_slab[type=top]')
        P(x,4,-1,'dark_oak_planks')  # full underside for a hanging lantern on block updates
        P(x,3,-1,'lantern[hanging=true]')
        for t in range(4):
            B((side*(2+t),-2,-8+t),(side*(3+t),-1,-8+t),'stone_bricks')
        for z in range(-4,0):
            B((side*5,1,z),(side*5,1,z),'moss_block')
        for i in [6,12]:
            x=i*side
            B((x,1,-1),(x,6,-1),wood)
            B((x,1,-2),(x,2,-2),'smooth_sandstone')
            B((x,3,-2),(x,6,-2),'red_concrete')
            P(x,4,-2,'white_terracotta')
            P(x,7,-2,D)
            P(x,8,-2,'dark_oak_slab')
        if side==1:
            s.cut((7,2,-2),(11,7,1))
            B((7,1,1),(11,1,1),'dark_oak_planks')
            for i in range(7,12):
                P(i,1,-1,'quartz_slab[type=top]')
                P(i,6,-1,'smooth_quartz')
            for i in [7,11]:
                B((i,2,0),(i,5,0),Q)
                P(i,5,-1,D)
            arc(9,4,-1,2,W)
            B((9,6,0),(9,7,0),D)
            P(9,5,0,'lantern[hanging=true]')
            for i in (8,9,10):
                B((i,2,2),(i,5,2),G)
                P(i,4,2,D)
            B((9,2,2),(9,5,2),D)
            for i in (7,8,10,11):
                P(i,7,-2,leaf)
            for i in (7,11):
                P(i,6,-2,green)
        for z in [4,9,14,18]:
            P(side*14,5,z,'smooth_sandstone')
            P(side*14,4,z,'chiseled_sandstone')
            B((side*14,2,z+1),(side*14,2,z+2),leaf)
        for i in (2,3,4):
            P(side*i,6-i+2,-5,'smooth_sandstone')
        B((side*4,1,-6),(side*4,2,-6),'chiseled_stone_bricks')
        P(side*4,3,-6,'lantern')
        for i in range(5,16):
            if i in [6,7,11,12,13,14]:
                P(i*side,1,-5,green if i%2 else leaf)
        for z in range(0,19,2):
            P(16*side,1,z,green)
        # Timber verge around central window
        B((side*3,12,-1),(side*3,15,-1),wood)
        P(side*3,15,-2,D)
        P(side*3,14,-2,'lantern[hanging=true]')
        for z in (4,10,16):
            for k in (-1,0,1):
                x=side*(main-1)
                B((x,15,z+k),(x,17,z+k),wood)
                P(x,16,z+k,'orange_stained_glass')
                B((x-side,18,z+k),(x+side,18,z+k),'dark_oak_slab[type=top]')
    # A pair of broad ornamental trees behind the side yards
    s.part('orchard',uses=['garden'])
    for side in [-1,1]:
        x=side*15
        for z,h0 in [(2,7),(15,10)]:
            B((x,1,z),(x,h0,z),'dark_oak_log')
            for y,r in [(h0-2,2),(h0-1,3),(h0,3),(h0+1,2),(h0+2,1)]:
                for i in range(-r,r+1):
                    for j in range(-r,r+1):
                        if i*i+j*j<=r*r+1 and (i*side>=-1 or y>8) and rng.random()>.12:
                            P(x+i,y,z+j,leaf if rng.random()<.26 else green)
    s.part('hospitality',uses=['reception','furniture'])
    for side in [-1,1]:
        for z in [5,10]:
            B((side*4,0,z-1),(side*5,0,z+1),'light_gray_wool')
            B((side*5,1,z),(side*5,1,z),'cut_sandstone')
            P(side*5,2,z,green)
            P(side*5,3,z,leaf)
        P(side*4,3,12,'lantern')
        B((side*4,2,12),(side*4,2,12),'smooth_quartz')
    for z in [4,9,14]:
        for x in (-4,0,4):
            P(x,6,z,'chain')
            P(x,5,z,'lantern[hanging=true]')
