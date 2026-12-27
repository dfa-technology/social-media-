import bpy,math,random,sys
from mathutils import Matrix,Vector
out,mode,W,H,spp=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5])
random.seed(4)
BG=(.235,.400,.095);K0=float(sys.argv[7]) if len(sys.argv)>7 else .65
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; D=bpy.data
def mat(name,build):
    m=D.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();o=n.new('ShaderNodeOutputMaterial');build(n,m.node_tree.links,o);return m
def glassb(ior,col=(1,1,1,1),vol=None):
    def f(n,l,o):
        g=n.new('ShaderNodeBsdfGlass');g.inputs['Roughness'].default_value=0;g.inputs['IOR'].default_value=ior;g.inputs['Color'].default_value=col
        l.new(g.outputs[0],o.inputs['Surface'])
        if vol:
            a=n.new('ShaderNodeVolumeAbsorption');a.inputs['Color'].default_value=vol[0];a.inputs['Density'].default_value=vol[1]
            e=n.new('ShaderNodeEmission');e.inputs['Color'].default_value=(1,.60,.16,1);e.inputs['Strength'].default_value=vol[2]
            s=n.new('ShaderNodeAddShader');l.new(a.outputs[0],s.inputs[0]);l.new(e.outputs[0],s.inputs[1]);l.new(s.outputs[0],o.inputs['Volume'])
    return f
def emit(c,s):
    def f(n,l,o):
        e=n.new('ShaderNodeEmission');e.inputs['Color'].default_value=(*c,1);e.inputs['Strength'].default_value=s;l.new(e.outputs[0],o.inputs['Surface'])
    return f
def metal(n,l,o):
    p=n.new('ShaderNodeBsdfPrincipled');p.inputs['Base Color'].default_value=(.85,.58,.24,1);p.inputs['Metallic'].default_value=1;p.inputs['Roughness'].default_value=.28
    p.inputs['Emission Color'].default_value=(1,.88,.50,1);p.inputs['Emission Strength'].default_value=1.5;l.new(p.outputs[0],o.inputs['Surface'])
GLASS=mat('glas',glassb(1.5));SEKT=mat('sekt',glassb(1.34,vol=((1,.74,.26,1),1.0,.04)));BUB=mat('perle',glassb(.76));GOLD=mat('gold',metal)
def mesh(name,v,f,m,smooth=True):
    me=D.meshes.new(name);me.from_pydata(v,[],f);me.update();me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(f))
    ob=D.objects.new(name,me);sc.collection.objects.link(ob);return ob
def catmull(p,k=14):
    r=[];q=[p[0]]+p+[p[-1]]
    for i in range(1,len(q)-2):
        a,b,c,d=q[i-1:i+3]
        for j in range(k):
            t=j/k;r.append(tuple(.5*(2*b[x]+(c[x]-a[x])*t+(2*a[x]-5*b[x]+4*c[x]-d[x])*t*t+(3*b[x]-a[x]-3*c[x]+d[x])*t**3) for x in(0,1)))
    return r+[p[-1]]
N=128
outer=catmull([(.0,0),(.36,.0),(.375,.012),(.2,.05),(.06,.12),(.032,.3),(.028,.6),(.034,.88),(.09,1.0),(.2,1.2),(.285,1.5),(.31,1.8),(.29,2.1),(.262,2.36)])
inner=catmull([(.0,1.0),(.045,1.03),(.12,1.12),(.19,1.23),(.271,1.5),(.297,1.8),(.278,2.1),(.252,2.36)])
prof=outer+[(.257,2.366)]+inner[::-1]
def lathe(p):
    v=[];f=[]
    for r,z in p:
        for i in range(N): a=2*math.pi*i/N;v.append((max(r,1e-5)*math.cos(a),max(r,1e-5)*math.sin(a),z))
    for j in range(len(p)-1):
        for i in range(N): k=(i+1)%N;f.append((j*N+i,j*N+k,(j+1)*N+k,(j+1)*N+i))
    return v,f
def rin(z):
    for (r0,z0),(r1,z1) in zip(inner,inner[1:]):
        if z0<=z<=z1 and z1>z0: return r0+(r1-r0)*(z-z0)/(z1-z0)
    return inner[-1][0]
bs=[]
bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,radius=1);b0=bpy.context.object;b0.data.materials.append(BUB);b0.data.polygons.foreach_set('use_smooth',[True]*len(b0.data.polygons));bme=b0.data;D.objects.remove(b0)
def flute(sgn,tilt,level):
    # Kontaktpunkt der Kelche liegt bei x=0, z=0
    a=sgn*tilt
    R=Matrix.Rotation(a,4,'Y')
    best=max((R@Vector((sgn*r,0,z))).x*sgn for r,z in outer); 
    cz=[(R@Vector((sgn*r,0,z))) for r,z in outer]; c=max(cz,key=lambda p:p.x*sgn)
    M=Matrix.Translation(Vector((-c.x-sgn*.001,0,-c.z)))@R
    g=mesh('glas',*lathe(prof),GLASS);g.matrix_world=M
    lv=[];lf=[];K=70;tops=[]
    s,co=math.sin(a),math.cos(a)
    for i in range(N):
        th=2*math.pi*i/N;lo,hi=1.1,2.36
        for _ in range(40):
            z=(lo+hi)/2
            if M.to_translation().z+z*co-rin(z)*math.cos(th)*s<level: lo=z
            else: hi=z
        tops.append(z)
    for j in range(K+1):
        for i in range(N):
            z=1.0005+(tops[i]-1.0005)*(j/K)**1.3;r=max(rin(z)+.003,1e-4);t=2*math.pi*i/N;lv.append((r*math.cos(t),r*math.sin(t),z))
    for j in range(K):
        for i in range(N): k=(i+1)%N;lf.append((j*N+i,j*N+k,(j+1)*N+k,(j+1)*N+i))
    e=len(lv);cc=Vector((0,0,0))
    for i in range(N): cc+=Vector(lv[K*N+i])/N
    lv.append(tuple(cc))
    for i in range(N): lf.append((K*N+i,K*N+(i+1)%N,e))
    lq=mesh('sekt',lv,lf,SEKT);lq.matrix_world=M
    me=lq.data
    for p in list(me.polygons)[-N:]: p.use_smooth=False
    Mi=M.inverted()
    def bub(w,r):
        o=D.objects.new('p',bme);o.location=w;o.scale=(r,)*3;sc.collection.objects.link(o)
    # aufsteigende Perlenketten (weltsenkrecht)
    for _ in range(26):
        z=random.uniform(1.04,1.5);r=rin(z)*random.uniform(.1,.9);t=random.uniform(0,6.28)
        w=M@Vector((r*math.cos(t),r*math.sin(t),z));gap=random.uniform(.03,.07);rr=random.uniform(.0035,.006)
        while w.z<level-.02:
            l=Mi@w
            if math.hypot(l.x,l.y)>rin(l.z)-.012: break
            if random.random()<.8: bub(w+Vector((random.gauss(0,.004),random.gauss(0,.004),0)),rr)
            w=w+Vector((0,0,gap));gap*=1.07;rr*=1.05
    for _ in range(190):  # Perlenkranz an der Oberflaeche
        t=random.uniform(0,6.28);i=int(t/6.283*N)%N;p=Vector(lv[K*N+i]);k=1-random.expovariate(16);p=cc+(p-cc)*min(max(k,.1),.965)
        r=random.uniform(.005,.012);w=M@p;w.z=level-r*.9;bub(w,r)
T=math.radians(17)
flute(1,T,-.10);flute(-1,T,-.10)
# Zifferblatt
cy=1.3;cxz=(-1.55);k=(9.5+cy)/9.5;R0=2.42*k*.98
F=D.fonts.load(sys.argv[6])
def box(x,z,ang,w,h):
    bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.scale=(w,.03,h);o.rotation_euler=(0,ang,0);o.location=(x,cy,z);o.data.materials.append(GOLD)
for i in range(60):
    a=math.radians(i*6);big=i%5==0;h=.24 if big else .11;r=R0-h/2
    box(r*math.sin(a),cxz*k+r*math.cos(a),a,.02 if big else .009,h)
for i,s in enumerate(['XII','I','II','III','IV','V','VI','VII','VIII','IX','X','XI']):
    a=math.radians(i*30);cu=D.curves.new(s,'FONT');cu.body=s;cu.font=F;cu.size=.46;cu.extrude=.012;cu.align_x='CENTER';cu.align_y='CENTER';cu.materials.append(GOLD)
    o=D.objects.new(s,cu);r=R0-.5;o.location=(r*math.sin(a),cy,cxz*k+r*math.cos(a));o.rotation_euler=(math.pi/2,a,0);sc.collection.objects.link(o)
# Hintergrund: gruener Verlauf
def back(n,l,o):
    tc=n.new('ShaderNodeTexCoord');mp=n.new('ShaderNodeMapping');mp.inputs['Location'].default_value=(0,.9,0);mp.inputs['Scale'].default_value=(.075,.115,1)
    g=n.new('ShaderNodeTexGradient');g.gradient_type='SPHERICAL';r=n.new('ShaderNodeValToRGB');e=n.new('ShaderNodeEmission')
    r.color_ramp.elements[0].color=(*[v*K0 for v in BG],1);r.color_ramp.elements[1].color=(*[v*K0*1.5 for v in BG],1);r.color_ramp.elements[1].position=1;x=r.color_ramp.elements.new(.45);x.color=(*[v*K0*1.08 for v in BG],1)
    l.new(tc.outputs['Object'],mp.inputs[0]);l.new(mp.outputs[0],g.inputs[0]);l.new(g.outputs[1],r.inputs[0]);l.new(r.outputs[0],e.inputs[0]);l.new(e.outputs[0],o.inputs[0])
bpy.ops.mesh.primitive_plane_add(size=60,location=(0,18,0),rotation=(math.pi/2,0,0));bpy.context.object.data.materials.append(mat('bg',back))
# Lichterkette / Bokeh
EM=[mat(f'e{i}',emit(c,s)) for i,(c,s) in enumerate([((1,.84,.5),5),((1,.88,.6),4),((1,.78,.4),4),((.85,1,.5),2)])]
for i in range(34):
    x=random.uniform(-8.5,8.5);z=random.gauss(-2.5,.6);y=random.uniform(8,16)
    if abs(x)<9: 
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=random.uniform(.03,.055),location=(x,y,z));bpy.context.object.data.materials.append(random.choice(EM))
# Softboxen
def area(loc,size,sy,p,c,tgt=(0,0,-.3)):
    L=D.lights.new('a','AREA');L.shape='RECTANGLE';L.size=size;L.size_y=sy;L.energy=p;L.color=c;o=D.objects.new('a',L);o.location=loc;o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(o);o.visible_camera=False
area((-4.2,.8,.8),.8,4.5,260,(1,.95,.86));area((4.2,.8,.8),.8,4.5,260,(1,.95,.86))
area((-2.6,-5,2.2),.5,2.5,45,(1,1,1));area((0,1.5,4.5),3,1.2,160,(1,.86,.62));area((0,3.2,-3.2),3.2,1.6,60,(1,.88,.66))
def card(n,l,o):
    tc=n.new('ShaderNodeTexCoord');mp=n.new('ShaderNodeMapping');mp.inputs['Location'].default_value=(-1,-1,0);mp.inputs['Scale'].default_value=(2,2,1)
    g=n.new('ShaderNodeTexGradient');g.gradient_type='SPHERICAL';r=n.new('ShaderNodeValToRGB');e=n.new('ShaderNodeEmission');e.inputs[1].default_value=1.3
    r.color_ramp.elements[0].color=(.045,.035,.008,1);r.color_ramp.elements[1].color=(1,.72,.20,1);r.color_ramp.elements[1].position=.62
    l.new(tc.outputs['Generated'],mp.inputs[0]);l.new(mp.outputs[0],g.inputs[0]);l.new(g.outputs[1],r.inputs[0]);l.new(r.outputs[0],e.inputs[0]);l.new(e.outputs[0],o.inputs[0])
CARD=mat('card',card)
for sx in(-1,1):
    bpy.ops.mesh.primitive_plane_add(size=1,location=(sx*.42,1.1,-.98),rotation=(math.pi/2,0,0));o=bpy.context.object;o.scale=(1.25,1.55,1);o.data.materials.append(CARD)
    o.visible_camera=False;o.visible_glossy=False;o.visible_diffuse=False;o.visible_shadow=False
w=D.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.012,.02,.008,1)
# Kamera
ca=D.cameras.new('c');co=D.objects.new('c',ca);sc.collection.objects.link(co);sc.camera=co
vh,zc=(2.55,-.30) if mode=='breit' else (3.0,-.42)
co.location=(0,-9.5,zc+.55);co.rotation_euler=(Vector((0,0,zc))-co.location).to_track_quat('-Z','Y').to_euler()
ca.sensor_fit='VERTICAL';ca.sensor_height=24;ca.lens=24*9.5/vh
ca.dof.use_dof=True;ca.dof.focus_distance=9.45;ca.dof.aperture_fstop=ca.lens/1000/.34
r=sc.render;r.engine='CYCLES';r.resolution_x=W;r.resolution_y=H;r.filepath=out;r.image_settings.file_format='PNG';r.image_settings.color_depth='16'
c=sc.cycles;c.samples=spp;c.use_adaptive_sampling=True;c.adaptive_threshold=.012;c.use_denoising=True;c.max_bounces=24;c.transmission_bounces=24;c.glossy_bounces=8;c.volume_bounces=0;c.sample_clamp_indirect=6;c.caustics_refractive=True
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - High Contrast';sc.view_settings.exposure=.6
bpy.ops.render.render(write_still=True)
