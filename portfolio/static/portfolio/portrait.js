// The portrait as a field of particles: they assemble on load, part around the cursor,
// then unfold into a rolling landscape as the page scrolls. Reads the photo set in the admin.
(() => {
  const VERT = `
attribute vec2 uv; attribute vec3 col; attribute vec3 rnd;
uniform float uTime, uIntro, uMorph, uScale, uAspect, uPx, uFit; uniform vec2 uMouse, uShift; uniform float uForce, uCut, uBurst; uniform vec2 uHit;
varying vec3 vCol; varying float vA;
void main(){
  float lum = dot(col, vec3(.3,.59,.11));
  vec3 face = vec3((uv.x-.5)*uFit + uShift.x, (.5-uv.y)*uFit + uShift.y, lum*.35);
  face.xy += .0022*vec2(sin(uTime*1.3+rnd.x*40.), cos(uTime*1.1+rnd.y*40.));
  vec2 away = face.xy - uMouse; float near = exp(-dot(away,away)*16.) * uForce;
  face.xy += normalize(away+1e-4) * near * .13 * (.4+rnd.z);
  face.z += near * .5 * rnd.x;
  // click: a ring of particles is thrown out from the point that was hit
  vec2 out2 = face.xy - uHit; float ring = length(out2) - uBurst*2.6;
  float wave = exp(-ring*ring*26.) * (1.-smoothstep(.35,1.3,uBurst)) * step(.0001,uBurst);
  face.xy += normalize(out2+1e-4) * wave * .22 * (.3+rnd.x);
  face.z += wave * .9 * rnd.y;
  vec3 cloud = vec3((rnd.xy-.5)*vec2(5.*uAspect,5.), (rnd.z-.5)*4.);
  float a = smoothstep(rnd.x*.45, rnd.x*.45+.55, uIntro);
  vec3 p = mix(cloud, face, a);
  float zz = uv.y*7.; float xx = (uv.x-.5)*(6.+5.*uAspect);
  vec3 land = vec3(xx, -.95 + .22*sin(xx*1.1+uTime*.5) + .2*sin(zz*1.4-uTime*.7+xx*.5), 1.7-zz);
  float m = smoothstep(rnd.y*.35, rnd.y*.35+.65, uMorph);
  p = mix(p, land, m);
  p.y += sin(m*3.1416)*(rnd.z-.35)*1.3;
  float d = 3.2 - p.z;
  gl_Position = vec4(p.x*2.2/uAspect, p.y*2.2, (d-3.)*.1, d);
  vec2 q = abs(uv-.5)*2.;
  float body = smoothstep(.05,.3,lum) * (1.-smoothstep(.3,.95,q.x)) * (1.-smoothstep(.75,1.,q.y));
  body *= mix(1., smoothstep(.0,.05, col.r-col.b-uCut), step(-.5,uCut));
  float size = mix(body*(.45+lum*.75), .42, m);
  gl_PointSize = max(uScale*size*3.2/d*mix(1.5,1.,a), 0.);
  vec3 lit = pow(col, vec3(.82))*1.18;
  vCol = mix(lit, mix(vec3(.55,.66,.78), vec3(1.,.71,.18), step(.86,rnd.x)), m*.9);
  vA = mix(.25+.75*a, .55, m) * smoothstep(8.5,3.,d) * smoothstep(.3,.9,d) * mix(step(.02,body),1.,m);
}`;
  const FRAG = `precision mediump float; varying vec3 vCol; varying float vA;
void main(){ float r=length(gl_PointCoord-.5); float a=smoothstep(.5,.4,r)*vA; if(a<.01) discard; gl_FragColor=vec4(vCol*a,a); }`;

  function program(gl) {
    const p = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, FRAG]]) {
      const s = gl.createShader(type);
      gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    return p;
  }

  function sample(img, n) {
    const c = document.createElement('canvas'); c.width = c.height = n;
    const x = c.getContext('2d', { willReadFrequently: true });
    const side = Math.min(img.naturalWidth, img.naturalHeight);
    x.drawImage(img, (img.naturalWidth - side) / 2, (img.naturalHeight - side) / 2, side, side, 0, 0, n, n);
    const px = x.getImageData(0, 0, n, n).data;
    const out = new Float32Array(n * n * 8);
    // Shuffled, so that drawing only the first part still covers the whole face.
    const order = Uint32Array.from({ length: n * n }, (_, i) => i);
    for (let i = order.length - 1; i > 0; i--) { const j = Math.random() * (i + 1) | 0; [order[i], order[j]] = [order[j], order[i]]; }
    for (let k = 0; k < n * n; k++) {
      const i = order[k];
      out.set([(i % n + .5) / n, (Math.floor(i / n) + .5) / n, px[i * 4] / 255, px[i * 4 + 1] / 255, px[i * 4 + 2] / 255,
        Math.random(), Math.random(), Math.random()], k * 8);
    }
    return out;
  }

  // Warmth (red minus blue) separates skin from a neutral or cool backdrop.
  // Returns the threshold, or -1 when the photo gives no clear separation.
  function backdrop(data) {
    let edge = 0, edges = 0, mid = 0, mids = 0;
    for (let i = 0; i < data.length; i += 8) {
      const x = Math.abs(data[i] - .5), y = data[i + 1], warm = data[i + 2] - data[i + 4];
      if (x > .42 && y < .5) { edge += warm; edges++; } else if (x < .12 && y > .3 && y < .6) { mid += warm; mids++; }
    }
    edge /= edges; mid /= mids;
    return mid - edge > .1 ? Math.max(edge + .02, 0) : -1;
  }

  window.createPortrait = async (canvas, img) => {
    await img.decode();
    const gl = canvas.getContext('webgl', { alpha: true, antialias: false, premultipliedAlpha: true });
    if (!gl) throw new Error('WebGL indisponible');
    const small = innerWidth < 768;
    const n = small ? 190 : 310;
    const data = sample(img, n);
    const p = program(gl); gl.useProgram(p);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    const cut = backdrop(data);
    [['uv', 2, 0], ['col', 3, 8], ['rnd', 3, 20]].forEach(([name, size, off]) => {
      const l = gl.getAttribLocation(p, name);
      gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, size, gl.FLOAT, false, 32, off);
    });
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    const u = new Proxy({}, { get: (t, k) => t[k] ??= gl.getUniformLocation(p, k) });

    const state = { intro: 0, morph: 0, force: 0, mx: 9, my: 9, visible: true };
    let count = n * n, frames = 0, since = 0;
    let tx = 9, ty = 9, aspect = 1, fit = 2, shift = [0, 0], w = 0, h = 0;
    const resize = () => {
      const r = canvas.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 1.75);
      if (r.width === w && r.height === h) return;
      w = r.width; h = r.height;
      canvas.width = w * dpr; canvas.height = h * dpr;
      gl.viewport(0, 0, canvas.width, canvas.height);
      aspect = w / h;
      const narrow = w < 768;
      fit = narrow ? Math.min(2.9 * aspect * 1.25, 1.95) : 2.6; // world units; the view is about 2.9 high
      shift = narrow ? [0, .52] : [0, .14];
      gl.uniform1f(u.uAspect, aspect); gl.uniform1f(u.uFit, fit); gl.uniform2f(u.uShift, ...shift);
      scale();
    };
    const scale = () => gl.uniform1f(u.uScale, fit / 2.9 * canvas.height / n * 1.3 * Math.sqrt(n * n / count));
    // Slow device: draw fewer, larger particles.
    const adapt = () => {
      const now = performance.now();
      if (!frames++) since = now;
      if (frames < 40) return;
      if ((now - since) / frames > 32 && count > n * n * .4) { count = count * .7 | 0; scale(); }
      frames = 0;
    };
    gl.uniform1f(u.uCut, cut);
    resize(); addEventListener('resize', resize);
    let hitAt = -1e9;
    canvas.closest('.opening').addEventListener('pointerdown', e => {
      hitAt = performance.now();
      gl.uniform2f(u.uHit, (e.clientX / w * 2 - 1) * aspect * 1.4, (1 - e.clientY / h * 2) * 1.4);
    });
    addEventListener('pointermove', e => {
      if (e.pointerType === 'touch') return;
      tx = (e.clientX / w * 2 - 1) * aspect * 1.4; ty = (1 - e.clientY / h * 2) * 1.4;
      if (state.force === 0) { state.mx = tx; state.my = ty; }
      state.force = 1;
    });
    const t0 = performance.now();
    const draw = () => {
      if (state.visible && !document.hidden) {
        adapt();
        state.mx += (tx - state.mx) * .12; state.my += (ty - state.my) * .12;
        gl.uniform1f(u.uTime, (performance.now() - t0) / 1000);
        gl.uniform1f(u.uIntro, state.intro); gl.uniform1f(u.uMorph, state.morph);
        gl.uniform1f(u.uBurst, Math.min((performance.now() - hitAt) / 1100, 2));
        gl.uniform1f(u.uForce, state.force); gl.uniform2f(u.uMouse, state.mx, state.my);
        gl.clear(gl.COLOR_BUFFER_BIT); gl.drawArrays(gl.POINTS, 0, count);
      } else frames = 0;
      requestAnimationFrame(draw);
    };
    draw();
    return state;
  };
})();
