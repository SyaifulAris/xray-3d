// Enjin X-ray: tebal tisu dikira daripada permukaan tertutup (jumlah belakang tolak depan) kemudian ditukar kepada filem (Beer–Lambert).
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { MeshoptDecoder as D } from 'meshoptimizer/decoder';
const W = 256, ROW = 6;
const VERT = `precision highp float; precision highp int; precision highp sampler2D;
in vec4 aP; in vec4 aB; uniform sampler2D tS; uniform vec3 uLo, uV; uniform float uSpan, uBreath, uTime; uniform vec2 uBeat; uniform float uHeart;
uniform vec4 uJ[5]; uniform vec3 uU[5];
flat out vec4 f0, f1; out vec3 vN; out float vZ; out vec3 vL;
vec4 S(int i,int r){ return texelFetch(tS, ivec2(i%${W}, (i/${W})*${ROW}+r), 0); }
vec3 rot(vec3 v, vec3 k, float a){ float c=cos(a),s=sin(a); return v*c+cross(k,v)*s+k*dot(k,v)*(1.-c); }
vec3 qr(vec4 q, vec3 v){ return v+2.*cross(q.xyz, cross(q.xyz,v)+q.w*v); }
void main(){
  int id=int(aP.w*65535.+.5); vec4 s0=S(id,0), q=S(id,1), s2=S(id,2), s3=S(id,3), s4=S(id,4), s5=S(id,5);
  vec3 p=uLo+aP.xyz*uSpan, n=normalize(vec3(aB.x>127.?aB.x-256.:aB.x, aB.y>127.?aB.y-256.:aB.y, aB.z>127.?aB.z-256.:aB.z)+1e-4); vL=p;
  int t=int(s5.x+.5), L=int(s5.z+.5); float a=uBreath;
  if(t==1){ p=vec3(.02,1.29,.04)+(p-vec3(.02,1.29,.04))*(1.-.07*uBeat.y*uHeart); }
  else if(t==2){ p=vec3(0.,1.30,.02)+(p-vec3(0.,1.30,.02))*(1.-.06*uBeat.x*uHeart); }
  if(t==3){ float b=clamp((1.33-p.y)/.15,0.,1.); vec2 c=vec2(p.x>0.?.066:-.066,.0); p.y-=a*.020*b*b*1.0; p.x+=a*(p.x-c.x*.3)*.045; p.z+=a*p.z*.06; }
  else if(t==4||t==1||t==2){ p.y-=a*(t==4?.018:.008); }
  else if(t==5){ float r=length(p.xz/vec2(.13,.09)); p.y-=a*.019*(1.-smoothstep(.35,1.05,r)); }
  else if(t==9){ float w=smoothstep(-.05,.10,p.z); p.x+=p.x*.035*a*w; p.z+=.010*a*w; p.y+=.006*a*w; }
  p=s2.xyz+qr(q,p-s2.xyz)+s0.xyz; n=qr(q,n);
  if(L>0 && uJ[L].w!=0.){ float w=uJ[L].w*aB.w/255.; p=uJ[L].xyz+rot(p-uJ[L].xyz,uU[L],w); n=rot(n,uU[L],w); }
  vN=n; f0=vec4(s2.w*s0.w, s3.w*s0.w, s4.w, s5.y); f1=vec4(s4.rgb, dot(s3.xyz-cameraPosition,uV));
  vZ=dot(p-cameraPosition,uV); gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
}`;
const FRAG = `precision highp float; precision highp int; flat in vec4 f0,f1; in vec3 vN; in float vZ; in vec3 vL; uniform vec3 uV; uniform vec2 uSlab;
layout(location=0) out vec4 o0; layout(location=1) out vec4 o1;
float h(vec3 p){ p=fract(p*.3183+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float ns(vec3 x){ vec3 i=floor(x),f=fract(x); f=f*f*(3.-2.*f); return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z); }
void main(){
  float s=gl_FrontFacing?-1.:1.; float z=clamp(vZ,uSlab.x,uSlab.y), r=clamp(f1.w,uSlab.x,uSlab.y);
  float d=s*(z-r)*100.; float in_=step(uSlab.x,vZ)*step(vZ,uSlab.y); float c=max(abs(dot(normalize(vN),uV)),.10);
  float sh=f0.y; if(sh>.004) sh*=.55+.9*ns(vL*620.); float a=d*f0.x+in_*sh/c;
  o0=vec4(a, f0.z>.5? d+in_*.05/c : 0., f0.w>.5? d+in_*.03/c : 0., 1.); o1=vec4(f1.rgb*(d*abs(f0.x)+in_*sh/c), d*abs(f0.x)+in_*sh/c);
}`;
const QV = `out vec2 u; void main(){ u=position.xy*.5+.5; gl_Position=vec4(position.xy,0.,1.); }`;
const FILM = `precision highp float; in vec2 u; out vec4 o; uniform sampler2D tA,tB,tCA,tCB; uniform vec2 uPx,uWinA,uWinB; uniform float uWipe,uTint,uInv,uHi,uPath,uGrain,uGam,uAsp; uniform vec3 uHiC,uPathC;
float g(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
void main(){
  bool B=u.x>uWipe; vec3 a=vec3(0.); vec4 c=vec4(0.);
  for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++){ float w=(i==0?.5:.25)*(j==0?.5:.25); vec2 q=u+vec2(i,j)*uPx*.7; if(B){ a+=w*texture(tB,q).rgb; } else { a+=w*texture(tA,q).rgb; } if(uTint>.01) c+=w*(B?texture(tCB,q):texture(tCA,q)); }
  vec2 w=B?uWinB:uWinA; float x=clamp((a.r-w.x)/max(w.y-w.x,.02),0.,1.25); x=1.-exp(-pow(x,uGam)*1.75); x=clamp(x/.90,0.,1.); 
  vec3 film=mix(vec3(.012,.020,.034),vec3(.93,.965,.985),x);
  if(uTint>.01){ vec3 t=c.rgb/max(c.a,1e-3); t=clamp(t,0.,1.2); film=mix(film, (t*1.15+.12)*(.05+x*1.05), uTint*.92*smoothstep(.0,.05,c.a)); }
  if(uInv>.5) film=vec3(.93,.965,.985)+vec3(.012,.020,.034)-film;
  if(uHi>.01){ float k=1.-exp(-max(0.,a.g)*.55); film=mix(film, uHiC*(.35+.75*x), k*uHi*.72); }
  if(uPath>.01){ float k=1.-exp(-max(0.,a.b)*.8); film=mix(film, uPathC*(.45+.65*x), k*uPath*.2); }
  film+=(g(u*vec2(1931.,1277.))-.5)*uGrain; o=vec4(film,1.);
}`;
const AVG = `precision highp float; in vec2 u; out vec4 o; uniform sampler2D tA; void main(){ o=vec4(texture(tA,u).r,0.,0.,1.); }`;

export class Enjin {
  constructor(canvas) {
    this.cv = canvas; this.r = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance' }); this.r.outputColorSpace = THREE.LinearSRGBColorSpace; this.r.autoClear = false;
    const gl = this.gl = this.r.getContext(); if (!gl.getExtension('EXT_color_buffer_float') && !gl.getExtension('EXT_color_buffer_half_float')) throw Error('float'); this.fl = gl.getExtension('EXT_color_buffer_float') && gl.getExtension('EXT_float_blend') ? THREE.FloatType : THREE.HalfFloatType; gl.getExtension('OES_texture_float_linear'); this.lin = this.fl === THREE.HalfFloatType || !!gl.getExtension('OES_texture_float_linear');
    this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, -6, 6); this.cam.position.set(0, .87, 2); this.ctl = new OrbitControls(this.cam, canvas); Object.assign(this.ctl, { enableDamping: true, dampingFactor: .14, rotateSpeed: .8, zoomToCursor: true, minZoom: .6, maxZoom: 14 }); this.ctl.target.set(0, .87, 0);
    this.ctl.addEventListener('change', () => { this.need = true; this.gerakPada = performance.now(); }); this.ctl.addEventListener('start', () => { this.tw = null; this.onDrag?.(); });
    this.wipe = 0; this.dua = false; this.F = {}; this.half = .9; this.inset = { l: 0, r: 0, t: 0, b: 0 }; this.auto = false; this.nafas = 0; this.degup = 0; this.t = 0; this.fase = 0; this.wA = [0, 5]; this.wB = [0, 5]; this.level = 0; this.width = 1; this.need = true; this.last = 0; this.wAt = 0; this.skala = 1; this.slab = [0, 1]; this.loop = this.loop.bind(this);
    const t = () => new THREE.WebGLRenderTarget(4, 4, { count: 2, type: this.fl, format: THREE.RGBAFormat, depthBuffer: false, minFilter: this.lin ? THREE.LinearFilter : THREE.NearestFilter, magFilter: this.lin ? THREE.LinearFilter : THREE.NearestFilter, generateMipmaps: false }); this.rA = t(); this.rB = t(); this.mini = new THREE.WebGLRenderTarget(40, 40, { type: THREE.FloatType, format: THREE.RGBAFormat, depthBuffer: false });
    this.sc = { A: new THREE.Scene(), B: new THREE.Scene() }; const q = new THREE.PlaneGeometry(2, 2); this.qc = new THREE.OrthographicCamera(); const V = x => ({ value: x });
    this.film = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: QV, fragmentShader: FILM, depthTest: false, uniforms: { tA: V(this.rA.textures[0]), tB: V(this.rB.textures[0]), tCA: V(this.rA.textures[1]), tCB: V(this.rB.textures[1]), uPx: V(new THREE.Vector2()), uWinA: V(new THREE.Vector2(0, 5)), uWinB: V(new THREE.Vector2(0, 5)), uWipe: V(0), uTint: V(0), uInv: V(0), uHi: V(1), uPath: V(0), uGrain: V(.022), uGam: V(1.12), uAsp: V(1), uHiC: V(new THREE.Color(.33, .80, 1)), uPathC: V(new THREE.Color(1, .40, .22)) } });
    this.qf = new THREE.Mesh(q, this.film); this.avg = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: QV, fragmentShader: AVG, depthTest: false, uniforms: { tA: V(null) } }); this.qa = new THREE.Mesh(q, this.avg); this.qf.frustumCulled = this.qa.frustumCulled = false; this.s1 = new THREE.Scene(); this.s1.add(this.qf); this.s2 = new THREE.Scene(); this.s2.add(this.qa);
    canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); this.lost = 1; }); canvas.addEventListener('webglcontextrestored', () => location.reload());
  }
  init(M, warna) {
    this.M = M; const n = this.N = M.parts.length, H = Math.ceil(n / W) * ROW; const J = ['ull', 'ulr', 'lll', 'llr'], v = a => new THREE.Vector3(...a); this.uJ = [new THREE.Vector4(), ...J.map(j => new THREE.Vector4(...M.rig[j].p, 0))]; this.uUax = [new THREE.Vector3(1, 0, 0), ...J.map(j => v(M.rig[j].u))];
    const common = this.U = { uLo: { value: v(M.lo) }, uSpan: { value: M.span }, uV: { value: new THREE.Vector3(0, 0, -1) }, uBreath: { value: 0 }, uTime: { value: 0 }, uBeat: { value: new THREE.Vector2() }, uHeart: { value: 0 }, uJ: { value: this.uJ }, uU: { value: this.uUax }, uSlab: { value: new THREE.Vector2(-9, 9) } };
    this.st = {}; for (const s of ['A', 'B']) {
      const d = new Float32Array(W * H * 4), tx = new THREE.DataTexture(d, W, H, THREE.RGBAFormat, THREE.FloatType); const S = this.st[s] = { d, tx, a: new Float32Array(n), to: new Float32Array(n), dirty: true, idx: true };
      M.parts.forEach((p, i) => { d.set([0, 0, 0, 0], this.at(i, 0)); d.set([0, 0, 0, 1], this.at(i, 1)); d.set([0, 0, 0, p.mu], this.at(i, 2)); d.set([...p.c, p.sh], this.at(i, 3)); d.set([...warna(p), 0], this.at(i, 4)); d.set([p.t, p.kes && p.k === 'penyakit' ? 1 : 0, p.limb, 0], this.at(i, 5)); });
      S.mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: FRAG, side: THREE.DoubleSide, depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor, uniforms: { ...common, tS: { value: tx } } });
    }
    requestAnimationFrame(this.loop);
  }
  at(i, r) { return ((i / W | 0) * ROW + r) * W * 4 + (i % W) * 4; }
  async muat(f, prog) {
    if (this.F[f]) return this.F[f].p; const F = this.F[f] = {}; return F.p = (async () => {
      const m = this.M.files[f], res = await fetch('data/' + f + '.bin'); if (!res.ok) throw Error(f); const b = new Uint8Array(await res.arrayBuffer()); await D.ready;
      const P = new Uint8Array(m.nv * 8), B = new Uint8Array(m.nv * 4), I = new Uint8Array(m.ni * 4); D.decodeGltfBuffer(P, m.nv, 8, b.subarray(0, m.a), 'ATTRIBUTES'); D.decodeGltfBuffer(B, m.nv, 4, b.subarray(m.a, m.a + m.b), 'ATTRIBUTES'); D.decodeGltfBuffer(I, m.ni, 4, b.subarray(m.a + m.b), 'TRIANGLES');
      F.P = new Uint16Array(P.buffer); F.I = new Uint32Array(I.buffer); F.parts = []; this.M.parts.forEach((p, i) => { if (p.f === f) F.parts.push(i); }); const aP = new THREE.BufferAttribute(F.P, 4, true), aB = new THREE.BufferAttribute(B, 4); F.m = {};
      for (const s of ['A', 'B']) { const g = new THREE.BufferGeometry(); g.setAttribute('aP', aP); g.setAttribute('aB', aB); g.setIndex(new THREE.BufferAttribute(new Uint32Array(f === 'kes' ? 3 : m.ni), 1)); g.setDrawRange(0, 0); const o = F.m[s] = new THREE.Mesh(g, this.st[s].mat); o.frustumCulled = false; this.sc[s].add(o); this.st[s].idx = true; } F.ok = 1; this.need = true; prog?.(f);
    })().catch(e => { delete this.F[f]; throw e; });
  }
  /** sasaran kelegapan setiap bahagian bagi keadaan A (normal) atau B (kes) */
  papar(s, i, a) { this.st[s].to[i] = a; }
  set(s, i, r, k, v) { const S = this.st[s], q = this.at(i, r) + k; if (S.d[q] !== v) { S.d[q] = v; S.dirty = true; } }
  alih(s, i, t, q, c) { const S = this.st[s]; let k = this.at(i, 0); S.d[k] = t[0]; S.d[k + 1] = t[1]; S.d[k + 2] = t[2]; S.d.set(q, this.at(i, 1)); S.d.set(c, this.at(i, 2)); S.dirty = true; }
  snap() { for (const s of ['A', 'B']) { const S = this.st[s]; S.to.forEach((x, i) => { if (S.a[i] !== x) { S.a[i] = x; S.d[this.at(i, 0) + 3] = x; S.dirty = S.idx = true; } }); } this.need = true; this.wAt = 0; }
  bina(s) {
    const S = this.st[s]; for (const f in this.F) { const F = this.F[f]; if (!F.ok) continue; let n = 0; for (const i of F.parts) if (S.a[i] > .004) n += this.M.parts[i].i[1]; const g = F.m[s].geometry; if (g.index.count < n) { g.setIndex(new THREE.BufferAttribute(new Uint32Array(n), 1)); } const A = g.index; let k = 0; for (const i of F.parts) if (S.a[i] > .004) { const [o, c] = this.M.parts[i].i; A.array.set(F.I.subarray(o, o + c), k); k += c; } if (k) { A.clearUpdateRanges(); A.addUpdateRange(0, k); A.needsUpdate = true; } g.setDrawRange(0, k); F.m[s].visible = k > 0; } S.idx = false;
  }
  saiz() { const w = this.cv.clientWidth, h = this.cv.clientHeight; if (!w || !h) return; this.w = w; this.h = h; this.r.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); this.r.setSize(w, h, false); this.lebar(); }
  lebar() { const { w, h, inset: I } = this; if (!w) return; const uh = Math.max(80, h - I.t - I.b), uw = Math.max(80, w - I.l - I.r), s = Math.max(this.half / uh, (this.halfW ?? this.half * .6) / uw); this.cam.left = -s * w; this.cam.right = s * w; this.cam.top = s * h; this.cam.bottom = -s * h; const ox = (I.r - I.l) / 2, oy = (I.b - I.t) / 2; this.cam.setViewOffset(w, h, ox, oy, w, h); this.cam.updateProjectionMatrix(); this.need = true; }
  /** pusat c, separuh tinggi/lebar (m), azimut & dongakan (darjah) */
  pandang(c, hh, hw, az, el, ms = 650) {
    const a = az * Math.PI / 180, e = el * Math.PI / 180, V = new THREE.Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)); const s0 = new THREE.Spherical().setFromVector3(this.cam.position.clone().sub(this.ctl.target)), s1 = new THREE.Spherical().setFromVector3(V); let dt = s1.theta - s0.theta; dt = Math.atan2(Math.sin(dt), Math.cos(dt));
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) ms = 1; this.tw = { t0: performance.now(), ms, c0: this.ctl.target.clone(), c1: new THREE.Vector3(...c), s0, th: dt, ph: s1.phi - s0.phi, h0: this.half, h1: hh, w0: this.halfW ?? hw, w1: hw, z0: this.cam.zoom }; this.need = true;
  }
  sinar() { this.cam.updateMatrixWorld(); return this.cam.getWorldDirection(new THREE.Vector3()); }
  render(kasar) {
    for (const s of ['A', 'B']) { const S = this.st[s]; if (S.idx) this.bina(s); if (S.dirty) { S.tx.needsUpdate = true; S.dirty = false; } }
    const V = this.sinar(); this.U.uV.value.copy(V); const z0 = this.ctl.target.clone().sub(this.cam.position).dot(V), R = this.tebal ?? .2; this.U.uSlab.value.set(this.slab[0] <= .001 ? -9 : z0 - R + 2 * R * this.slab[0], this.slab[1] >= .999 ? 9 : z0 - R + 2 * R * this.slab[1]);
    const pr = this.r.getPixelRatio() * (kasar ? .62 : 1), w = Math.max(2, Math.round(this.w * pr)), h = Math.max(2, Math.round(this.h * pr)); const both = this.dua && this.wipe > .001 && this.wipe < .999, onlyB = this.dua && this.wipe <= .001;
    for (const [s, rt, on] of [['A', this.rA, !onlyB], ['B', this.rB, both || onlyB]]) { if (!on) continue; if (rt.width !== w || rt.height !== h) rt.setSize(w, h); this.r.setRenderTarget(rt); this.r.setClearColor(0, 0); this.r.clear(); this.r.render(this.sc[s], this.cam); }
    const U = this.film.uniforms; U.tA.value = this.rA.textures[0]; U.tCA.value = this.rA.textures[1]; U.uPx.value.set(1 / w, 1 / h); U.uWipe.value = this.dua ? this.wipe : 2;
    const now = performance.now(); if (now - this.wAt > (this.wAt ? 140 : 0)) { this.wAt = now; if (!onlyB) this.dedah(this.rA, this.wA); if (both || onlyB) this.dedah(this.rB, this.wB); if (both) { const l = (this.wA[2] + this.wB[2]) / 2, h_ = (this.wA[3] + this.wB[3]) / 2; this.wA[2] = this.wB[2] = l; this.wA[3] = this.wB[3] = h_; } }
    for (const [q, u] of [[this.wA, U.uWinA], [this.wB, U.uWinB]]) { if (q[2] === undefined) continue; const k = this.terus || !q[4] ? 1 : .35; q[0] += (q[2] - q[0]) * k; q[1] += (q[3] - q[1]) * k; q[4] = 1; if (Math.abs(q[2] - q[0]) + Math.abs(q[3] - q[1]) > .01) this.need2 = true; const c = (q[0] + q[1]) / 2 - this.level * (q[1] - q[0]) * .5, d = (q[1] - q[0]) / 2 * this.width; u.value.set(c - d, c + d); }
    this.r.setRenderTarget(null); this.r.render(this.s1, this.qc); this.onFrame?.();
  }
  dedah(rt, q) { // pendedahan automatik daripada taburan sebenar
    this.avg.uniforms.tA.value = rt.textures[0]; this.r.setRenderTarget(this.mini); this.r.clear(); this.r.render(this.s2, this.qc); const b = this.px ??= new Float32Array(40 * 40 * 4); this.r.readRenderTargetPixels(this.mini, 0, 0, 40, 40, b); const x0 = Math.floor(40 * this.inset.l / this.w), x1 = Math.ceil(40 * (1 - this.inset.r / this.w)), y0 = Math.floor(40 * this.inset.b / this.h), y1 = Math.ceil(40 * (1 - this.inset.t / this.h)); const v = []; for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const a = b[(y * 40 + x) * 4]; if (a > .12) v.push(a); } if (v.length < 6) { q[2] ??= 0; q[3] ??= 3; return; } v.sort((a, b) => a - b); const P = k => v[Math.min(v.length - 1, Math.floor(k * v.length))]; let l = P(this.pb ?? .08), h = P(.975); if (h - l < h * .25) l = h * .75; if (h - l < .12) h = l + .12; q[2] = Math.max(0, l - (h - l) * .06); q[3] = h + (h - l) * .02;
  }
  skrin(c) { const v = new THREE.Vector3(...c).project(this.cam); return [(v.x * .5 + .5) * this.w, (-v.y * .5 + .5) * this.h]; }
  /** pusat bahagian selepas pergerakan kes */
  pos(s, i, c = this.M.parts[i].c) { const d = this.st[s].d, a = this.at(i, 0), b = this.at(i, 1), e = this.at(i, 2); const p = new THREE.Vector3(...c), v = new THREE.Vector3(d[e], d[e + 1], d[e + 2]), q = new THREE.Quaternion(d[b], d[b + 1], d[b + 2], d[b + 3]); p.sub(v).applyQuaternion(q).add(v); p.x += d[a]; p.y += d[a + 1]; p.z += d[a + 2]; return p.toArray(); }
  /** semua struktur yang dilalui sinar pada piksel (x,y), dari depan ke belakang */
  pick(x, y) {
    const s = this.dua && x / this.w > this.wipe ? 'B' : 'A', S = this.st[s], M = this.M; const V = this.sinar(), nd = new THREE.Vector3(x / this.w * 2 - 1, 1 - y / this.h * 2, 0).unproject(this.cam); const out = []; const k = M.span / 65535, sl = this.U.uSlab.value, z0 = this.cam.position.dot(V);
    for (const f in this.F) { const F = this.F[f]; if (!F.ok) continue; for (const i of F.parts) {
      if (S.a[i] < .05) continue; const p = M.parts[i], b = this.at(i, 1), a = this.at(i, 0), e = this.at(i, 2); const q = new THREE.Quaternion(S.d[b], S.d[b + 1], S.d[b + 2], S.d[b + 3]).invert(), pv = new THREE.Vector3(S.d[e], S.d[e + 1], S.d[e + 2]); let o = nd.clone(), dir = V.clone(); o.x -= S.d[a]; o.y -= S.d[a + 1]; o.z -= S.d[a + 2]; o.sub(pv).applyQuaternion(q).add(pv); dir.applyQuaternion(q);
      const L = p.limb, ang = L ? this.uJ[L].w * (p.k === 'badan' || p.k === 'otot' ? 0 : 1) : 0; if (ang && (p.c[1] < this.uJ[L].y - .01)) { const jp = new THREE.Vector3(this.uJ[L].x, this.uJ[L].y, this.uJ[L].z); o.sub(jp).applyAxisAngle(this.uUax[L], -ang).add(jp); dir.applyAxisAngle(this.uUax[L], -ang); }
      const cx = p.c[0] - o.x, cy = p.c[1] - o.y, cz = p.c[2] - o.z, tb = cx * dir.x + cy * dir.y + cz * dir.z; if (cx * cx + cy * cy + cz * cz - tb * tb > p.r * p.r) continue;
      let sum = 0, mn = 1e9, mx = -1e9, n = 0; const P = F.P, I = F.I, [st, ct] = p.i, lo = M.lo;
      for (let t = st; t < st + ct; t += 3) { const A = I[t] * 4, B = I[t + 1] * 4, C = I[t + 2] * 4; const ax = lo[0] + P[A] * k - o.x, ay = lo[1] + P[A + 1] * k - o.y, az = lo[2] + P[A + 2] * k - o.z; const e1x = (P[B] - P[A]) * k, e1y = (P[B + 1] - P[A + 1]) * k, e1z = (P[B + 2] - P[A + 2]) * k, e2x = (P[C] - P[A]) * k, e2y = (P[C + 1] - P[A + 1]) * k, e2z = (P[C + 2] - P[A + 2]) * k; const hx = dir.y * e2z - dir.z * e2y, hy = dir.z * e2x - dir.x * e2z, hz = dir.x * e2y - dir.y * e2x, dt = e1x * hx + e1y * hy + e1z * hz; if (Math.abs(dt) < 1e-14) continue; const u = -(ax * hx + ay * hy + az * hz) / dt; if (u < 0 || u > 1) continue; const sx = -ax, sy = -ay, sz = -az, qx = sy * e1z - sz * e1y, qy = sz * e1x - sx * e1z, qz = sx * e1y - sy * e1x, v = (dir.x * qx + dir.y * qy + dir.z * qz) / dt; if (v < 0 || u + v > 1) continue; const d = (e2x * qx + e2y * qy + e2z * qz) / dt; sum += dt > 0 ? -d : d; mn = Math.min(mn, d); mx = Math.max(mx, d); n++; }
      if (!n) continue; const z = nd.dot(V) + (mn + mx) / 2 - z0; if (z < sl.x || z > sl.y) continue; const th = n % 2 ? mx - mn : Math.abs(sum); if (th > .0004) out.push({ i, d: mn, t: th });
    } } return { s, list: out.sort((a, b) => a.d - b.d) };
  }
  loop(now) {
    requestAnimationFrame(this.loop); const dt = Math.min(.05, (now - this.last) / 1000 || 0); this.last = now; if (this.lost || document.hidden || !this.w) return;
    if (this.tw) { const T = this.tw, k = Math.min(1, (now - T.t0) / T.ms), e = 1 - (1 - k) ** 3; const s = T.s0.clone(); s.theta += T.th * e; s.phi += T.ph * e; s.radius = 2; s.makeSafe(); this.ctl.target.lerpVectors(T.c0, T.c1, e); this.cam.position.setFromSpherical(s).add(this.ctl.target); this.half = T.h0 + (T.h1 - T.h0) * e; this.halfW = T.w0 + (T.w1 - T.w0) * e; this.cam.zoom = T.z0 + (1 - T.z0) * e; this.cam.lookAt(this.ctl.target); this.lebar(); this.gerakPada = now; if (k >= 1) { this.tw = null; this.gerakPada = 0; } }
    this.ctl.enabled = !this.tw; this.ctl.autoRotate = this.auto; this.ctl.autoRotateSpeed = 3; if (!this.tw) this.ctl.update(dt);
    let hidup = this.auto; const ap = 1 - Math.exp(-dt * 9);
    for (const s of ['A', 'B']) { const S = this.st[s]; let m = 0; for (let i = 0; i < this.N; i++) { const g = S.to[i] - S.a[i]; if (g === 0) continue; const o = S.a[i], v = Math.abs(g) < .02 ? S.to[i] : o + g * ap; S.a[i] = v; S.d[this.at(i, 0) + 3] = v; if ((o > .004) !== (v > .004)) S.idx = true; m = 1; } if (m) { S.dirty = true; hidup = true; } if (S.dirty) this.need = true; }
    const U = this.U; if (this.degup || U.uHeart.value > .01) { U.uHeart.value += ((this.degup ? 1 : 0) - U.uHeart.value) * ap; this.fase = (this.fase + dt * 1.2) % 1; const b = this.fase, g = (c, w) => Math.exp(-((((b - c + 1.5) % 1 - .5) / w) ** 2)); U.uBeat.value.set(g(.1, .07), g(.34, .11)); hidup = true; }
    if (this.nafasAuto) { this.t += dt; this.nafas = .5 - .5 * Math.cos(this.t * 2 * Math.PI / 4.5); this.onNafas?.(this.nafas); hidup = true; } if (Math.abs(U.uBreath.value - this.nafas) > .002) { U.uBreath.value += (this.nafas - U.uBreath.value) * Math.min(1, dt * 14); hidup = true; }
    if (hidup) this.need = true; const kasar = hidup && !this.halus || now - (this.gerakPada || 0) < 170; if (this.wasK && !kasar) this.need = true;
    if (this.need || this.need2) { this.need = this.need2 = false; this.wasK = kasar; this.render(kasar && this.r.getPixelRatio() > 1); }
  }
}
