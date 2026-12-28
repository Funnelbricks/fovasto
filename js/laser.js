/* The Fovasto laser: a WebGL plate that gets engraved, plus one spark layer for the whole page.
   Plate = material + text mask. The mask is revealed behind a moving front, so a pass costs no per-frame drawing. */
(() => {
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- sparks: one fixed canvas, only running while there are particles ---------- */
  const sparks = (() => {
    if (calm) return () => {};
    const c = document.createElement('canvas'), g = c.getContext('2d');
    c.className = 'sparks'; c.setAttribute('aria-hidden', 'true');
    document.body.append(c);
    let ps = [], on = false, last = 0;
    const size = () => { c.width = innerWidth; c.height = innerHeight; };
    size(); addEventListener('resize', size);
    const tick = t => {
      const dt = Math.min(.04, (t - last) / 1000); last = t;
      g.clearRect(0, 0, c.width, c.height);
      g.globalCompositeOperation = 'lighter'; g.lineCap = 'round';
      ps = ps.filter(p => (p.life -= dt) > 0);
      for (const p of ps) {
        const ox = p.x, oy = p.y;
        p.vy += 900 * dt; p.x += p.vx * dt; p.y += p.vy * dt;
        const a = p.life / p.max;
        g.strokeStyle = a > .6 ? `rgba(235,250,255,${a})` : `rgba(40,160,255,${a})`;
        g.lineWidth = p.w * a + .3;
        g.beginPath(); g.moveTo(ox - p.vx * .012, oy - p.vy * .012); g.lineTo(p.x, p.y); g.stroke();
      }
      if (ps.length) requestAnimationFrame(tick); else { on = false; g.clearRect(0, 0, c.width, c.height); }
    };
    return (x, y, n = 3, power = 1) => {
      if (ps.length > 260 || y < -50 || y > innerHeight + 50) return;
      for (let i = 0; i < n; i++) {
        const a = -Math.PI * Math.random(), v = (120 + Math.random() * 420) * power, max = .25 + Math.random() * .5;
        ps.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, life: max, max, w: 1 + Math.random() * 1.6 });
      }
      if (!on) { on = true; last = performance.now(); requestAnimationFrame(tick); }
    };
  })();

  /* ---------- shader ---------- */
  const VS = 'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}';
  const FS = `precision highp float;
uniform vec2 uRes,uLight,uBeam;uniform sampler2D uMask,uDyn,uTex;uniform float uProg,uRows,uSplit,uMat,uOn;
float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
float front(vec2 q){return uProg*uRows-step(uSplit,q.y)*(uRows-1.);}
float depth(vec2 q){float f=front(q);
 return max(texture2D(uMask,q).r*smoothstep(0.,.003,f-q.x),texture2D(uDyn,q).r);}
void main(){
 vec2 px=vec2(gl_FragCoord.x,uRes.y-gl_FragCoord.y),p=px/uRes;float asp=uRes.x/uRes.y;
 vec2 L=vec2((uLight.x-p.x)*asp,uLight.y-p.y);
 float d=depth(p);vec2 e=1.4/uRes,e2=3.6/uRes;
 vec2 g=vec2(depth(p+vec2(e.x,0.))-depth(p-vec2(e.x,0.)),depth(p+vec2(0.,e.y))-depth(p-vec2(0.,e.y)))*.65
       +vec2(depth(p+vec2(e2.x,0.))-depth(p-vec2(e2.x,0.)),depth(p+vec2(0.,e2.y))-depth(p-vec2(0.,e2.y)))*.35;
 vec3 base,cut;float raster=.93+.07*sin(px.y*2.1),gr=hash(px);
 float spot=exp(-dot(L,L)*1.6);
 if(uMat<.5){
  float br=noise(vec2(px.x*.006,px.y*1.3))*.6+noise(vec2(px.x*.03,px.y*2.7))*.4;
  float sheen=exp(-pow(L.x*1.25,2.))*(.55+.45*exp(-L.y*L.y*1.2));
  base=mix(vec3(.028,.036,.05),vec3(.075,.092,.118),br)+vec3(.02,.12,.32)*spot*.95+vec3(.16,.21,.27)*sheen*(.3+.7*br)*.5;
  cut=mix(vec3(.7,.75,.81),vec3(1.,1.,1.),clamp(sheen*.8+.25*br,0.,1.))*raster*(.94+.06*gr);
 }else if(uMat<2.5){
  vec2 q=p-.5;float ta=1024./576.;q*=asp>ta?vec2(1.,ta/asp):vec2(asp/ta,1.);
  base=texture2D(uTex,q+.5).rgb*(.62+.75*spot);
  cut=base*(uMat<1.5?.16:.2)*(.85+.3*gr)*raster+vec3(.012,.006,.002);
 }else{
  float sweep=smoothstep(.02,.0,abs(fract((p.x*asp-p.y*.55+uLight.x*.35)*.42)-.5)-.16);
  base=mix(vec3(.012,.03,.07),vec3(.02,.2,.5),spot*.85+.12)+vec3(.09,.13,.18)*sweep*.55;
  cut=vec3(.84,.92,1.)*(.74+.2*gr)*(.8+.3*spot);
 }
 vec3 col=mix(base,cut,d);
 float bevel=dot(g,normalize(-L+vec2(.0001)));
 col+=vec3(.75,.88,1.)*max(-bevel,0.)*(uMat<.5?.35:.5);col*=1.-.75*max(bevel,0.);
 float f=front(p)-p.x,on=texture2D(uMask,p).r*step(0.,f)*uOn;
 float h=max(on*exp(-f*15.),texture2D(uDyn,p).g);
 col+=vec3(.02,.42,1.)*h*1.25+vec3(.55,.9,1.)*pow(h,3.)*1.3+vec3(1.)*pow(h,12.)*.9;
 vec2 b=vec2((uBeam.x-p.x)*asp,uBeam.y-p.y);float bd=dot(b,b);
 col+=uOn*(vec3(.02,.3,.85)*exp(-bd*38.)*.55+vec3(.6,.9,1.)*exp(-bd*2600.));
 vec2 v=p-.5;col*=1.-dot(v,v)*.55;
 gl_FragColor=vec4(col+(gr-.5)*.012,1.);}`;

  const MAT = { metaal: 0, hout: 1, leer: 2, glas: 3 };

  class Plate {
    /* layout(ctx, w, h, dpr) draws white text and returns {rows, split}: rows are engraved one after another */
    constructor(canvas, { layout, material = 'metaal', head = null, heal = 0, speed = 4.2, draw = true, park = null }) {
      Object.assign(this, { canvas, layout, head, heal, speed, park });
      this.prog = calm ? 1 : 0; this.running = false; this.visible = false; this.beam = [0, .5]; this.light = [.5, .4];
      this.want = [.5, .4]; this.headPos = null; this.hover = false; this.strokes = 0; this.dirty = true;
      const gl = this.gl = canvas.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'high-performance' });
      if (!gl) return;
      const pr = this.pr = gl.createProgram(), sh = (t, src) => { const o = gl.createShader(t); gl.shaderSource(o, src); gl.compileShader(o); gl.attachShader(pr, o); };
      sh(gl.VERTEX_SHADER, VS); sh(gl.FRAGMENT_SHADER, FS); gl.bindAttribLocation(pr, 0, 'a'); gl.linkProgram(pr);
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      this.tex = [0, 1, 2].map(i => { const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t);
        for (const [k, v] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([60, 40, 30, 255])); return t; });
      this.mask = document.createElement('canvas'); this.dyn = document.createElement('canvas');
      this.images = {};
      this.setMaterial(material);
      this.resize();
      new ResizeObserver(() => this.resize()).observe(canvas);
      new IntersectionObserver(es => { this.visible = es[0].isIntersecting; if (this.visible) this.wake(); }).observe(canvas);
      if (draw) this.pointer();
      this.ok = true;
      /* a cold compile takes up to a second on Windows: let the driver do it off the main thread, ask only when it is done */
      const ext = gl.getExtension('KHR_parallel_shader_compile');
      const poll = () => ext && !gl.getProgramParameter(pr, ext.COMPLETION_STATUS_KHR) ? setTimeout(poll, 30) : this.link();
      poll();
    }
    link() {
      const { gl, pr } = this, box = this.canvas.parentElement;
      if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) { console.warn(gl.getProgramInfoLog(pr)); box.classList.remove('gl'); box.classList.add('nogl'); return; }
      gl.useProgram(pr);
      this.u = {}; for (const n of ['uRes', 'uLight', 'uBeam', 'uMask', 'uDyn', 'uTex', 'uProg', 'uRows', 'uSplit', 'uMat', 'uOn']) this.u[n] = gl.getUniformLocation(pr, n);
      gl.uniform1i(this.u.uMask, 0); gl.uniform1i(this.u.uDyn, 1); gl.uniform1i(this.u.uTex, 2);
      this.wake();
    }
    upload(i, src) { const gl = this.gl; gl.activeTexture(gl.TEXTURE0 + i); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src); }
    setMaterial(m) {
      this.material = m; const url = this.canvas.dataset[m];
      if (url) {
        const im = this.images[m] ||= Object.assign(new Image(), { src: url });
        const put = () => { if (this.material === m) { this.upload(2, im); this.wake(); } };
        im.complete && im.naturalWidth ? put() : im.addEventListener('load', put, { once: true });
      }
      this.wake();
    }
    resize() {
      const r = this.canvas.getBoundingClientRect(); if (!r.width) return;
      const k = Math.min(devicePixelRatio || 1, 1.75, 2200 / r.width), w = Math.round(r.width * k), h = Math.round(r.height * k);
      this.k = k;
      if (w !== this.canvas.width || h !== this.canvas.height) {
        this.canvas.width = this.mask.width = w; this.canvas.height = this.mask.height = h;
        this.dyn.width = Math.round(w / 2); this.dyn.height = Math.round(h / 2);
        const g = this.dyn.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, w, h); this.upload(1, this.dyn);
      }
      this.text();
    }
    text() {
      const { width: w, height: h } = this.mask, g = this.mask.getContext('2d', { willReadFrequently: true });
      g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#000'; g.fillRect(0, 0, w, h); g.fillStyle = '#fff';
      const { rows = 1, split = 2 } = this.layout(g, w, h, this.k) || {};
      this.rows = rows; this.split = split;
      this.upload(0, this.mask);
      /* where is there ink per column: the beam only fires on letters */
      const N = this.cols = 240, d = g.getImageData(0, 0, w, h).data; this.ink = [];
      for (let r = 0; r < rows; r++) for (let c = 0; c < N; c++) {
        const x = Math.min(w - 1, Math.round((c + .5) / N * w)), ys = [];
        const a = r ? Math.round(split * h) : 0, b = rows > 1 && !r ? Math.round(split * h) : h;
        for (let y = a; y < b; y += 4) if (d[(y * w + x) * 4] > 128) ys.push(y / h);
        this.ink.push(ys);
      }
      this.wake();
    }
    engrave() { if (!this.gl) return; this.prog = calm ? 1 : 0; this.running = !calm; this.wake(); }
    clear() { const g = this.dyn.getContext('2d'); g.globalCompositeOperation = 'source-over'; g.fillStyle = '#000'; g.fillRect(0, 0, this.dyn.width, this.dyn.height); this.upload(1, this.dyn); this.wake(); }
    pointer() {
      const box = this.canvas.parentElement; let prev = null;
      const at = e => { const r = this.canvas.getBoundingClientRect(); return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height]; };
      box.addEventListener('pointermove', e => {
        const p = at(e); this.want = p; this.hover = true; this.wake();
        if (calm || e.target.closest('a,button,input,label')) { prev = null; return; }
        if (prev && !this.running) {
          const g = this.dyn.getContext('2d'), W = this.dyn.width, H = this.dyn.height;
          g.globalCompositeOperation = 'lighter'; g.strokeStyle = '#ff0'; g.lineCap = 'round'; g.lineWidth = Math.max(1.5, 1.7 * this.k);
          g.beginPath(); g.moveTo(prev[0] * W, prev[1] * H); g.lineTo(p[0] * W, p[1] * H); g.stroke();
          this.strokes = 1; this.beam = p; this.fire = 6; sparks(e.clientX, e.clientY, 2, .7);
        }
        prev = p;
      });
      box.addEventListener('pointerleave', () => { this.hover = false; prev = null; this.want = [.5, .4]; this.wake(); });
      box.addEventListener('pointerdown', e => { prev = at(e); });
    }
    wake() { if (this.u && this.visible && !this.raf) { this.t = performance.now(); this.raf = requestAnimationFrame(t => this.frame(t)); } }
    frame(t) {
      this.raf = 0; const dt = Math.min(.05, (t - this.t) / 1000); this.t = t; const gl = this.gl, u = this.u;
      let busy = this.running || this.hover;
      if (this.running) {
        this.prog += dt / (this.speed * this.rows);
        const s = Math.min(this.prog, .9999) * this.rows, row = Math.floor(s), x = s - row, ys = this.ink[row * this.cols + Math.floor(x * this.cols)] || [];
        this.beamOn = ys.length > 0;
        const y = ys.length ? ys[Math.random() * ys.length | 0] : this.beam[1];
        this.beam = [x, y]; this.want = [x, y];
        const mid = ys.length ? (ys[0] + ys[ys.length - 1]) / 2 + Math.sin(t / 38) * (ys[ys.length - 1] - ys[0]) * .32 : (this.headPos || [0, .5])[1];
        this.aim = [x, mid];
        if (this.beamOn) { const r = this.canvas.getBoundingClientRect(); sparks(r.left + x * r.width, r.top + y * r.height, 3); }
        if (this.prog >= 1) { this.prog = 1; this.running = false; this.done?.(); }
      } else {
        this.beamOn = this.fire > 0; if (this.fire) this.fire--;
        this.aim = this.hover ? this.want : this.park;
      }
      /* free strokes: heat (green) cools fast, on the hero the groove (red) closes slowly */
      if (this.strokes > .002) {
        const g = this.dyn.getContext('2d'); g.globalCompositeOperation = 'multiply';
        const r = this.heal && (this.n = (this.n | 0) + 1) % 4 === 0 ? 255 - this.heal : 255; g.fillStyle = `rgb(${r},238,255)`; g.fillRect(0, 0, this.dyn.width, this.dyn.height);
        this.upload(1, this.dyn); this.strokes *= this.heal ? .985 : .95; busy = true;
        if (this.heal && this.strokes <= .002) this.clear();  /* 8-bit multiply never quite reaches zero */
      }
      for (const i of [0, 1]) this.light[i] += (this.want[i] - this.light[i]) * Math.min(1, dt * 3.4);
      if (Math.abs(this.want[0] - this.light[0]) + Math.abs(this.want[1] - this.light[1]) > .002) busy = true;
      if (this.head && this.aim) {
        const h = this.headPos ||= [...this.aim], s = Math.min(1, dt * (this.running ? 22 : this.hover ? 18 : 3));
        h[0] += (this.aim[0] - h[0]) * s; h[1] += (this.aim[1] - h[1]) * s;
        this.head.style.transform = `translate3d(${h[0] * this.canvas.clientWidth}px,${h[1] * this.canvas.clientHeight}px,0)`;
        if (Math.abs(this.aim[0] - h[0]) + Math.abs(this.aim[1] - h[1]) > .001) busy = true;
      }
      gl.viewport(0, 0, this.canvas.width, this.canvas.height);
      gl.uniform2f(u.uRes, this.canvas.width, this.canvas.height); gl.uniform2f(u.uLight, ...this.light); gl.uniform2f(u.uBeam, ...this.beam);
      /* after the pass the front runs on, so the last letters cool down too */
      if (!this.running && this.prog >= 1 && (this.cool = (this.cool ?? 0) + dt) < 1.6) busy = true;
      if (this.running) this.cool = 0;
      gl.uniform1f(u.uProg, this.prog + (this.running || calm ? 0 : Math.min(this.cool ?? 1, 1.6) * .3));
      gl.uniform1f(u.uRows, this.rows); gl.uniform1f(u.uSplit, this.split); gl.uniform1f(u.uMat, MAT[this.material]);
      gl.uniform1f(u.uOn, this.running || this.beamOn ? 1 : (!calm && this.cool < 1.6 ? 1 : 0));
      if (!this.running && !this.beamOn) gl.uniform2f(u.uBeam, -9, -9);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      if (busy && this.visible) this.raf = requestAnimationFrame(t2 => this.frame(t2));
    }
  }
  window.Laser = { Plate, sparks, calm };
})();
