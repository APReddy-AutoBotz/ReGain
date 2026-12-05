/* Rigid presentation of measured planar capsule axes. Local Y is up, +X is forward.
   Illustrative transverse spacing is deliberately kept out of the sagittal data. */
import * as THREE from "./vendor/three.module.js";
export const ReGainLab = (() => {
  const sides = ["left", "right"];
  const halfHip = .115, forceScale = .0018;
  const scopeDetails = "Body shape and sideways spacing are illustrative. Support shown as a harness.";
  const cameras = {
    "Three-quarter": [Math.PI/4, .18, 3.52, .79],
    "Front": [Math.PI / 2, 0.12, 3.3, 0.86],
    "Side": [0, 0, 3.4, .79],
    "Feet close-up": [1.32, .30, 1.65, .295]
  };
  const lateral = name => name.startsWith("left") ? -halfHip : name.startsWith("right") ? halfHip : 0;
  const stateColors={APPROVED:0xe1e4e6, DEGRADED_APPROVED:0xdb920d, STOP:0xc42d36};
  const stateWords={APPROVED:"Approved", DEGRADED_APPROVED:"Degraded", STOP:"Stopped"};
  const neutral=0x7c8488;
  function element(tag, cls, label) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (label) node.textContent = label;
    return node;
  }

  function mount(host, fallback) {
    const T = THREE;
    const stage = element("div", "lab-stage"), canvas = element("canvas", "lab-canvas");
    canvas.setAttribute("aria-label", "Supported weight shift between parallel bars");
    canvas.setAttribute("role", "img");
    const note = element("div", "lab-scope");
    function scopeFor(model) {
      const weight = Number.isFinite(model?.mass_kg) && Number.isFinite(model?.weight_n)
        ? ", "+model.mass_kg.toFixed(1)+" kg ("+Math.round(model.weight_n)+" N)" : "";
      const label="Simulated planar model"+weight+". "+scopeDetails;
      if (note.textContent!==label) note.textContent=label;
    }
    scopeFor(null);
    const meta=element("div","lab-meta");
    const source = element("div", "lab-source");
    const toolbar = element("div", "lab-tools");
    const fallbackLabel = element("p", "lab-fallback", "Planar view · WebGL unavailable");
    const keepFallback = () => {
      host.dataset.mode = "planar";
      stage.hidden = toolbar.hidden = meta.hidden = true;
      fallback.hidden = false;
      fallbackLabel.hidden = false;
      host.dispatchEvent(new Event("planarview"));
    };
    host.classList.add("regain-lab");
    meta.append(source); stage.append(canvas);
    host.append(meta, stage, note, toolbar, fallbackLabel);
    let gl;
    // The opaque model has smooth vertex normals. Single-sample rendering also
    // keeps the software WebGL path usable on machines without a discrete GPU.
    try { gl = canvas.getContext("webgl2", {antialias:false, alpha:false})
            || canvas.getContext("webgl", {antialias:false, alpha:false}); } catch { /* 2D below */ }
    let renderer;
    try { if (gl && T) renderer = new T.WebGLRenderer({canvas, context:gl}); } catch { /* 2D below */ }
    if (!renderer) { keepFallback(); return {update(f) {scopeFor(f?.model);}, setPlaying() {}}; }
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
    scene.add(new T.HemisphereLight(0xf7fbff, 0xc1cbd1, 1.85));
    const sun = new T.DirectionalLight(0xfffbf5, 2.15);
    sun.position.set(1.4, 4, -2.4);
    scene.add(sun);
    const fill = new T.DirectionalLight(0xcadfe6, .9);
    fill.position.set(-2, 1.8, 3);
    scene.add(fill);
    const shapes = {
      box:new T.BoxGeometry(), oval:new T.SphereGeometry(1, 18, 12),
      tube:new T.CylinderGeometry(1, 1, 1, 16), cone:new T.CylinderGeometry(.78, 1, 1, 18),
      ring:new T.TorusGeometry(1, .16, 8, 32)
    };
    const paints = new Map();
    function paint(color, metal = 0) {
      const key = color + "/" + metal;
      if (!paints.has(key)) paints.set(key, new T.MeshLambertMaterial({color}));
      return paints.get(key);
    }
    const room = new T.Group(), rails = new T.Group(), gantry = new T.Group();
    scene.add(room,rails,gantry);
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
    shape(room,"box",[-3.5,1.65,0],[.12,3.35,14],0xe4e7e6);
    shape(room,"box",[0,1.65,4.0],[14,3.35,.12],0xe0e5e5);
    for (const z of [-.73,.73]) {
      for (const x of [-.67,.28]) {
        shape(rails,"box",[x,.008,z],[.15,.022,.11],0x899694);
        rod(rails,[x,.02,z],[x,.91,z],.018,0x99a7a8);
      }
      rod(rails,[-.79,.91,z],[.40,.91,z],.025,0x9d856e);
    }
    // The overhead track sits on one portal behind the plates. Its travelling
    // attachment makes the direction of the horizontal waist tether visible.
    const rearX=-1.08, frontX=.96, trackY=1.90;
    for (const z of [-.79,.79]) {
      rod(gantry,[rearX,0,z],[rearX,trackY,z],.026,0x87999c);
      shape(gantry,"box",[rearX,.012,z],[.33,.025,.14],0x839294);
    }
    rod(gantry,[rearX,trackY,-.79],[rearX,trackY,.79],.025,0x87999c);
    rod(gantry,[rearX,trackY,0],[frontX,trackY,0],.019,0x87999c);
    // Project the fixed rails onto the floor once in world coordinates. This
    // texture is produced locally from those primitives and the key light.
    const shadowCanvas=document.createElement("canvas");
    shadowCanvas.width=shadowCanvas.height=512;
    const ctx=shadowCanvas.getContext("2d"), shadowSpan=5;
    ctx.fillStyle="#c4c3ba"; ctx.fillRect(0,0,512,512); ctx.globalAlpha=.17;
    const toPixel=n=>(.5+n/shadowSpan)*shadowCanvas.width;
    const project=p=>[toPixel(p.x-p.y*sun.position.x/sun.position.y),toPixel(p.z-p.y*sun.position.z/sun.position.y)];
    ctx.strokeStyle="#384737";ctx.fillStyle="#384737";ctx.lineCap="round";ctx.filter="blur(1.8px)";
    for(const mesh of [...rails.children,...gantry.children]) {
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
    const floorMap=new T.CanvasTexture(shadowCanvas);
    floorMap.colorSpace=T.SRGBColorSpace;
    // Clamp the outer texels across the rest of the floor. A single opaque
    // surface carries both the plain finish and the fixed equipment shadows.
    floorMap.repeat.set(18/shadowSpan,16/shadowSpan);
    floorMap.offset.set((1-floorMap.repeat.x)/2,(1-floorMap.repeat.y)/2);
    const floorShade=new T.Mesh(new T.PlaneGeometry(18,16),new T.MeshBasicMaterial({map:floorMap}));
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
    batch(room,true); batch(rails,true); batch(gantry,true); Object.values(plates).forEach(plate=>batch(plate,true));
    const bones = {}, rings = {}, shadows = {}, arrow = {}, footTags = {};
    const mannequin = 0x94a7ae, top = 0x577880, shorts = 0x455361, sock = 0xb7c3c6;
    const body = new T.Group(); scene.add(body);
    function segment(p, prosthetic, kneeUnit) {
      const g = new T.Group(); body.add(g);
      const foot = p.name.endsWith("_foot"), torso = p.name === "torso";
      const len = Math.hypot(p.x2-p.x1,p.z2-p.z1), end = foot ? [len,0,0] : [0,len,0];
      bones[p.name] = {g, end};
      if (torso) {
        shape(g,"oval",[0,len*.17,0],[len*.169,len*.23,len*.246],shorts);
        shape(g,"oval",[0,len*.48,0],[len*.165,len*.38,len*.27],top);
        shape(g,"oval",[0,len*.65,0],[len*.155,len*.20,len*.295],top);
        shape(g,"tube",[0,len*.825,0],[.041,.080,.043],mannequin);
        shape(g,"oval",[.008,len*1.025,0],[len*.143,len*.195,len*.135],mannequin);
        for (const sign of [-1,1]) {
          const shoulder=[0,len*.72,sign*len*.237], sleeve=[0,len*.57,sign*len*.285];
          const elbow=[-.014,len*.39,sign*len*.308], hand=[.024,len*.095,sign*len*.32];
          rod(g,shoulder,sleeve,.045,top);
          shape(g,"oval",shoulder,[.044,.043,.044],top);
          rod(g,sleeve,elbow,.035,mannequin);
          shape(g,"oval",elbow,[.035,.037,.034],mannequin);
          rod(g,elbow,hand,.030,mannequin);
          shape(g,"oval",hand,[.032,.050,.024],mannequin);
          // Sewn harness webbing visually follows the shirt and waist.
          rod(g,[.10,len*.24,sign*.073],[.084,len*.74,sign*.096],.013,0x343f40);
        }
        shape(g,"oval",[.005,len*.235,0],[len*.21,len*.084,len*.282],0x354448);
        shape(g,"box",[len*.20,len*.24,0],[.014,.045,.058],0xb8c1bc,.6);
      } else if (kneeUnit && p.name === "left_thigh") {
        shape(g,"oval",[0,len*.79,0],[len*.193,len*.36,len*.18],shorts);
        shape(g,"cone",[0,len*.43,0],[.072,len*.56,.068],0xe0e7e4).rotation.z=Math.PI;
        shape(g,"tube",[0,len*.68,0],[.074,.018,.069],0x394f50);
        shape(g,"box",[0,len*.12,0],[.068,len*.19,.070],0x43565a);
        shape(g,"tube",[0,0,0],[.043,.106,.043],0x37484e).rotation.x=Math.PI/2;
        shape(g,"tube",[0,0,-.055],[.022,.009,.022],0xc1c9c4).rotation.x=Math.PI/2;
      } else if (kneeUnit && p.name === "left_leg") {
        shape(g,"box",[0,len*.91,0],[.054,len*.16,.061],0x607479);
        shape(g,"tube",[0,len*.47,0],[.017,len*.78,.017],0x45575c);
        for (const y of [.12,.79]) shape(g,"tube",[0,len*y,0],[.024,.032,.024],0xb9c8c5);
        shape(g,"oval",[0,len*.04,0],[.029,.034,.028],0x3b5051);
      } else if (p.name.endsWith("_thigh")) {
        shape(g,"oval",[0,len*.47,0],[len*.16,len*.54,len*.145],mannequin);
        shape(g,"oval",[0,len*.79,0],[len*.193,len*.36,len*.18],shorts);
        shape(g,"oval",[.009,len*.035,0],[.054,.055,.053],mannequin);
      } else if (foot) {
        const shell = prosthetic ? 0xe7eaeb : 0x526161;
        shape(g,"oval",[len*.5,-p.r*.23,0],[len*.77,p.r*.74,p.r*1.08],shell);
        shape(g,"oval",[len*.51,-p.r*.72,0],[len*.74,p.r*.25,p.r*1.08],0x334445);
        if (!prosthetic) shape(g,"oval",[len*.27,p.r*.45,0],[.053,.043,.045],sock);
      } else if (prosthetic) {
        const outer=p.name.startsWith("left")?-1:1;
        shape(g,"tube",[0,0,outer*.035],[.023,.070,.023],0x647478).rotation.x=Math.PI/2;
        shape(g,"tube",[0,len*.33,0],[.018,len*.57,.018],0x263438,.26);
        shape(g,"tube",[0,len*.18,0],[.023,.038,.023],0xa4b1b0,.7);
        shape(g,"cone",[0,len*.73,0],[len*.115,len*.43,len*.12],0xf0f2ee,.22).rotation.z=Math.PI;
        shape(g,"oval",[0,len*.925,0],[len*.12,len*.072,len*.12],0x576968);
        shape(g,"tube",[0,len*.51,0],[.026,.045,.026],0x93a5a1,.6);
      } else {
        shape(g,"oval",[0,len*.50,0],[len*.108,len*.51,len*.103],mannequin);
        shape(g,"oval",[0,len*.14,0],[.042,len*.175,.04],sock);
      }
      batch(g);
    }
    const labelLayer = element("div","lab-labels");
    stage.append(labelLayer);
    const supportTag = element("span","lab-tag lab-support");
    labelLayer.append(supportTag);
    let kneeTag;
    const contactCanvas=document.createElement("canvas");
    contactCanvas.width=contactCanvas.height=64;
    const contactCtx=contactCanvas.getContext("2d"), gradient=contactCtx.createRadialGradient(32,32,0,32,32,32);
    gradient.addColorStop(0,"rgba(24,41,36,.20)"); gradient.addColorStop(1,"rgba(24,41,36,0)");
    contactCtx.fillStyle=gradient; contactCtx.fillRect(0,0,64,64);
    const contactPaint=new T.MeshBasicMaterial({map:new T.CanvasTexture(contactCanvas),transparent:true,depthWrite:false});
    const footprint=new T.PlaneGeometry(.44,.156);
    const caption = element("div","lab-fault");
    caption.setAttribute("role","status"); caption.hidden=true; meta.append(caption);
    // Screen-facing ribbons keep a dark silhouette at every camera angle. Their
    // first and last vertices stay on the exact measured origin and force tip.
    function overlay(color) {
      return new T.MeshBasicMaterial({color,side:T.DoubleSide,transparent:true,
        opacity:1,depthWrite:false,depthTest:false,toneMapped:false,fog:false,forceSinglePass:true});
    }
    function ribbon(group,color,order) {
      const geometry=new T.BufferGeometry();
      geometry.setAttribute("position",new T.Float32BufferAttribute(new Float32Array(21),3));
      geometry.setIndex([0,1,2,0,2,6,2,3,4,2,4,5,2,5,6]);
      const mesh=new T.Mesh(geometry,overlay(color));
      mesh.renderOrder=order; mesh.frustumCulled=false; group.add(mesh);
      return mesh;
    }
    function sizeRibbon(mesh,length,width,inset) {
      const stem=Math.min(width,length*.24), head=Math.min(width*2.35,length*.46);
      const base=length-Math.min(.061,length*.47);
      const margin=Math.min(inset,length*.10);
      const corners=[[-stem+margin,margin],[stem-margin,margin],[stem-margin,base+margin],
        [head-margin,base+margin],[0,length-margin*1.6],[-head+margin,base+margin],[-stem+margin,base+margin]];
      const position=mesh.geometry.attributes.position;
      corners.forEach(([x,y],i)=>position.setXYZ(i,x,y/length,0));
      mesh.scale.y=length;
      position.needsUpdate=true;
      mesh.geometry.computeBoundingSphere();
    }
    for (const side of sides) {
      const vector=arrow[side]=new T.Group();
      vector.shell=ribbon(vector,0x22272a,30);
      vector.ink=ribbon(vector,0xf9fafb,31);
      vector.direction=new T.Vector3(0,1,0);
      scene.add(vector);
      const ring=rings[side]=new T.Mesh(shapes.ring,overlay(neutral));
      ring.userData.anchor=new T.Vector3(); ring.renderOrder=25; scene.add(ring);

      const tag=footTags[side]=element("span","lab-foot-tag");
      tag.dataset.side=side;
      tag.append(element("strong"),element("span","lab-state"));
      labelLayer.append(tag);
      // Soft translucent contact shadow attached to the measured foot's projection.
      const shadow=shadows[side]=new T.Mesh(footprint,contactPaint);
      shadow.rotation.x=-Math.PI/2; scene.add(shadow);
    }
    // A short leader preserves the physical joint anchor when annotations
    // coincide in projection, especially in a true sagittal elevation.
    const anchors=new T.BufferAttribute(new Float32Array(12),3);
    const leaders=new T.LineSegments(new T.BufferGeometry().setAttribute("position",anchors),
      new T.LineBasicMaterial({color:0x394145,transparent:true,depthTest:false,depthWrite:false}));
    leaders.renderOrder=23; leaders.frustumCulled=false; scene.add(leaders);
    const tether = new T.Line(new T.BufferGeometry().setAttribute("position",new T.BufferAttribute(new Float32Array(17*3),3)),
      new T.LineBasicMaterial({color:0x293c39}));
    tether.frustumCulled=false; scene.add(tether);
    const guide=shape(scene,"tube",[0,0,0],[.003,1,.003],0x7d9093);
    let frame=null, playing=false, moving=false, cinematic=false, enabled=true, invalid=true;
    let sideSection=false;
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
      sideSection=presetSelect.value==="Side";
      schedule();
    }
    presetSelect.addEventListener("change", chooseCamera);
    canvas.tabIndex=0;
    canvas.setAttribute("aria-description","Drag or use the arrow keys to orbit. Camera presets are available below.");
    function orbit(dx,dy) { sideSection=false; azimuth+=dx; elevation=Math.max(.04,Math.min(.9,elevation+dy)); schedule(); }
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
    const waistAt=new T.Vector3(), sideAxis=new T.Vector3(), faceAxis=new T.Vector3(), basis=new T.Matrix4();
    let stamp=0, pulseMs=0, pulseSides=[];
    function positionRings(w,h) {
      const screenRight=new T.Vector3().setFromMatrixColumn(camera.matrixWorld,0);
      const focal=h/(2*Math.tan(T.MathUtils.degToRad(camera.fov)/2));
      const inView=p=>{
        const projected=p.clone().project(camera);
        return {x:projected.x*w/2,y:projected.y*h/2};
      };
      const starts=sides.map(side=>inView(rings[side].userData.anchor));
      const middle=(starts[0].x+starts[1].x)/2;
      const spans=[];
      for (const side of sides) {
        const v=arrow[side];
        if (!v.visible) continue;
        const vertices=v.shell.geometry.attributes.position, outline=[];
        for (let i=0;i<vertices.count;i++) {
          outline.push(inView(v.shell.localToWorld(new T.Vector3().fromBufferAttribute(vertices,i))));
        }
        spans.push({lo:Math.min(...outline.map(p=>p.x)),hi:Math.max(...outline.map(p=>p.x)),
          bottom:Math.min(...outline.map(p=>p.y)),top:Math.max(...outline.map(p=>p.y))});
      }
      for (const [i,side] of sides.entries()) {
        const ring=rings[side], anchor=ring.userData.anchor, start=starts[i];
        const pixelsPerMetre=focal/-anchor.clone().applyMatrix4(camera.matrixWorldInverse).z;
        const clear=ring.scale.x*1.16*pixelsPerMetre+2;
        const outward=(starts[0].x<=starts[1].x)===(i===0) ? -1 : 1;
        let x=outward<0 ? Math.min(start.x,middle-clear) : Math.max(start.x,middle+clear);
        // Walk the two projected silhouettes from the inside out.
        for(const span of spans.slice().sort((a,b)=>outward*(a.lo-b.lo))) {
          if(start.y+clear<span.bottom || start.y-clear>span.top) continue;
          if(x>span.lo-clear && x<span.hi+clear) x=outward<0?span.lo-clear:span.hi+clear;
        }
        ring.position.copy(anchor).addScaledVector(screenRight,(x-start.x)/pixelsPerMetre);
        const end=ring.visible?ring.position:anchor;
        anchors.setXYZ(2*i,anchor.x,anchor.y,anchor.z);
        anchors.setXYZ(2*i+1,end.x,end.y,end.z);
      }
      anchors.needsUpdate=true;
    }
    function positionTags(w,h,dimensions) {
      const left=rings.left.position.clone().project(camera), right=rings.right.position.clone().project(camera);
      for (const side of sides) {
        const p=side==="left"?left:right, tag=footTags[side];
        const outward=(side==="left") === (left.x<right.x) ? -1 : 1;
        const gap=Math.max(13,Math.min(32,h*.065));
        const [width,height]=dimensions[side];
        const x=(p.x*.5+.5)*w+outward*gap-(outward<0?width:0);
        const y=(.5-p.y*.5)*h-height-7;
        tag.style.left=Math.max(4,Math.min(w-width-4,x))+"px";
        tag.style.top=Math.max(4,Math.min(h-height-38,y))+"px";
        tag.dataset.edge=outward<0?"right":"left";
      }
    }
    function updateFault(previous,current) {
      const fault=current.fault;
      const jumped=previous?.session!==current.session || previous.seq>current.seq;
      if (jumped || !Number.isFinite(fault) || current.seq<fault ||
          (!playing && current.seq!==fault && current.seq!==previous?.seq)) pulseMs=0;
      if (Number.isFinite(fault) && (current.seq===fault && (jumped || previous?.seq!==fault)
          || playing && !jumped && previous?.seq<fault && current.seq>=fault)) {
        pulseSides=sides.filter(side=>["DEGRADED_APPROVED","STOP"].includes(current.states?.[side]));
        if (pulseSides.length) {
          caption.textContent=(pulseSides.length===2 ? "Both ankle controllers stopped." :
            (pulseSides[0]==="left"?"Left":"Right")+" ankle controller stopped.")+" Supervisor takes over.";
          pulseMs=2000;
        }
      }
      caption.hidden=!pulseMs;
    }
    const reducedMotion=window.matchMedia("(prefers-reduced-motion: reduce)");
    function draw(now) {
      moving=false;
      const w=stage.clientWidth,h=stage.clientHeight;
      if (!w || !h || host.dataset.mode!=="3d") return;
      if (cinematic && playing && stamp) azimuth += Math.min(.1,(now-stamp)/1000)*.14;
      if (playing && stamp && pulseMs>0) pulseMs=Math.max(0,pulseMs-(now-stamp));
      stamp=now;
      caption.hidden=!pulseMs;
      if (invalid || canvas.clientWidth!==w || canvas.clientHeight!==h) {
        renderer.setSize(w,h,false); camera.aspect=w/h; camera.updateProjectionMatrix(); invalid=false;
      }
      const framing = distance * Math.max(1, .91/camera.aspect);
      camera.position.set(anchorX+Math.sin(azimuth)*Math.cos(elevation)*framing,targetY+Math.sin(elevation)*framing,-Math.cos(azimuth)*Math.cos(elevation)*framing);
      // The Side elevation uses a section plane just inside the near rail.
      // Keep both rails in the room and restore the full depth for free orbit.
      const near=sideSection && !(cinematic && playing) ? framing-.40 : .02;
      if (near!==camera.near) {camera.near=near;camera.updateProjectionMatrix();}
      camera.lookAt(anchorX,targetY,0); camera.updateMatrixWorld();
      if(frame && enabled) {
        // Read layout together before writing the new projected positions.
        const dimensions=Object.fromEntries(sides.map(s=>[s,[footTags[s].offsetWidth,footTags[s].offsetHeight]]));
        const supportHalf=supportTag.offsetWidth/2;
        place(supportTag,waistAt);
        if (frame.knee && kneeTag) place(kneeTag,bones.left_thigh.g.position);
        const waistScreen=waistAt.clone().project(camera);
        const gap=Math.min(w*.23,125);
        const x=(waistScreen.x*.5+.5)*w+(waistScreen.x>=0?gap:-gap);
        supportTag.style.left=Math.max(supportHalf+4,Math.min(w-supportHalf-4,x))+"px";

        for (const side of sides) {
          const v=arrow[side], ring=rings[side];
          sideAxis.copy(camera.position).sub(v.position).cross(v.direction).normalize();
          faceAxis.crossVectors(sideAxis,v.direction);
          v.quaternion.setFromRotationMatrix(basis.makeBasis(sideAxis,v.direction,faceAxis));
          ring.quaternion.copy(camera.quaternion);
          const elapsed=2000-pulseMs;
          const wave=elapsed<750 && pulseSides.includes(side) && !reducedMotion.matches ?
            Math.sin(Math.PI*elapsed/750) : 0;
          const radius=.033*(1+.36*wave);
          ring.scale.set(radius,radius*.57,radius);
        }
        positionRings(w,h);
        positionTags(w,h,dimensions);
      }
      renderer.render(scene,camera);
      if (playing && (cinematic || pulseMs)) schedule();
    }
    function schedule() {
      if (!moving) { moving=true; requestAnimationFrame(draw); }
    }
    function present() {
      labelLayer.hidden=strip.hidden=!enabled; leaders.visible=enabled;
      for (const side of sides) {
        arrow[side].visible=Boolean(enabled && frame?.contacts?.[side]?.point && arrow[side].userData.newtons);
        rings[side].visible=Boolean(enabled && frame && (side==="left" || frame.two));
      }
      schedule();
    }
    function update(f) {
      scopeFor(f?.model);
      if (host.dataset.mode!=="3d") return;
      const previous=frame;
      frame=f?.pose?.length ? f : null;
      body.visible=tether.visible=guide.visible=!!frame;
      if (!frame) {
        stage.hidden=toolbar.hidden=meta.hidden=true; fallback.hidden=false; return;
      }
      updateFault(previous,frame);
      stage.hidden=toolbar.hidden=meta.hidden=false; fallback.hidden=true;
      source.textContent=frame.source+(frame.seq == null ? "" : " · Cycle "+frame.seq);
      const key = frame.knee ? "left-above-knee" : String(frame.two);
      if (buildKey!==key) {
        body.traverse(mesh=>{if(mesh.isMesh) mesh.geometry.dispose();});
        body.clear();
        for (const p of frame.pose) segment(p,p.name.startsWith("left") || frame.two,Boolean(frame.knee));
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
      if (frame.knee) {
        if (!kneeTag) {
          kneeTag=element("span","lab-tag lab-knee");
          labelLayer.append(kneeTag);
        }
        kneeTag.textContent="Left knee · "+frame.knee.angleDeg.toFixed(1)+"°"+
          (frame.knee.brakeState ? " · "+frame.knee.brakeState : "");
      }
      if (kneeTag) kneeTag.hidden=!frame.knee;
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
          v.direction.set(x,up,-y).normalize();
          v.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),v.direction);
          sizeRibbon(v.shell,length,.010,0);
          sizeRibbon(v.ink,length,.010,.0028);
        }
        const ring=rings[side];
        // Attach the status ring to the outer face of the ankle. The
        // measured ground reaction can then pass the pylon without cutting
        // across the ring. This lateral placement is illustrative.
        ring.userData.anchor.set(shin.x1,shin.z1,z+(side==="left"?-.064:.064));
        const color=stateColors[state] ?? neutral;
        ring.material.color.setHex(color);
        const footTag=footTags[side];
        footTag.dataset.state=state || "";
        footTag.style.setProperty("--state-color","#"+color.toString(16).padStart(6,"0"));
        footTag.firstChild.textContent=side[0].toUpperCase()+" · "+(magnitude==null?"—":magnitude.toFixed(1)+" N");
        footTag.lastChild.textContent=(side==="left" || frame.two) ?
          (frame.knee && side==="left" ? "Local ankle control" : stateWords[state] || "Awaiting decision") : "Biological side";
        shadows[side].position.set((foot.x1+foot.x2)/2,.0023,z);
      }
      const waist=bones.torso.g.localToWorld(new T.Vector3(0,bones.torso.end[1]*.23,0));
      const force=frame.support, tension=Number.isFinite(force), endX=force<0?rearX:frontX;
      tether.visible=guide.visible=tension;
      guide.position.set(endX,(waist.y+trackY)/2,0);
      guide.scale.y=trackY-waist.y;
      if(tension) {
        const attr=tether.geometry.attributes.position, slack=.12/(1+Math.abs(force)*.35);
        for(let i=0;i<attr.count;i++) {
          const t=i/(attr.count-1);
          attr.setXYZ(i,waist.x+(endX-waist.x)*t,waist.y-slack*4*t*(1-t),waist.z);
        }
        attr.needsUpdate=true;
      }
      waistAt.set(waist.x+(endX-waist.x)*.45,waist.y+.02,waist.z);
      supportTag.textContent=tension ? (force===0 ? "Harness slack · " : "Harness pulls "+(force<0?"back ":"forward "))+Math.abs(force).toFixed(1)+" N" : "Harness · awaiting support";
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
        const tip=new T.Vector3().fromBufferAttribute(v.shell.geometry.attributes.position,4); v.shell.localToWorld(tip);
        tip.sub(v.position).divideScalar(forceScale);
        forces[side]={point:[v.position.x,v.position.y],force:[tip.x,-tip.z,tip.y]};
      }
      return {endpoints,forces};
    }
    // Used only by the visibility gate. Cast through the rendered meshes with
    // the active camera. Depth-independent annotations are drawn in the final
    // transparent pass, after opaque anatomy and transparent floor shadows.
    function readVisibility() {
      if (!frame || !enabled) return null;
      scene.updateMatrixWorld(true); camera.updateMatrixWorld();
      const ray=new T.Raycaster(), bounds=canvas.getBoundingClientRect();
      const ndc=new T.Vector3(), behind=new T.Vector3(), blockers=[rails,gantry];
      const out={camera:presetSelect.value,azimuth_deg:T.MathUtils.radToDeg(azimuth),elevation_deg:T.MathUtils.radToDeg(elevation),seq:frame.seq,sides:{}};
      const dom=[...stage.querySelectorAll(".lab-tag,.lab-source,.lab-fault,.lab-foot-tag")]
        .filter(el=>el.getClientRects().length);
      const overlayMeshes=sides.flatMap(side=>[rings[side],arrow[side].shell,arrow[side].ink])
        .filter(mesh=>mesh.visible && mesh.parent.visible);
      function setRay() {
        ray.far=Infinity;
        ray.setFromCamera(ndc,camera);
        // Perspective near distance is measured along the viewing axis.
        ray.near=camera.near/ray.ray.direction.dot(camera.getWorldDirection(new T.Vector3()));
      }
      function aim(point) {
        ndc.copy(point).project(camera); setRay();
        return {x:bounds.left+(1+ndc.x)*bounds.width/2,y:bounds.top+(1-ndc.y)*bounds.height/2};
      }
      function contains(rect,x,y) {return rect.left<x && x<rect.right && rect.top<y && y<rect.bottom;}
      function sceneSample(point,targets) {
        const {x,y}=aim(point);
        const hits=ray.intersectObjects(overlayMeshes,false);
        const drawn=hits.sort((a,b)=>b.object.renderOrder-a.object.renderOrder || a.distance-b.distance)[0]?.object;
        // Report physical intersections separately from the visible annotation.
        ray.far=camera.position.distanceTo(point)-.001;
        const solid=ray.intersectObjects([body,...blockers],true).length>0;
        const clear=drawn && targets.includes(drawn) && drawn.material.transparent &&
          !drawn.material.depthTest && !drawn.material.depthWrite && drawn.renderOrder>floorShade.renderOrder;
        return {solid_in_front:solid,visible:Boolean(clear && contains(bounds,x,y) &&
          !dom.some(el=>contains(el.getBoundingClientRect(),x,y)))};
      }
      function tagSample(tag) {
        const r=tag.getBoundingClientRect(), x=(r.left+r.right)/2,y=(r.top+r.bottom)/2;
        ndc.set((x-bounds.left)/bounds.width*2-1,1-(y-bounds.top)/bounds.height*2,0);
        setRay();
        const hits=ray.intersectObjects([floorShade,room,body,...blockers],true);
        const overlap=dom.some(el=>{
          if(el===tag) return false;
          const b=el.getBoundingClientRect();
          return b.left<r.right && r.left<b.right && b.top<r.bottom && r.top<b.bottom;
        });
        return {text:tag.innerText,ray_scene_hits:hits.length,visible:hits.length>0 && !overlap &&
          r.left>=bounds.left && r.right<=bounds.right && r.top>=bounds.top && r.bottom<=bounds.bottom};
      }
      for (const side of sides) {
        const v=arrow[side],ring=rings[side], shell=v.shell;
        const force=Array.from({length:19},(_,i)=>sceneSample(
          shell.localToWorld(new T.Vector3(0,(i+1)/20,0)),[shell,v.ink]));
        const rim=Array.from({length:64},(_,i)=>{
          const a=i*Math.PI/32;
          return sceneSample(ring.localToWorld(new T.Vector3(Math.cos(a),Math.sin(a),0)),[ring]);
        });
        const obstructions=[];
        for (const name of ["_thigh","_leg","_foot"]) {
          const {g,end}=bones[side+name];
          for (const t of [0,.25,.5,.75,1]) {
            const p=g.localToWorld(new T.Vector3(...end).multiplyScalar(t));
            for (const dx of [-.033,0,.033]) {
              const sample=behind.copy(p); sample.z+=dx;
              aim(sample); ray.far=camera.position.distanceTo(sample)-.001;
              if(ray.intersectObjects(blockers,true).length) obstructions.push([name,t,dx]);
            }
          }
        }
        out.sides[side]={tag:tagSample(footTags[side]),ring_color:"#"+ring.material.color.getHexString(),
          arrow_color:"#"+v.ink.material.color.getHexString(),arrow_outline:"#"+v.shell.material.color.getHexString(),
          tag_bar:getComputedStyle(footTags[side],"::before").backgroundColor,ring_radius_m:ring.scale.x,force,rim,obstructions};
      }
      return out;
    }
    host.readSceneVisibility=readVisibility;
    host.readSceneGeometry=readback;
    chooseCamera();
    new ResizeObserver(()=>{invalid=true;schedule();}).observe(stage);
    return {update, setPlaying(value) {if(playing!==value) stamp=0;playing=value;if(value) schedule();}};
  }
  return {mount};
})();
