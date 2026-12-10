// tabishapps.com home: a posable 3D hand, glass tiles and light beams, driven by scroll.
// Hand model: generic-hand from @webxr-input-profiles/assets (MIT, see assets/3d/HAND-LICENSE.md).
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {UnrealBloomPass} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
import {ShaderPass} from 'three/addons/postprocessing/ShaderPass.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const mobile = matchMedia('(max-width: 820px)').matches;
const canvas = document.getElementById('stage');

let renderer;
try {
  // opaque canvas: a transparent one let the browser show black through glow pixels, which flickered
  renderer = new THREE.WebGLRenderer({canvas, antialias: false, alpha: false, powerPreference: 'high-performance'});
} catch (e) { document.documentElement.classList.add('no-webgl'); throw e; }
renderer.setPixelRatio(Math.min(devicePixelRatio, mobile ? 1.5 : 1.75));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.95;
renderer.setClearColor(0x0d0826, 1);

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.55;

const camera = new THREE.PerspectiveCamera(32, 1, 0.01, 50);
camera.position.set(0, 0, 3.2);

// ---------- lights ----------
const key = new THREE.DirectionalLight(0xfff1e6, 2.4); key.position.set(1.5, 2.2, 2.5); scene.add(key);
const rim = new THREE.DirectionalLight(0x9b7bff, 3.0); rim.position.set(-2, 1.5, -2); scene.add(rim);
const fill = new THREE.HemisphereLight(0xcdbaff, 0x241440, 0.9); scene.add(fill);
const tipLight = new THREE.PointLight(0xc9b6ff, 1.2, 1.2, 2); scene.add(tipLight);

// ---------- background: a gradient the theme colours drive (the canvas is opaque, so the glow composites correctly) ----------
const bgMat = new THREE.ShaderMaterial({
  depthWrite: false, depthTest: false,
  uniforms: {uA: {value: new THREE.Color('#7b5cff')}, uB: {value: new THREE.Color('#4fb6ff')}, uFocus: {value: new THREE.Vector2(0.62, 0.6)}, uAspect: {value: 1}, uDim: {value: 0}},
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.9999,1.0);} `,
  fragmentShader: `uniform vec3 uA; uniform vec3 uB; uniform vec2 uFocus; uniform float uAspect; uniform float uDim; varying vec2 vUv;
  void main(){ vec2 p=vUv; vec2 d=(p-uFocus)*vec2(uAspect,1.0); float r=length(d);
    vec3 base=mix(vec3(0.07,0.04,0.19), vec3(0.04,0.025,0.13), p.y*0.3+0.35);
    vec3 col=base + uA*0.42*exp(-r*r*2.6) + uB*0.22*exp(-pow(length((p-vec2(0.15,0.1))*vec2(uAspect,1.0)),2.0)*3.0);
    col*= (1.0-uDim*0.55);
    gl_FragColor=vec4(col,1.0);} `,
});
const bg = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), bgMat); bg.frustumCulled = false; bg.renderOrder = -10; scene.add(bg);

// ---------- world group (moves per section) ----------
const world = new THREE.Group(); scene.add(world);

// ---------- beams ----------
const beamMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
  uniforms: {uColor: {value: new THREE.Color(0x9d7bff)}, uColor2: {value: new THREE.Color(0x5ec8ff)}, uTime: {value: 0}, uAlpha: {value: 1}},
  vertexShader: `varying vec2 vUv; varying float vSeed; attribute float seed; void main(){ vUv=uv; vSeed=seed; gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.0);} `,
  fragmentShader: `uniform vec3 uColor; uniform vec3 uColor2; uniform float uTime; uniform float uAlpha; varying vec2 vUv; varying float vSeed;
  void main(){ float across = 1.0-abs(vUv.x*2.0-1.0); across = pow(across, 2.2);
    float along = smoothstep(0.0,0.08,vUv.y)*(1.0-smoothstep(0.55,1.0,vUv.y));
    float flick = 0.75+0.25*sin(uTime*1.3+vSeed*12.0);
    vec3 col = mix(uColor, uColor2, fract(vSeed*3.7));
    gl_FragColor = vec4(col*across*along*flick*0.3*uAlpha, 1.0); }`
});
const N_BEAMS = mobile ? 10 : 16;
const beamGeo = new THREE.PlaneGeometry(1, 1); beamGeo.translate(0, 0.5, 0);
const seeds = new Float32Array(N_BEAMS).map((_, i) => Math.random());
beamGeo.setAttribute('seed', new THREE.InstancedBufferAttribute(seeds, 1));
const beams = new THREE.InstancedMesh(beamGeo, beamMat, N_BEAMS);
beams.frustumCulled = false;
const beamData = [...Array(N_BEAMS)].map((_, i) => ({ang: (i / N_BEAMS) * Math.PI * 2 + Math.random() * 0.3, len: 3 + Math.random() * 3, w: 0.12 + Math.random() * 0.35, tilt: (Math.random() - 0.5) * 0.8, spd: (Math.random() - 0.5) * 0.06}));
const beamRoot = new THREE.Group(); beamRoot.position.set(0, 0.35, -1.2); beamRoot.add(beams); world.add(beamRoot);
const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _p = new THREE.Vector3(), _e = new THREE.Euler();
function updateBeams(t) {
  beamData.forEach((b, i) => {
    _e.set(b.tilt, 0, b.ang + t * b.spd); _q.setFromEuler(_e);
    _s.set(b.w, b.len, 1); _p.set(0, 0, 0);
    _m.compose(_p, _q, _s); beams.setMatrixAt(i, _m);
  });
  beams.instanceMatrix.needsUpdate = true;
}

// ---------- tiles ----------
const tileGeo = new RoundedBoxGeometry(0.2, 0.2, 0.04, 4, 0.045);
const glowGeo = new RoundedBoxGeometry(0.22, 0.22, 0.015, 4, 0.05);
const faceGeo = new THREE.PlaneGeometry(0.155, 0.155);
const texLoader = new THREE.TextureLoader();
function roundTex(src) {
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const img = new Image(); img.crossOrigin = 'anonymous';
  img.onload = () => { const x = c.getContext('2d'); x.beginPath(); x.roundRect(0, 0, 256, 256, 58); x.clip(); x.drawImage(img, 0, 0, 256, 256); t.needsUpdate = true; };
  img.src = src; return t;
}
function glyphTex(draw) {
  const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d');
  x.strokeStyle = '#fff'; x.fillStyle = '#fff'; x.lineWidth = 14; x.lineCap = 'round'; x.lineJoin = 'round';
  draw(x); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const GLYPHS = {
  ios: x => { x.beginPath(); x.roundRect(78, 28, 100, 200, 24); x.stroke(); x.beginPath(); x.arc(128, 200, 9, 0, 7); x.fill(); },
  web: x => { x.beginPath(); x.roundRect(28, 52, 200, 152, 18); x.stroke(); x.beginPath(); x.moveTo(28, 92); x.lineTo(228, 92); x.stroke(); x.font = 'bold 64px ui-monospace,monospace'; x.textAlign = 'center'; x.fillText('</>', 128, 172); },
  systems: x => { [[40, 40], [136, 40], [40, 136], [136, 136]].forEach(([a, b], i) => { x.beginPath(); x.roundRect(a, b, 80, 80, 14); i === 3 ? x.fill() : x.stroke(); }); },
  sites: x => { x.beginPath(); x.moveTo(40, 190); x.lineTo(100, 110); x.lineTo(140, 150); x.lineTo(216, 66); x.stroke(); x.beginPath(); x.arc(216, 66, 14, 0, 7); x.fill(); x.beginPath(); x.moveTo(40, 220); x.lineTo(216, 220); x.stroke(); },
  ai: x => { x.font = 'bold 120px system-ui,sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('AI', 128, 136); x.beginPath(); x.arc(128, 128, 104, 0, 7); x.stroke(); },
  agency: x => { x.beginPath(); x.arc(96, 100, 40, 0, 7); x.stroke(); x.beginPath(); x.arc(168, 100, 40, 0, 7); x.stroke(); x.beginPath(); x.moveTo(40, 214); x.quadraticCurveTo(96, 140, 132, 200); x.quadraticCurveTo(168, 140, 220, 214); x.stroke(); },
};
const tiles = [];
const tileRoot = new THREE.Group(); world.add(tileRoot);
function makeTile(tex, {glyph = false} = {}) {
  const g = new THREE.Group();
  const body = new THREE.Mesh(tileGeo, new THREE.MeshPhysicalMaterial({color: glyph ? 0x2a1d5c : 0x1a1433, metalness: 0.1, roughness: 0.18, clearcoat: 1, clearcoatRoughness: 0.08, transparent: true, opacity: 0.92}));
  const glow = new THREE.Mesh(glowGeo, new THREE.MeshBasicMaterial({color: 0x9d7bff, transparent: true, opacity: 0.22, blending: THREE.AdditiveBlending, depthWrite: false}));
  glow.position.z = -0.02;
  const face = new THREE.Mesh(faceGeo, new THREE.MeshBasicMaterial({map: tex, transparent: true, toneMapped: false, color: glyph ? 0xffffff : 0xdddddd}));
  face.position.z = 0.022;
  g.add(glow, body, face);
  g.userData = {glow, body, face, home: new THREE.Vector3(), homeRot: new THREE.Euler(), phase: Math.random() * 6.28, active: 0, glowBase: 0.22};
  tileRoot.add(g); tiles.push(g); return g;
}
const appIcons = (window.HOME_ICONS || []).slice(0, mobile ? 8 : 12);
appIcons.forEach(src => makeTile(roundTex(src)));
const serviceTiles = {};
['ios', 'web', 'systems', 'sites', 'ai', 'agency'].forEach(k => { serviceTiles[k] = makeTile(glyphTex(GLYPHS[k]), {glyph: true}); });

// tile layouts: a cloud around the fingertip
function cloud(center, radius, spreadY = 1) {
  tiles.forEach((t, i) => {
    const a = (i / tiles.length) * Math.PI * 2 + 0.4, r = radius * (0.75 + ((i * 37) % 10) / 22);
    t.userData.home.set(center.x + Math.cos(a) * r * 1.25, center.y + Math.sin(a) * r * 0.8 * spreadY, center.z + (((i * 53) % 7) / 7 - 0.5) * 0.9);
    t.userData.homeRot.set((Math.random() - 0.5) * 0.6, (Math.random() - 0.5) * 0.9, (Math.random() - 0.5) * 0.4);
  });
}

// ---------- hand ----------
const hand = new THREE.Group(); world.add(hand);
const handPivot = new THREE.Group(); hand.add(handPivot);
const bones = {}; const rig = [];
let tipBone = null;
const skin = new THREE.MeshPhysicalMaterial({color: 0xdc9f7f, roughness: 0.5, metalness: 0, sheen: 0.7, sheenRoughness: 0.5, sheenColor: new THREE.Color(0xff9c82), clearcoat: 0.15, clearcoatRoughness: 0.6});
const FINGERS = ['thumb', 'index-finger', 'middle-finger', 'ring-finger', 'pinky-finger'];

const ready = new GLTFLoader().loadAsync('assets/3d/hand-right.glb').then(gltf => {
  const m = gltf.scene;
  m.traverse(o => { if (o.isMesh) { o.material = skin; o.frustumCulled = false; } if (o.isBone) bones[o.name] = o; });
  // the model hangs fingers down (-y) with the palm facing -x; turn it so fingers point up and the palm faces the camera
  m.rotation.set(0, 0, Math.PI); // fingers up, palm now +x
  const holder = new THREE.Group(); holder.add(m); holder.rotation.y = -Math.PI / 2; // palm toward +z (camera)
  handPivot.add(holder);
  handPivot.updateMatrixWorld(true);
  // the model's bones are all siblings; chain them (wrist > metacarpal > ... > tip) so a bent joint carries the rest of the finger
  FINGERS.forEach(f => {
    const segs = f === 'thumb' ? ['metacarpal', 'phalanx-proximal', 'phalanx-distal', 'tip'] : ['metacarpal', 'phalanx-proximal', 'phalanx-intermediate', 'phalanx-distal', 'tip'];
    let prev = bones.wrist;
    segs.forEach(sg => { const b = bones[`${f}-${sg}`]; if (b) { prev.attach(b); prev = b; } });
  });
  handPivot.updateMatrixWorld(true);
  // centre on the knuckles, scale to scene units
  const box = new THREE.Box3().setFromObject(m, true); const c = box.getCenter(new THREE.Vector3()); const h = box.getSize(new THREE.Vector3()).y;
  const s = 1.15 / h; holder.scale.setScalar(s); holder.position.copy(c.multiplyScalar(-s)); handPivot.updateMatrixWorld(true);
  // build flex axes from the rest pose: axis = boneDir x palmNormal (palm faces -x in the model's own space)
  const N = new THREE.Vector3(-1, 0, 0);
  FINGERS.forEach(f => {
    const chain = Object.keys(bones).filter(n => n.startsWith(f) && !n.endsWith('tip')).map(n => bones[n]);
    chain.forEach(b => {
      const child = b.children.find(ch => ch.isBone); if (!child) return;
      const dir = child.position.clone().applyQuaternion(b.quaternion).normalize(); // in parent space
      // work in model space for the palm normal
      const pq = new THREE.Quaternion(); b.parent.getWorldQuaternion(pq);
      const mq = new THREE.Quaternion(); m.getWorldQuaternion(mq);
      const dirModel = dir.clone().applyQuaternion(pq).applyQuaternion(mq.clone().invert());
      const axisModel = new THREE.Vector3().crossVectors(dirModel, N).normalize();
      const axisLocal = axisModel.applyQuaternion(mq).applyQuaternion(pq.clone().invert()).normalize();
      rig.push({bone: b, finger: f, seg: /metacarpal/.test(b.name) ? 0 : /proximal/.test(b.name) ? 1 : /intermediate/.test(b.name) ? 2 : 3, axis: axisLocal, rest: b.quaternion.clone(), cur: 0});
    });
  });
  tipBone = bones['index-finger-tip'];
});

// ---------- realistic hand photos (made on the Mac GPU from the 3D poses, see ../hand-photos) ----------
// When assets/hand/hand.json loads, the photos replace the 3D hand and cross-fade between poses; if not, the 3D hand stays.
const photoGroup = new THREE.Group(); hand.add(photoGroup);
const photos = {}; let photoMode = false, curPhoto = 'hero';
const PHOTO_OF = {point: 'hero', hold: 'work', open: 'ways', one: 'one', two: 'two', three: 'three', four: 'four'};
const photosReady = new URLSearchParams(location.search).has('shoot') || new URLSearchParams(location.search).has('3d') ? Promise.resolve() :
  fetch('assets/hand/hand.json').then(r => r.ok ? r.json() : null).then(man => {
    if (!man || !man.hero) return;
    const tl = new THREE.TextureLoader();
    return Promise.all(Object.entries(man).map(([k, m]) => tl.loadAsync(m.src).then(tex => {
      tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(m.w, m.h), new THREE.MeshBasicMaterial({map: tex, transparent: true, depthWrite: false, toneMapped: false, opacity: 0, color: new THREE.Color(1.22, 1.16, 1.12)}));
      mesh.userData = {m, op: 0}; photoGroup.add(mesh); photos[k] = mesh;
    }))).then(() => { photoMode = true; });
  }).catch(() => {});
const _tipL = new THREE.Vector3();

// poses: curl per finger, radians for proximal / intermediate / distal (thumb: metacarpal / proximal / distal)
const C = (p, i, d) => [p, i, d];
const FIST = C(1.45, 1.7, 0.9), STRAIGHT = C(0.02, 0.05, 0.03), SOFT = C(0.25, 0.3, 0.15);
const THUMB_IN = C(0.55, 0.6, 0.5), THUMB_OUT = C(0.0, 0.1, 0.05);
const POSES = {
  point: {thumb: THUMB_IN, 'index-finger': STRAIGHT, 'middle-finger': FIST, 'ring-finger': FIST, 'pinky-finger': FIST},
  open: {thumb: THUMB_OUT, 'index-finger': C(0.05, 0.08, 0.05), 'middle-finger': C(0.06, 0.08, 0.05), 'ring-finger': C(0.08, 0.1, 0.06), 'pinky-finger': C(0.1, 0.12, 0.06)},
  hold: {thumb: C(0.2, 0.3, 0.2), 'index-finger': SOFT, 'middle-finger': SOFT, 'ring-finger': C(0.3, 0.35, 0.2), 'pinky-finger': C(0.35, 0.4, 0.2)},
  one: {thumb: THUMB_IN, 'index-finger': STRAIGHT, 'middle-finger': FIST, 'ring-finger': FIST, 'pinky-finger': FIST},
  two: {thumb: THUMB_IN, 'index-finger': STRAIGHT, 'middle-finger': STRAIGHT, 'ring-finger': FIST, 'pinky-finger': FIST},
  three: {thumb: THUMB_IN, 'index-finger': STRAIGHT, 'middle-finger': STRAIGHT, 'ring-finger': STRAIGHT, 'pinky-finger': FIST},
  four: {thumb: C(0.7, 0.7, 0.5), 'index-finger': STRAIGHT, 'middle-finger': STRAIGHT, 'ring-finger': STRAIGHT, 'pinky-finger': STRAIGHT},
};
const target = {}; FINGERS.forEach(f => target[f] = [0, 0, 0]);
function setPose(name) { const p = POSES[name] || POSES.point; FINGERS.forEach(f => target[f] = p[f]); }
setPose('point');
const _aq = new THREE.Quaternion();
function updateRig(dt) {
  const k = reduce ? 1 : 1 - Math.exp(-dt * 7);
  rig.forEach(r => {
    const t = target[r.finger];
    const want = r.finger === 'thumb' ? (r.seg === 0 ? t[0] : r.seg === 1 ? t[1] : t[2]) : (r.seg === 0 ? 0 : t[r.seg - 1]);
    r.cur += (want - r.cur) * k;
    r.bone.quaternion.copy(r.rest).premultiply(_aq.setFromAxisAngle(r.axis, r.cur));
  });
}

// fingertip glow sprite
const dotTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'); const g = x.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.2, 'rgba(255,240,255,0.8)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
const tipGlow = new THREE.Sprite(new THREE.SpriteMaterial({map: dotTex, color: 0xffffff, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false}));
tipGlow.scale.setScalar(0.2); scene.add(tipGlow);

// ---------- post ----------
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(1, 1, {type: THREE.HalfFloatType, samples: new URLSearchParams(location.search).has("ms") ? 4 : 0}));
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.32, 0.5, 0.82);
composer.addPass(bloom); composer.addPass(new OutputPass());
// last step: every pixel fully opaque, so the browser never shows black through a see-through glow pixel (the flicker)
composer.addPass(new ShaderPass({uniforms: {tDiffuse: {value: null}}, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: 'uniform sampler2D tDiffuse; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(tDiffuse, vUv).rgb, 1.0); }'}));

function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false); composer.setSize(w, h); camera.aspect = w / h;
  camera.fov = w / h < 1 ? 46 : 32; camera.updateProjectionMatrix();
}
addEventListener('resize', resize); resize();

// ---------- states (one per section) ----------
// x: where the hand sits horizontally (in view units, scaled by aspect), ry/rz: hand turn, focus: service tile at the fingertip
const STATES = {
  hero:    {pose: 'point', x: 0.58, y: -0.3, s: 1.0, ry: -0.25, rz: 0.05, rx: 0.0, tiles: 'cloud', focus: null, theme: ['#7b5cff', '#4fb6ff']},
  ios:     {pose: 'point', x: 0.55, y: -0.35,  s: 0.95, ry: -0.35, rz: 0.12, rx: 0, tiles: 'cloud', focus: 'ios', theme: ['#4f7bff', '#5ee0ff']},
  web:     {pose: 'point', x: 0.55, y: -0.35,  s: 0.95, ry: -0.2,  rz: 0.06, rx: 0, tiles: 'cloud', focus: 'web', theme: ['#9d5cff', '#ff7ad9']},
  systems: {pose: 'point', x: 0.55, y: -0.35,  s: 0.95, ry: -0.45, rz: 0.1, rx: 0, tiles: 'cloud', focus: 'systems', theme: ['#1fc8a8', '#5e8bff']},
  sites:   {pose: 'point', x: 0.55, y: -0.35,  s: 0.95, ry: -0.3,  rz: 0.0, rx: 0, tiles: 'cloud', focus: 'sites', theme: ['#ffb347', '#ff6a8a']},
  ai:      {pose: 'point', x: 0.55, y: -0.35,  s: 0.95, ry: -0.25, rz: 0.08, rx: 0, tiles: 'cloud', focus: 'ai', theme: ['#c45cff', '#5ee0ff']},
  agency:  {pose: 'point', x: 0.55, y: -0.35,  s: 0.95, ry: -0.35, rz: 0.08, rx: 0, tiles: 'cloud', focus: 'agency', theme: ['#5c7bff', '#a77bff']},
  work:    {pose: 'hold',  x: 0.5,  y: -0.75, s: 1.0, ry: -0.1,  rz: -0.25, rx: -0.5, tiles: 'scatter', focus: 'card', theme: ['#6a4dff', '#ff5ec4']},
  one:     {pose: 'one',   x: 0.55, y: -0.6,  s: 1.0, ry: -0.15, rz: 0, rx: 0, tiles: 'side', focus: null, theme: ['#3a63ff', '#6ad1ff']},
  two:     {pose: 'two',   x: 0.55, y: -0.6,  s: 1.0, ry: -0.15, rz: 0, rx: 0, tiles: 'side', focus: null, theme: ['#3a63ff', '#6ad1ff']},
  three:   {pose: 'three', x: 0.55, y: -0.6,  s: 1.0, ry: -0.15, rz: 0, rx: 0, tiles: 'side', focus: null, theme: ['#3a63ff', '#6ad1ff']},
  four:    {pose: 'four',  x: 0.55, y: -0.6,  s: 1.0, ry: -0.15, rz: 0, rx: 0, tiles: 'side', focus: null, theme: ['#3a63ff', '#6ad1ff']},
  ways:    {pose: 'open',  x: 0.0,  y: -0.9,  s: 0.9, ry: 0.0,  rz: 0, rx: -0.9, tiles: 'away', focus: null, theme: ['#7b5cff', '#ffd27a']},
  rest:    {pose: 'open',  x: 0.0,  y: -2.6,  s: 0.9, ry: 0.0,  rz: 0, rx: -0.6, tiles: 'away', focus: null, theme: ['#2b1d63', '#4a3aa8'], dim: true},
  contact: {pose: 'point', x: 0.5,  y: -0.55, s: 0.95, ry: -0.3, rz: 0.15, rx: 0, tiles: 'stars', focus: null, theme: ['#22c6c0', '#7b5cff']},
};
const cur = {x: 0, y: -0.55, s: 1, rx: 0, ry: -0.25, rz: 0.05, beam: 1, dim: 0};
const want = {...cur};
let state = 'hero', focusKey = null;
const col1 = new THREE.Color('#7b5cff'), col2 = new THREE.Color('#4fb6ff'), wcol1 = col1.clone(), wcol2 = col2.clone();

// card held in the work section (a canvas texture with the live number)
const cardCanvas = document.createElement('canvas'); cardCanvas.width = 512; cardCanvas.height = 680;
const cardTex = new THREE.CanvasTexture(cardCanvas); cardTex.colorSpace = THREE.SRGBColorSpace;
const card = new THREE.Mesh(new RoundedBoxGeometry(0.62, 0.82, 0.03, 4, 0.06), [
  new THREE.MeshPhysicalMaterial({color: 0x241a4d, roughness: 0.2, clearcoat: 1}), new THREE.MeshPhysicalMaterial({color: 0x241a4d, roughness: 0.2, clearcoat: 1}),
  new THREE.MeshPhysicalMaterial({color: 0x241a4d, roughness: 0.2, clearcoat: 1}), new THREE.MeshPhysicalMaterial({color: 0x241a4d, roughness: 0.2, clearcoat: 1}),
  new THREE.MeshBasicMaterial({map: cardTex, toneMapped: false}), new THREE.MeshPhysicalMaterial({color: 0x241a4d, roughness: 0.2, clearcoat: 1})]);
card.scale.setScalar(0.001); world.add(card);
let cardScale = 0;
export function drawCard(big, small, accent = '#ff8ad8') {
  const x = cardCanvas.getContext('2d'); const W = 512, H = 680;
  const g = x.createLinearGradient(0, 0, W, H); g.addColorStop(0, '#2c1f66'); g.addColorStop(1, '#150f33'); x.fillStyle = g; x.fillRect(0, 0, W, H);
  x.strokeStyle = accent; x.lineWidth = 6; x.beginPath(); x.roundRect(12, 12, W - 24, H - 24, 40); x.stroke();
  x.fillStyle = '#fff'; x.textAlign = 'center'; x.font = '700 190px Bricolage, system-ui, sans-serif'; x.fillText(big, W / 2, 360);
  x.font = '500 36px "Inter Tight", system-ui, sans-serif'; x.fillStyle = 'rgba(255,255,255,.82)';
  small.split('\n').forEach((l, i) => x.fillText(l, W / 2, 450 + i * 48));
  cardTex.needsUpdate = true;
}
drawCard(String(window.HOME_N_APPS || 75), 'iOS apps live\non the App Store');

export function setState(name) {
  const s = STATES[name]; if (!s) return; state = name;
  Object.assign(want, {x: s.x, y: s.y, s: s.s, rx: s.rx, ry: s.ry, rz: s.rz, dim: s.dim ? 1 : 0});
  setPose(s.pose); focusKey = s.focus; curPhoto = PHOTO_OF[s.pose] || 'hero'; wcol1.set(s.theme[0]); wcol2.set(s.theme[1]);
  layoutTiles(s.tiles);
  document.documentElement.style.setProperty('--t1', s.theme[0]);
  document.documentElement.style.setProperty('--t2', s.theme[1]);
}
let tileMode = 'cloud';
function layoutTiles(mode) {
  tileMode = mode;
  if (mode === 'cloud') cloud(new THREE.Vector3(mobile ? 0 : 0.18, 0.55, -0.1), mobile ? 0.45 : 0.55);
  if (mode === 'scatter') { if (mobile) mode = 'away'; else cloud(new THREE.Vector3(0.55, 0.2, -0.9), 0.75); } // phones: text is full width, so tiles go to the edges
  if (mode === 'palm') tiles.forEach((t, i) => { const a = (i / tiles.length) * Math.PI * 2; t.userData.home.set(Math.cos(a) * 0.55, 0.35 + Math.sin(a * 2) * 0.08 + (i % 3) * 0.12, Math.sin(a) * 0.4); t.userData.homeRot.set(0.3, a, 0); });
  // 'side': an arc on the right of the hand, so the tiles never cross the text column on the left
  if (mode === 'side' && !mobile) { tiles.forEach((t, i) => { const a = -Math.PI * 0.5 + Math.PI * (i / (tiles.length - 1)), r = 1.05 + (i % 2) * 0.25; t.userData.home.set(0.2 + Math.cos(a) * r, 0.25 + Math.sin(a) * r * 0.9, -1.2 - (i % 3) * 0.15); t.userData.homeRot.set(0, 0, a * 0.5); }); return; }
  if (mode === 'away' || mode === 'side') tiles.forEach((t, i) => { const a = (i / tiles.length) * Math.PI * 2; t.userData.home.set(Math.cos(a) * 2.6, Math.sin(a) * 1.6 + 0.4, -1.5); t.userData.homeRot.set(0, 0, a); });
  if (mode === 'stars') { const n = tiles.length, half = Math.ceil(n / 2); tiles.forEach((t, i) => { const ring = i % 2, k2 = Math.floor(i / 2) / Math.max(1, half - 1), a = Math.PI * (mobile ? 0.1 + 0.8 * k2 : 0.02 + 0.6 * k2), r = 0.62 + ring * 0.36; t.userData.home.set(Math.cos(a) * r * 1.35, 0.05 + Math.sin(a) * r, -0.3 - ring * 0.2); t.userData.homeRot.set(0, 0, 0); }); }
}
setState('hero');

// ---------- loop ----------
const clock = new THREE.Clock(); let visible = true, running = true;
const tipPos = new THREE.Vector3();
document.addEventListener('visibilitychange', () => { visible = !document.hidden; });
const pointer = {x: 0, y: 0};
addEventListener('pointermove', e => { pointer.x = e.clientX / innerWidth - 0.5; pointer.y = e.clientY / innerHeight - 0.5; }, {passive: true});

let simT = 0;
function frame() {
  requestAnimationFrame(frame);
  if (!visible || !running) return;
  tick(Math.min(clock.getDelta(), 0.05));
}
function tick(dt) {
  simT += dt; const t = simT;
  const k = reduce ? 1 : 1 - Math.exp(-dt * 3.2);
  for (const key of ['x', 'y', 's', 'rx', 'ry', 'rz', 'dim']) cur[key] += (want[key] - cur[key]) * k;
  col1.lerp(wcol1, k); col2.lerp(wcol2, k);
  // size and place the 3D against the content column, not the window: on a tall or zoomed-out window
  // the hand keeps its size next to the text instead of filling the screen
  const vw = innerWidth, vh = innerHeight, Hw = 2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.position.z;
  const f = Math.min(1, 900 / vh), wrapW = Math.min(1240, vw - 48);
  const xPx = mobile ? 0 : cur.x * wrapW * 0.5 * 1.05;
  world.scale.setScalar(f); world.position.set(xPx / vh * Hw, (1 - f) * -0.15, 0);
  tipGlow.scale.setScalar(0.2 * f);
  hand.position.set(0, cur.y + (photoMode ? 0.16 : 0) + (mobile ? -0.35 : 0) + (reduce ? 0 : Math.sin(t * 0.8) * 0.025), 0);
  hand.scale.setScalar(cur.s * (mobile ? 0.85 : 1));
  if (photoMode) hand.rotation.set(pointer.y * 0.05, pointer.x * 0.1, cur.rz * 0.5);
  else hand.rotation.set(cur.rx + pointer.y * 0.08, cur.ry + pointer.x * 0.18, cur.rz);
  handPivot.visible = !photoMode;
  updateRig(dt);
  hand.updateMatrixWorld(true);
  if (photoMode) {
    // cross-fade the pose photos; the fingertip is the opacity-weighted tip of the visible ones
    const want0 = photos[curPhoto] ? curPhoto : 'hero'; let wsum = 0; _tipL.set(0, 0, 0);
    for (const [kk, mesh] of Object.entries(photos)) {
      const u = mesh.userData; u.op += ((kk === want0 ? 1 : 0) - u.op) * (reduce ? 1 : 1 - Math.exp(-dt * 6));
      mesh.material.opacity = u.op; mesh.visible = u.op > 0.01; mesh.position.z = kk === want0 ? 0.001 : 0;
      if (u.op > 0.001) { _tipL.x += (u.m.tip[0] - 0.5) * u.m.w * u.op; _tipL.y += (0.5 - u.m.tip[1]) * u.m.h * u.op; wsum += u.op; }
    }
    if (wsum > 0) _tipL.multiplyScalar(1 / wsum); else _tipL.set(0, 0.5, 0);
    tipPos.copy(hand.localToWorld(_tipL.clone()));
  } else if (tipBone) tipBone.getWorldPosition(tipPos); else tipPos.set(0, 0.6, 0);
  tipGlow.position.copy(tipPos); tipGlow.material.opacity = (state === 'work' || state === 'ways' || cur.dim > 0.5) ? 0.25 : 0.95;
  tipLight.position.copy(tipPos).add(new THREE.Vector3(0, 0.05, 0.25)); tipLight.color.copy(col2);
  const tipL = world.worldToLocal(tipPos.clone());
  beamRoot.position.set(tipL.x, tipL.y, -1.4);
  beamMat.uniforms.uTime.value = t; beamMat.uniforms.uColor.value.copy(col1); beamMat.uniforms.uColor2.value.copy(col2); beamMat.uniforms.uAlpha.value = 1 - cur.dim * 0.7;
  if (!reduce) updateBeams(t); else if (t < 0.1) updateBeams(0);
  rim.color.copy(col1);
  // tiles
  tiles.forEach((tile, i) => {
    const u = tile.userData; const isFocus = focusKey && serviceTiles[focusKey] === tile;
    u.active += ((isFocus ? 1 : 0) - u.active) * k;
    const bob = reduce ? 0 : Math.sin(t * 0.9 + u.phase) * 0.04;
    const follow = tileMode === 'cloud' || tileMode === 'stars';
    let tx = u.home.x + (follow ? tipL.x : 0), ty = u.home.y + bob + (tileMode === 'cloud' ? tipL.y - 0.55 : tileMode === 'stars' ? tipL.y : 0), tz = u.home.z;
    if (tileMode === 'palm') { tx = hand.position.x + u.home.x; ty = hand.position.y + 0.9 + u.home.y + bob; }
    if (isFocus) { tx = tipL.x + 0.02; ty = tipL.y + 0.17; tz = tipL.z + 0.05; }
    tile.position.x += (tx - tile.position.x) * k; tile.position.y += (ty - tile.position.y) * k; tile.position.z += (tz - tile.position.z) * k;
    const sc = 1 + u.active * 0.9; tile.scale.setScalar(tile.scale.x + (sc - tile.scale.x) * k);
    tile.rotation.x += ((isFocus ? 0 : u.homeRot.x + Math.sin(t * 0.5 + u.phase) * 0.15) - tile.rotation.x) * k;
    tile.rotation.y += ((isFocus ? Math.sin(t) * 0.15 : u.homeRot.y) - tile.rotation.y) * k;
    tile.rotation.z += ((isFocus ? 0 : u.homeRot.z) - tile.rotation.z) * k;
    u.glow.material.color.copy(isFocus ? col2 : col1); u.glow.material.opacity = 0.18 + u.active * 0.9;
  });
  // card
  const wantCard = state === 'work' ? 1 : 0; cardScale += (wantCard - cardScale) * k;
  card.scale.setScalar(Math.max(0.001, cardScale));
  card.position.set(tipL.x - 0.05, tipL.y + 0.12, tipL.z + 0.25); card.rotation.set(0, -0.25 + Math.sin(t * 0.6) * 0.05, 0.06);
  canvas.style.opacity = String(1 - cur.dim * 0.65);
  const sp = tipPos.clone().project(camera);
  bgMat.uniforms.uFocus.value.lerp(new THREE.Vector2(sp.x * 0.5 + 0.5, sp.y * 0.5 + 0.5), k);
  bgMat.uniforms.uA.value.copy(col1); bgMat.uniforms.uB.value.copy(col2); bgMat.uniforms.uAspect.value = camera.aspect; bgMat.uniforms.uDim.value = cur.dim;
  if (location.search.includes('nopost')) renderer.render(scene, camera); else composer.render();
}
ready.then(() => { resize(); document.documentElement.classList.add('stage-ready'); frame(); }).catch(() => document.documentElement.classList.add('no-webgl'));

window.__stage = {setState, drawCard, pause: v => { running = !v; }};
if (location.search.includes('debug')) window.__dbg = {step: (n = 60) => { for (let i = 0; i < n; i++) tick(1 / 60); }, THREE, renderer, scene, camera, composer, hand, tiles, cur, want, rig, bones, target};
window.dispatchEvent(new Event('stage-ready'));

// ---------- pose photo shoot (dev only): ?shoot=<state> renders the hand alone for the realistic-hand pipeline ----------
const SHOOT = new URLSearchParams(location.search).get('shoot');
if (SHOOT) ready.then(() => {
  running = false;
  const W = 1024, H = 1280;
  renderer.setPixelRatio(1); renderer.setSize(W, H, false); canvas.style.width = W / 2 + 'px'; canvas.style.height = H / 2 + 'px';
  camera.aspect = W / H; camera.fov = 30; camera.updateProjectionMatrix(); composer.setSize(W, H);
  tileRoot.visible = false; beamRoot.visible = false; card.visible = false; tipGlow.visible = false; bg.visible = false; bloom.enabled = false;
  rim.color.set(0xffd9c7); tipLight.intensity = 0;
  renderer.setClearColor(0x2b2b30, 1);
  setState(SHOOT);
  for (let i = 0; i < 400; i++) { updateRig(1 / 60); for (const key of ['rx', 'ry', 'rz']) cur[key] += (want[key] - cur[key]) * 0.1; }
  hand.scale.setScalar(1); hand.rotation.set(cur.rx, cur.ry, cur.rz); world.scale.setScalar(1); world.position.set(0, 0, 0);
  hand.position.set(0, 0, 0); hand.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(hand, true); const c = box.getCenter(new THREE.Vector3());
  hand.position.sub(c); hand.updateMatrixWorld(true);
  const size = box.getSize(new THREE.Vector3()); const fit = Math.max(size.y, size.x * H / W) * 1.18;
  camera.position.set(0, 0, fit / (2 * Math.tan(THREE.MathUtils.degToRad(15)))); camera.lookAt(0, 0, 0);
  composer.render();
  const shot = canvas.toDataURL('image/png');
  const tip = new THREE.Vector3(); tipBone.getWorldPosition(tip); const p = tip.clone().project(camera);
  const wrist = new THREE.Vector3(); bones.wrist.getWorldPosition(wrist); const pw = wrist.clone().project(camera);
  // silhouette mask
  const old = skin; const white = new THREE.MeshBasicMaterial({color: 0xffffff});
  hand.traverse(o => { if (o.isMesh) o.material = white; }); renderer.setClearColor(0x000000, 1);
  scene.environment = null; renderer.toneMapping = THREE.NoToneMapping; renderer.render(scene, camera);
  const mask = canvas.toDataURL('image/png');
  hand.traverse(o => { if (o.isMesh) o.material = old; });
  window.__shot = {shot, mask, tip: [(p.x + 1) / 2 * W, (1 - p.y) / 2 * H], wrist: [(pw.x + 1) / 2 * W, (1 - pw.y) / 2 * H], camZ: camera.position.z, fit, W, H};
});
