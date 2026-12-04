/* Rigid presentation of measured planar capsule axes. Local Y is up, +X is forward.
   Illustrative transverse spacing is deliberately kept out of the sagittal data. */
"use strict";
window.ReGainLab = (() => {
  const sides = ["left", "right"];
  const halfHip = .115, forceScale = .0018;
  const scope = "Simulated planar model. Body shape and sideways spacing are illustrative. Support shown as a harness.";
  const cameras = {
    "Three-quarter": [0.85, 0.17, 3.25, 0.88],
    "Front": [Math.PI / 2, 0.12, 3.3, 0.86],
    "Side": [0, 0.12, 3.1, 0.86],
    "Feet close-up": [0.53, 0.34, 1.85, 0.35]
  };
  const lateral = name => name.startsWith("left") ? -halfHip : name.startsWith("right") ? halfHip : 0;
  const stateText = state => ({APPROVED:"APPROVED", DEGRADED_APPROVED:"DEGRADED · policy lost", STOP:"STOP"})[state] || "Awaiting decision";
  function element(tag, cls, label) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (label) node.textContent = label;
    return node;
  }

  function mount(host, fallback) {
    const T = window.THREE;
    const stage = element("div", "lab-stage"), canvas = element("canvas", "lab-canvas");
    canvas.setAttribute("aria-label", "Supported weight shift between parallel bars");
    canvas.setAttribute("role", "img");
    const note = element("div", "lab-scope", scope);
    const source = element("div", "lab-source");
    const toolbar = element("div", "lab-tools");
    const fallbackLabel = element("p", "lab-fallback", "Planar view · WebGL unavailable");
    const keepFallback = () => {
      host.dataset.mode = "planar";
      stage.hidden = toolbar.hidden = true;
      fallback.hidden = false;
      fallbackLabel.hidden = false;
      host.dispatchEvent(new Event("planarview"));
    };
    host.classList.add("regain-lab");
    stage.append(canvas,source);
    host.append(stage, note, toolbar, fallbackLabel);
    let gl;
    try { gl = canvas.getContext("webgl2", {antialias:false, alpha:false})
            || canvas.getContext("webgl", {antialias:false, alpha:false}); } catch { /* 2D below */ }
    let renderer;
    try { if (gl && T) renderer = new T.WebGLRenderer({canvas, context:gl}); } catch { /* 2D below */ }
    if (!renderer) { keepFallback(); return {update() {}, setPlaying() {}}; }
    host.dataset.mode = "3d";
    fallbackLabel.hidden = true;
    fallback.hidden = true;
    canvas.addEventListener("webglcontextlost", event => {event.preventDefault(); keepFallback();});
    // The 2D view stays available for the rest of the session after a lost context.
    renderer.setPixelRatio(Math.min(1.5, window.devicePixelRatio || 1));
    const scene = new T.Scene(), camera = new T.PerspectiveCamera(33, 1, .02, 30);
    Object.defineProperty(host,"renderCount",{get:()=>renderer.info.render.frame});
    scene.background = new T.Color(0xe4eae7);
    scene.fog = new T.FogExp2(0xe4eae7, .085);
    scene.add(new T.HemisphereLight(0xfffaf3, 0xb7c9c1, 1.75));
    const sun = new T.DirectionalLight(0xfff4e4, 2.25);
    sun.position.set(1.4, 4, -2.4);
    scene.add(sun);
    const fill = new T.DirectionalLight(0xcadfe6, .9);
    fill.position.set(-2, 1.8, 3);
    scene.add(fill);
    const shapes = {
      box:new T.BoxGeometry(), oval:new T.SphereGeometry(1, 18, 12),
      tube:new T.CylinderGeometry(1, 1, 1, 16), cone:new T.CylinderGeometry(.78, 1, 1, 18),
      ring:new T.TorusGeometry(1, .105, 8, 32)
    };
    const paints = new Map();
    function paint(color, metal = 0) {
      const key = color + "/" + metal;
      if (!paints.has(key)) paints.set(key, new T.MeshLambertMaterial({color}));
      return paints.get(key);
    }
    const room = new T.Group(); scene.add(room);
    function shape(group, type, xyz, scale, color, metal = 0) {
      const mesh = new T.Mesh(shapes[type], paint(color, metal));
      mesh.position.set(...xyz); mesh.scale.set(...scale); group.add(mesh);
      return mesh;
    }
    function rod(group, a, b, radius, color, metal = 0) {
      const start = new T.Vector3(...a), end = new T.Vector3(...b);
      const mesh = shape(group, "tube", [0,0,0], [radius, start.distanceTo(end), radius], color, metal);
      mesh.position.copy(start).lerp(end,.5);
      mesh.quaternion.setFromUnitVectors(new T.Vector3(0,1,0), end.sub(start).normalize());
      return mesh;
    }
    // A matte sprung floor, high clerestory glazing and a continuous wall handrail.
    shape(room,"box",[0,-.071,0],[18,.11,16],0xb9aa91);
    for (let z=-4;z<=4;z+=.65) shape(room,"box",[0,-.015,z],[15,.002,.004],0xa59883);
    for (let row=-6;row<7;row++) for (let plank=-2;plank<3;plank++) {
      shape(room,"box",[plank*2.7+(row%2)*1.35,-.014,row*.65+.225],[.004,.002,.646],0xb0a088);
    }
    shape(room,"box",[-3.5,1.48,0],[.12,3.05,12],0xe3e4da);
    shape(room,"box",[0,1.48,3.3],[12,3.05,.12],0xdbe3dc);
    shape(room,"box",[0,.42,3.225],[11,.85,.025],0xb6cac1);
    shape(room,"box",[0,.08,3.2],[11,.16,.05],0x73857f);
    for (const x of [-3,-1.5,0,1.5,3]) {
      shape(room,"box",[x,1.99,3.21],[1.4,1.1,.04],0xeff5ec);
      shape(room,"box",[x,1.99,3.18],[.026,1.12,.05],0xb1c3c0);
    }
    rod(room,[-3,.9,3.11],[4,.9,3.11],.032,0xad896b);
    // Rail supports sit outside the plates. Nothing on the mannequin grips them.
    const railStart=room.children.length;
    for (const z of [-.54,.54]) {
      for (const x of [-.9,.9]) {
        shape(room,"box",[x,.008,z],[.19,.025,.13],0x767f7c,.35);
        rod(room,[x,.02,z],[x,.91,z],.022,0xa1afa9,.65);
        shape(room,"tube",[x,.55,z],[.029,.066,.029],0x5f706b,.25);
      }
      rod(room,[-1.08,.91,z],[1.08,.91,z],.03,0xb29273,.19);
    }
    for (const x of [-1.36,1.36]) {
      rod(room,[x,0,.71],[x,2.25,.71],.031,0x8da09c,.58);
      rod(room,[x,2.25,.71],[x,2.25,0],.024,0x8da09c,.58);
      rod(room,[x,2.25,0],[x,.82,0],.014,0x879996,.55);
    }
    rod(room,[-1.36,2.25,.71],[1.36,2.25,.71],.026,0x8da09c,.58);
    // Project the fixed rails onto the floor once in world coordinates. This
    // texture is produced locally from those primitives and the key light.
    const shadowCanvas=document.createElement("canvas");
    shadowCanvas.width=shadowCanvas.height=512;
    const ctx=shadowCanvas.getContext("2d"), shadowSpan=5;
    const toPixel=n=>(.5+n/shadowSpan)*shadowCanvas.width;
    const project=p=>[toPixel(p.x-p.y*sun.position.x/sun.position.y),toPixel(p.z-p.y*sun.position.z/sun.position.y)];
    ctx.strokeStyle="#384737";ctx.fillStyle="#384737";ctx.lineCap="round";ctx.filter="blur(1.8px)";
    for(const mesh of room.children.slice(railStart)) {
      mesh.updateMatrix();
      const end=n=>project(new T.Vector3(0,n,0).applyMatrix4(mesh.matrix));
      const a=end(-.5),b=end(.5);
      if(mesh.geometry===shapes.tube) {
        ctx.lineWidth=Math.max(1,2*mesh.scale.x*512/shadowSpan);
        ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();
      } else {
        ctx.fillRect(a[0]-mesh.scale.x*256/shadowSpan,a[1]-mesh.scale.z*256/shadowSpan,
          mesh.scale.x*512/shadowSpan,mesh.scale.z*512/shadowSpan);
      }
    }
    const floorShade=new T.Mesh(new T.PlaneGeometry(shadowSpan,shadowSpan),new T.MeshBasicMaterial({
      map:new T.CanvasTexture(shadowCanvas),transparent:true,opacity:.21,depthWrite:false
    }));
    floorShade.rotation.x=-Math.PI/2;floorShade.position.y=-.011;
    scene.add(floorShade);
    const plates = {};
    for (const side of sides) {
      const plate = plates[side] = new T.Group(); scene.add(plate);
      shape(plate,"box",[0,-.006,0],[.59,.016,.217],0x596866,.46);
      shape(plate,"box",[0,.0002,0],[.573,.003,.202],0x45575a,.23);
      for (const x of [-.26,.26]) for (const z of [-.082,.082]) {
        shape(plate,"tube",[x,.002,z],[.004,.002,.004],0xaebbb7,.55);
      }
    }
    // Bake primitive transforms and colours once per rigid assembly. Each segment
    // then needs one draw call regardless of the number of parts attached to it.
    const bakedPaint=new T.MeshLambertMaterial({vertexColors:true});
    const fixedPaint=new T.MeshBasicMaterial({vertexColors:true});
    const keyDirection=sun.position.clone().normalize(), fillDirection=fill.position.clone().normalize();
    function batch(group, fixed=false) {
      const positions=[], normals=[], colors=[], indices=[];
      const point=new T.Vector3(), normal=new T.Matrix3();
      for (const mesh of [...group.children]) {
        const geometry=mesh.geometry, color=mesh.material.color, base=positions.length/3;
        mesh.updateMatrix();
        normal.getNormalMatrix(mesh.matrix);
        for (let i=0;i<geometry.attributes.position.count;i++) {
          point.fromBufferAttribute(geometry.attributes.position,i).applyMatrix4(mesh.matrix);
          positions.push(point.x,point.y,point.z);
          point.fromBufferAttribute(geometry.attributes.normal,i).applyNormalMatrix(normal);
          normals.push(point.x,point.y,point.z);
          const light=fixed ? .62+.22*point.y+.38*Math.max(0,point.dot(keyDirection))+.12*Math.max(0,point.dot(fillDirection)) : 1;
          colors.push(color.r*light,color.g*light,color.b*light);
        }
        for(const index of geometry.index.array) indices.push(base+index);
        group.remove(mesh);
      }
      const geometry = new T.BufferGeometry();
      geometry.setAttribute("position",new T.Float32BufferAttribute(positions,3));
      geometry.setAttribute("normal",new T.Float32BufferAttribute(normals,3));
      geometry.setAttribute("color",new T.Float32BufferAttribute(colors,3));
      geometry.setIndex(indices);
      group.add(new T.Mesh(geometry,fixed?fixedPaint:bakedPaint));
    }
    batch(room,true); Object.values(plates).forEach(plate=>batch(plate,true));
    const bones = {}, rings = {}, shadows = {}, arrow = {}, badges = {};
    const skin = 0xc1a491, top = 0x31695f, shorts = 0x354348, sock = 0xdde0d7;
    const body = new T.Group(); scene.add(body);
    function segment(p, prosthetic) {
      const g = new T.Group(); body.add(g);
      const foot = p.name.endsWith("_foot"), torso = p.name === "torso";
      const len = Math.hypot(p.x2-p.x1,p.z2-p.z1), end = foot ? [len,0,0] : [0,len,0];
      bones[p.name] = {g, end};
      if (torso) {
        // All decorative anatomy is a rigid child of this measured torso axis.
        shape(g,"oval",[.006,len*.18,0],[len*.182,len*.23,len*.25],shorts);
        shape(g,"oval",[0,len*.49,0],[len*.17,len*.41,len*.258],top);
        shape(g,"oval",[.008,len*.70,0],[len*.18,len*.25,len*.32],top);
        shape(g,"oval",[.012,len*.88,0],[.05,.075,.055],skin);
        shape(g,"oval",[.014,len*1.043,0],[len*.142,len*.198,len*.126],skin);
        shape(g,"oval",[.075,len*1.055,0],[.033,.028,.023],skin);
        shape(g,"oval",[.041,len*.998,0],[.058,.069,.066],skin);
        const cap=shape(g,"oval",[-.002,len*1.127,0],[len*.143,len*.12,len*.129],0x5c5148);
        cap.rotation.z=.16;
        for (const sign of [-1,1]) {
          shape(g,"oval",[.007,len*1.047,sign*.072],[.018,.027,.011],skin);
          shape(g,"oval",[.087,len*1.083,sign*.033],[.006,.003,.009],0x71645a);
          const shoulder=[0,len*.74,sign*len*.282], elbow=[-.014,len*.39,sign*len*.336];
          rod(g,shoulder,elbow,.043,skin);
          shape(g,"oval",shoulder,[.064,.079,.063],top);
          const hand=[.03,len*.075,sign*len*.345];
          rod(g,elbow,hand,.034,skin);
          shape(g,"oval",elbow,[.04,.043,.04],skin);
          shape(g,"oval",hand,[.034,.061,.026],skin);
          // Sewn harness webbing visually follows the shirt and waist.
          rod(g,[.10,len*.24,sign*.073],[.084,len*.74,sign*.096],.013,0x343f40);
        }
        shape(g,"oval",[.005,len*.235,0],[len*.21,len*.084,len*.282],0x354448);
        shape(g,"box",[len*.20,len*.24,0],[.014,.045,.058],0xb8c1bc,.6);
      } else if (p.name.endsWith("_thigh")) {
        shape(g,"oval",[0,len*.47,0],[len*.16,len*.54,len*.145],skin);
        shape(g,"oval",[0,len*.79,0],[len*.193,len*.36,len*.18],shorts);
        shape(g,"oval",[.009,len*.035,0],[.054,.055,.053],skin);
      } else if (foot) {
        const shell = prosthetic ? 0xedece1 : 0x526161;
        shape(g,"oval",[len*.5,-p.r*.23,0],[len*.77,p.r*.74,p.r*1.08],shell);
        shape(g,"oval",[len*.51,-p.r*.72,0],[len*.74,p.r*.25,p.r*1.08],0x334445);
        if (!prosthetic) shape(g,"oval",[len*.27,p.r*.45,0],[.053,.043,.045],sock);
      } else if (prosthetic) {
        shape(g,"tube",[0,len*.33,0],[.018,len*.57,.018],0x263438,.26);
        shape(g,"tube",[0,len*.18,0],[.023,.038,.023],0xa4b1b0,.7);
        shape(g,"cone",[0,len*.73,0],[len*.115,len*.43,len*.12],0xcbd5d0,.22).rotation.z=Math.PI;
        shape(g,"oval",[0,len*.925,0],[len*.12,len*.072,len*.12],0x576968);
        shape(g,"tube",[0,len*.51,0],[.026,.045,.026],0x93a5a1,.6);
      } else {
        shape(g,"oval",[0,len*.50,0],[len*.108,len*.51,len*.103],skin);
        shape(g,"oval",[0,len*.14,0],[.042,len*.175,.04],sock);
      }
      batch(g);
    }
    const labelLayer = element("div","lab-labels");
    stage.append(labelLayer);
    const supportTag = element("span","lab-tag lab-support");
    labelLayer.append(supportTag);
    for (const side of sides) {
      const c = side === "left" ? 0x006451 : 0x814a20;
      const vector = arrow[side] = new T.ArrowHelper(new T.Vector3(0,1,0),new T.Vector3(),1,c);
      // Keep the engineering vector visible when its ray passes through the foot shell.
      for (const part of [vector.line,vector.cone]) {
        part.material.depthTest=false; part.material.depthWrite=false; part.renderOrder=2;
      }
      scene.add(vector);
      const ring = rings[side] = shape(scene,"ring",[0,0,0],[.074,.074,.074],0x116b59);
      ring.material = ring.material.clone();
      badges[side] = element("span","lab-tag lab-"+side);
      labelLayer.append(badges[side]);
      // Soft translucent contact shadow attached to the measured foot's projection.
      const shadow = shadows[side] = new T.Group(); scene.add(shadow);
      for (const [scale,opacity] of [[1,.055],[.77,.07],[.52,.09]]) {
        const mesh = new T.Mesh(shapes.oval,new T.MeshBasicMaterial({color:0x182924,transparent:true,opacity,depthWrite:false}));
        mesh.scale.set(.22*scale,.0005,.078*scale); shadow.add(mesh);
      }
    }
    const tether = new T.Line(new T.BufferGeometry().setAttribute("position",new T.BufferAttribute(new Float32Array(17*3),3)),
      new T.LineBasicMaterial({color:0x293c39}));
    tether.frustumCulled=false; scene.add(tether);
    let frame=null, playing=false, moving=false, cinematic=false, enabled=true, invalid=true;
    let azimuth, elevation, distance, targetY, drag, anchorX=0, plateKey, buildKey;
    const presetSelect = element("select","lab-camera");
    for (const key of Object.keys(cameras)) presetSelect.add(new Option(key,key));
    const cameraLabel = element("label","", "Camera "); cameraLabel.append(presetSelect); toolbar.append(cameraLabel);
    function check(label, checked, change) {
      const wrap=element("label",""), input=element("input","");
      input.type="checkbox"; input.checked=checked; input.addEventListener("change",()=>change(input.checked));
      wrap.append(input,document.createTextNode(" "+label)); toolbar.append(wrap);
    }
    check("Engineering overlay",true,value=>{enabled=value; present();});
    check("Cinematic",false,value=>{cinematic=value; schedule();});
    const strip=element("div","lab-strip"), progress=element("i","lab-progress"), marker=element("i","lab-marker");
    strip.append(progress,marker); stage.append(strip);
    function chooseCamera() {
      [azimuth,elevation,distance,targetY] = cameras[presetSelect.value];
      schedule();
    }
    presetSelect.addEventListener("change", chooseCamera);
    canvas.tabIndex=0;
    canvas.setAttribute("aria-description","Drag or use the arrow keys to orbit. Camera presets are available below.");
    function orbit(dx,dy) { azimuth+=dx; elevation=Math.max(.04,Math.min(.9,elevation+dy)); schedule(); }
    canvas.addEventListener("keydown", e=>{
      const steps={ArrowLeft:[-.12,0], ArrowRight:[.12,0], ArrowUp:[0,.06], ArrowDown:[0,-.06]};
      if (steps[e.key]) { e.preventDefault(); orbit(...steps[e.key]); }
    });
    canvas.addEventListener("pointerdown",e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId);});
    canvas.addEventListener("pointermove",e=>{if(drag){orbit((drag[0]-e.clientX)*.007,(e.clientY-drag[1])*.005);drag=[e.clientX,e.clientY];}});
    canvas.addEventListener("lostpointercapture",()=>{drag=null;});
    const projected = new T.Vector3();
    function place(tag,point) {
      projected.copy(point).project(camera);
      tag.style.left = (50+projected.x*50)+"%"; tag.style.top=(50-projected.y*50)+"%";
    }
    let waistAt=new T.Vector3(), stamp=0;
    function draw(now) {
      moving=false;
      const w=stage.clientWidth,h=stage.clientHeight;
      if (!w || !h || host.dataset.mode!=="3d") return;
      if (cinematic && playing && stamp) azimuth += Math.min(.1,(now-stamp)/1000)*.14;
      stamp=now;
      if (invalid || canvas.clientWidth!==w || canvas.clientHeight!==h) {
        renderer.setSize(w,h,false); camera.aspect=w/h; camera.updateProjectionMatrix(); invalid=false;
      }
      const framing = distance * Math.max(1, .91/camera.aspect);
      camera.position.set(anchorX+Math.sin(azimuth)*Math.cos(elevation)*framing,targetY+Math.sin(elevation)*framing,-Math.cos(azimuth)*Math.cos(elevation)*framing);
      camera.lookAt(anchorX,targetY,0); camera.updateMatrixWorld();
      if(frame && enabled) {
        place(supportTag,waistAt);
      }
      renderer.render(scene,camera);
      if (playing && cinematic) schedule();
    }
    function schedule() {
      if (!moving) { moving=true; requestAnimationFrame(draw); }
    }
    function present() {
      labelLayer.hidden=strip.hidden=!enabled;
      for (const side of sides) {
        arrow[side].visible=Boolean(enabled && frame?.contacts?.[side]?.point && arrow[side].userData.newtons);
        rings[side].visible=Boolean(enabled && frame && (side==="left" || frame.two));
      }
      schedule();
    }
    function update(f) {
      if (host.dataset.mode!=="3d") return;
      frame=f?.pose?.length ? f : null;
      body.visible=tether.visible=!!frame;
      if (!frame) {
        stage.hidden=true; toolbar.hidden=true; fallback.hidden=false; return;
      }
      stage.hidden=toolbar.hidden=false; fallback.hidden=true;
      source.textContent=frame.source+(frame.seq == null ? "" : " · Cycle "+frame.seq);
      const key = String(frame.two);
      if (buildKey!==key) {
        body.traverse(mesh=>{if(mesh.isMesh) mesh.geometry.dispose();});
        body.clear();
        for (const p of frame.pose) segment(p,p.name.startsWith("left") || frame.two);
        buildKey=key;
      }
      const geo = {};
      for (const p of frame.pose) {
        geo[p.name]=p;
        const {g}=bones[p.name], foot=p.name.endsWith("_foot");
        g.position.set(p.x1,p.z1,lateral(p.name));
        const angle=Math.atan2(p.z2-p.z1,p.x2-p.x1);
        g.rotation.z=angle-(foot?0:Math.PI/2);
        g.updateMatrixWorld(true);
      }
      if (plateKey!==frame.session) {
        // A plate stays fixed to the floor throughout a run, including while scrubbing.
        const initial=frame.initialPose || frame.pose;
        for (const side of sides) {
          const foot=initial.find(p=>p.name===side+"_foot");
          plates[side].position.set((foot.x1+foot.x2)/2,0,lateral(side));
        }
        anchorX=(plates.left.position.x+plates.right.position.x)/2;
        plateKey=frame.session;
      }
      for (const side of sides) {
        const shin=geo[side+"_leg"], foot=geo[side+"_foot"];
        const z=lateral(side), state=frame.states?.[side], v=arrow[side], contact=frame.contacts?.[side];
        const magnitude=contact ? Math.hypot(...contact.force) : null;
        v.userData.newtons=magnitude;
        if (contact?.point && magnitude>0) {
          v.position.set(contact.point[0],contact.point[1],z);
          const [x,y,up]=contact.force, length=magnitude*forceScale;
          // ArrowHelper snaps near-vertical vectors to its Y axis. Preserve shear.
          v.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),new T.Vector3(x,up,-y).normalize());
          v.setLength(length,Math.min(.068,length*.25),Math.min(.038,length*.17));
        }
        const ring=rings[side];
        ring.position.set(shin.x1,shin.z1,z);
        ring.material.color.setHex(state==="STOP"?0x8b2f30:state==="DEGRADED_APPROVED"?0xba651d:state==="APPROVED"?0x096e5c:0x657575);
        const tag=badges[side];
        tag.textContent=side+" · "+(magnitude==null?"—":magnitude.toFixed(1)+" N");
        if(side==="left"||frame.two) tag.textContent+=" · "+stateText(state);
        tag.dataset.state=state || "";
        shadows[side].position.set((foot.x1+foot.x2)/2,.0023,z);
      }
      const waist=bones.torso.g.localToWorld(new T.Vector3(0,bones.torso.end[1]*.23,0));
      const force=frame.support, tension=Number.isFinite(force), endX=force<0?-1.36:1.36;
      tether.visible=tension;
      if(tension) {
        const attr=tether.geometry.attributes.position, slack=.12/(1+Math.abs(force)*.35);
        for(let i=0;i<attr.count;i++) {
          const t=i/(attr.count-1);
          attr.setXYZ(i,waist.x+(endX-waist.x)*t,waist.y-slack*4*t*(1-t),waist.z);
        }
        attr.needsUpdate=true;
      }
      waistAt.set(waist.x+(endX-waist.x)*.45,waist.y+.02,waist.z);
      supportTag.textContent=tension ? "Harness · "+(force>0?"+":"")+force.toFixed(1)+" N" : "Harness · awaiting support";
      const first=frame.first, span=frame.last-first;
      strip.hidden=!enabled || !(span>0);
      progress.style.width=(span>0?100*(frame.seq-first)/span:0)+"%";
      marker.hidden=!Number.isFinite(frame.fault);
      if (!marker.hidden && span>0) marker.style.left=(100*(frame.fault-first)/span)+"%";
      strip.setAttribute("role","img");
      strip.setAttribute("aria-label","Cycle "+frame.seq+(marker.hidden?"":", fault at cycle "+frame.fault));
      present(); strip.hidden=!enabled || !(span>0);
    }
    // Read back the actual Three.js transforms and arrow meshes for T32.
    function readback() {
      const endpoints={};
      for (const [name,{g,end}] of Object.entries(bones)) {
        endpoints[name]=[new T.Vector3(), new T.Vector3(...end)].map(p=>{g.localToWorld(p);return [p.x,p.y];});
      }
      const forces={};
      for (const [side,v] of Object.entries(arrow)) {
        if (!v.userData.newtons) {forces[side]={point:null, force:[0,0,0]};continue;}
        const tip=new T.Vector3(0,0,0); v.cone.localToWorld(tip);
        tip.sub(v.position).divideScalar(forceScale);
        forces[side]={point:[v.position.x,v.position.y],force:[tip.x,-tip.z,tip.y]};
      }
      return {endpoints,forces};
    }
    host.readSceneGeometry=readback;
    chooseCamera();
    new ResizeObserver(()=>{invalid=true;schedule();}).observe(stage);
    return {update, setPlaying(value) {playing=value;stamp=0;if(value) schedule();}};
  }
  return {mount};
})();
