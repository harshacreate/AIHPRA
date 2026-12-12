// A parallel-transport-style tube frame follows a (2,3) torus knot.
// Surface normals, fluting and two colored studio lights give the shell its depth.
const TAU = Math.PI * 2;
const norm = (v) => {
  const d = Math.hypot(...v) || 1;
  return v.map((x) => x / d);
};
const cross = (a, b) => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
];
const spine = (t) => {
  let r = 1.02 + 0.41 * Math.cos(3 * t);
  return [r * Math.cos(2 * t), r * Math.sin(2 * t), 0.73 * Math.sin(3 * t)];
};
const vertexShader =
  "attribute vec3 p,n; attribute vec2 uv; varying vec3 vn; varying vec2 vu; uniform float t,tilt,aspect,zoom; void main(){float a=-0.8+tilt;float b=0.27+t;mat3 X=mat3(1.,0.,0.,0.,cos(a),sin(a),0.,-sin(a),cos(a));mat3 Y=mat3(cos(b),0.,-sin(b),0.,1.,0.,sin(b),0.,cos(b));mat3 Z=mat3(.92,.39,0.,-.39,.92,0.,0.,0.,1.);vec3 q=Z*Y*X*p;vn=Z*Y*X*n;vu=uv;float d=4.9-q.z;gl_Position=vec4(q.x*zoom/aspect,q.y*zoom,-q.z*.68,d);}";
const fragmentShader =
  "precision mediump float;varying vec3 vn; varying vec2 vu; void main(){vec3 n=normalize(vn);float l=max(0.,dot(n,normalize(vec3(-.5,.9,.75))));float rim=pow(1.-abs(n.z),2.4);float shine=pow(max(0.,dot(n,normalize(vec3(-.35,.57,.91)))),15.);float shine2=pow(max(0.,dot(n,normalize(vec3(.75,-.25,.8)))),10.);float rib=.5+.5*cos(6.283185*(vu.x*110.+vu.y*1.));float cut=smoothstep(.10,.8,rib);vec3 base=mix(vec3(.115,.070,.27),vec3(.64,.51,.94),l);base*=.70+.30*cut;base+=vec3(.56,.47,.52)*shine*cut+vec3(.22,.32,.41)*shine2+vec3(.22,.17,.39)*rim;gl_FragColor=vec4(base,1.);}";
function shell() {
  const values = [],
    indices = [],
    segments = 660,
    sides = 40;
  for (let i = 0; i <= segments; i++) {
    const t = (TAU * i) / segments,
      p = spine(t),
      next = spine(t + 0.001),
      prev = spine(t - 0.001);
    const tangent = norm(next.map((x, k) => x - prev[k])),
      u = norm(cross(tangent, [0, 0, 1])),
      v = cross(tangent, u);
    for (let j = 0; j <= sides; j++) {
      const a = (TAU * j) / sides;
      const n = u.map((x, k) => x * Math.cos(a) + v[k] * Math.sin(a));
      const r = 0.307 + 0.014 * Math.cos(t * 110 + a);
      values.push(
        ...p.map((x, k) => x + n[k] * r),
        ...n,
        i / segments,
        j / sides,
      );
      if (i < segments && j < sides) {
        const k = i * (sides + 1) + j;
        indices.push(
          k,
          k + 1,
          k + sides + 1,
          k + 1,
          k + sides + 2,
          k + sides + 1,
        );
      }
    }
  }
  return [new Float32Array(values), new Uint16Array(indices)];
}
export function sculpture(canvas, button, icon) {
  const gl = canvas.getContext("webgl", {
    alpha: true,
    antialias: true,
    preserveDrawingBuffer: false,
  });
  if (!gl) {
    canvas.hidden = true;
    button.hidden = true;
    return () => {};
  }
  const shader = (kind, src) => {
    const s = gl.createShader(kind);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS))
      throw Error("Shader compilation failed");
    return s;
  };
  const program = gl.createProgram();
  gl.attachShader(program, shader(gl.VERTEX_SHADER, vertexShader));
  gl.attachShader(program, shader(gl.FRAGMENT_SHADER, fragmentShader));
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    canvas.hidden = true;
    button.hidden = true;
    return () => {};
  }
  gl.useProgram(program);
  const [vertices, indices] = shell();
  const vb = gl.createBuffer(),
    ib = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, vb);
  gl.bufferData(gl.ARRAY_BUFFER, vertices, gl.STATIC_DRAW);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, indices, gl.STATIC_DRAW);
  for (const [name, n, offset] of [
    ["p", 3, 0],
    ["n", 3, 12],
    ["uv", 2, 24],
  ]) {
    const loc = gl.getAttribLocation(program, name);
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, n, gl.FLOAT, false, 32, offset);
  }
  const uniform = Object.fromEntries(
    ["t", "tilt", "aspect", "zoom"].map((n) => [
      n,
      gl.getUniformLocation(program, n),
    ]),
  );
  gl.enable(gl.DEPTH_TEST);
  gl.clearColor(0, 0, 0, 0);
  canvas.parentElement.classList.add("rendered");
  let spin = !matchMedia("(prefers-reduced-motion: reduce)").matches,
    turn = 0.04,
    tilt = 0,
    manual = 0,
    id = 0,
    last = 0,
    visible = true;
  function draw(now) {
    cancelAnimationFrame(id);
    const ratio = Math.min(devicePixelRatio || 1, 2),
      w = Math.max(1, Math.round(canvas.clientWidth * ratio)),
      h = Math.max(1, Math.round(canvas.clientHeight * ratio));
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
    if (spin && visible && !document.hidden)
      turn += Math.min((now - last) / 1000, 0.05) * 0.105;
    last = now;
    gl.viewport(0, 0, w, h);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.uniform1f(uniform.t, turn + manual);
    gl.uniform1f(uniform.tilt, tilt);
    gl.uniform1f(uniform.aspect, w / h);
    gl.uniform1f(uniform.zoom, Math.min(2.32, (2.45 * w) / h));
    gl.drawElements(gl.TRIANGLES, indices.length, gl.UNSIGNED_SHORT, 0);
    if (spin && visible && !document.hidden) id = requestAnimationFrame(draw);
  }
  const refresh = () => draw(performance.now());
  function label() {
    button.innerHTML = icon(spin ? "pause" : "play", 13);
    button.setAttribute(
      "aria-label",
      spin ? "Pause sculpture" : "Rotate sculpture",
    );
    button.title = button.getAttribute("aria-label");
  }
  label();
  button.onclick = () => {
    spin = !spin;
    label();
    refresh();
  };
  canvas.onpointermove = (e) => {
    if (e.pointerType === "mouse" || e.buttons) {
      const b = canvas.getBoundingClientRect();
      manual = ((e.clientX - b.left) / b.width - 0.5) * 0.45;
      tilt = ((e.clientY - b.top) / b.height - 0.5) * 0.3;
      refresh();
    }
  };
  const observer = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    refresh();
  });
  observer.observe(canvas);
  const resize = new ResizeObserver(refresh);
  resize.observe(canvas);
  document.addEventListener("visibilitychange", refresh);
  refresh();
  return () => {
    cancelAnimationFrame(id);
    observer.disconnect();
    resize.disconnect();
    document.removeEventListener("visibilitychange", refresh);
    gl.getExtension("WEBGL_lose_context")?.loseContext();
  };
}
