/* Zero-dependency Interactive WebGL2 3D Explorer for phiarchitect/palladio (Orders & Monuments) */
(() => {
  "use strict";

  const PALETTE_SWATCHES = [
    [0.36, 0.60, 0.82],
    [0.44, 0.72, 0.60],
    [0.86, 0.82, 0.72],
    [0.94, 0.68, 0.22],
    [0.76, 0.48, 0.86],
    [0.88, 0.44, 0.48],
    [0.92, 0.58, 0.34],
    [0.48, 0.76, 0.88],
    [0.84, 0.74, 0.42],
  ];

  const CLAY_COLOR = [0.84, 0.83, 0.81];

  const VS_SOLID = `#version 300 es
    precision highp float;
    layout(location = 0) in vec3 aPos;
    layout(location = 1) in vec3 aNrm;
    uniform mat4 uMVP;
    uniform vec3 uOffset;
    out vec3 vNrm;
    out vec3 vWorldPos;
    void main() {
      vec3 p = aPos + uOffset;
      vWorldPos = p;
      vNrm = aNrm;
      gl_Position = uMVP * vec4(p, 1.0);
    }
  `;

  const FS_SOLID = `#version 300 es
    precision highp float;
    in vec3 vNrm;
    in vec3 vWorldPos;
    uniform vec3 uColor;
    uniform vec3 uCamPos;
    uniform float uAlpha;
    out vec4 outColor;
    void main() {
      vec3 N = normalize(vNrm);
      if (!gl_FrontFacing) N = -N;
      vec3 V = normalize(uCamPos - vWorldPos);
      vec3 Lkey = normalize(vec3(0.46, -0.70, 0.54));
      vec3 Lfill = normalize(vec3(-0.65, -0.35, 0.30));
      vec3 Lrim = normalize(vec3(-0.25, 0.85, 0.45));
      float dKey = max(dot(N, Lkey), 0.0);
      float dFill = max(dot(N, Lfill), 0.0);
      float dRim = max(dot(N, Lrim), 0.0);
      float hemi = 0.5 * (N.z + 1.0);
      vec3 H = normalize(Lkey + V);
      float spec = pow(max(dot(N, H), 0.0), 28.0) * 0.14;
      vec3 lit = uColor * (
        vec3(0.24, 0.24, 0.27) +
        vec3(0.74, 0.70, 0.62) * dKey +
        vec3(0.16, 0.20, 0.25) * dFill +
        vec3(0.14, 0.15, 0.18) * dRim +
        vec3(0.08, 0.09, 0.11) * hemi
      ) + vec3(spec);
      outColor = vec4(clamp(lit, 0.0, 1.0), uAlpha);
    }
  `;

  const VS_EDGE = `#version 300 es
    precision highp float;
    layout(location = 0) in vec3 aPos;
    uniform mat4 uMVP;
    uniform vec3 uOffset;
    void main() {
      vec4 clip = uMVP * vec4(aPos + uOffset, 1.0);
      clip.z -= 0.0005 * clip.w;
      gl_Position = clip;
    }
  `;

  const FS_EDGE = `#version 300 es
    precision highp float;
    uniform vec4 uEdgeColor;
    out vec4 outColor;
    void main() {
      outColor = uEdgeColor;
    }
  `;

  function compileShader(gl, type, src) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      throw new Error(gl.getShaderInfoLog(sh) || "Shader compile error");
    }
    return sh;
  }

  function createProgram(gl, vsSrc, fsSrc) {
    const p = gl.createProgram();
    gl.attachShader(p, compileShader(gl, gl.VERTEX_SHADER, vsSrc));
    gl.attachShader(p, compileShader(gl, gl.FRAGMENT_SHADER, fsSrc));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) {
      throw new Error(gl.getProgramInfoLog(p) || "Program link error");
    }
    return p;
  }

  function mat4Perspective(fovRad, aspect, near, far) {
    const f = 1.0 / Math.tan(fovRad / 2);
    const nf = 1.0 / (near - far);
    return new Float32Array([
      f / aspect, 0, 0, 0,
      0, f, 0, 0,
      0, 0, (far + near) * nf, -1,
      0, 0, 2 * far * near * nf, 0,
    ]);
  }

  function mat4LookAt(eye, target, up) {
    let zx = eye[0] - target[0], zy = eye[1] - target[1], zz = eye[2] - target[2];
    const zlen = Math.hypot(zx, zy, zz) || 1;
    zx /= zlen; zy /= zlen; zz /= zlen;
    let xx = up[1] * zz - up[2] * zy;
    let xy = up[2] * zx - up[0] * zz;
    let xz = up[0] * zy - up[1] * zx;
    const xlen = Math.hypot(xx, xy, xz) || 1;
    xx /= xlen; xy /= xlen; xz /= xlen;
    const yx = zy * xz - zz * xy;
    const yy = zz * xx - zx * xz;
    const yz = zx * xy - zy * xx;
    return new Float32Array([
      xx, yx, zx, 0,
      xy, yy, zy, 0,
      xz, yz, zz, 0,
      -(xx * eye[0] + xy * eye[1] + xz * eye[2]),
      -(yx * eye[0] + yy * eye[1] + yz * eye[2]),
      -(zx * eye[0] + zy * eye[1] + zz * eye[2]),
      1,
    ]);
  }

  function mat4Mul(a, b) {
    const out = new Float32Array(16);
    for (let col = 0; col < 4; col++) {
      for (let row = 0; row < 4; row++) {
        out[col * 4 + row] =
          a[row] * b[col * 4] +
          a[4 + row] * b[col * 4 + 1] +
          a[8 + row] * b[col * 4 + 2] +
          a[12 + row] * b[col * 4 + 3];
      }
    }
    return out;
  }

  function computeBounds(items, explodeFactor, explodeUnit) {
    let minX = Infinity, minY = Infinity, minZ = Infinity;
    let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;
    for (const c of items) {
      const dz = c.explode_step * explodeUnit * explodeFactor;
      minX = Math.min(minX, c.bounds.min[0]);
      minY = Math.min(minY, c.bounds.min[1]);
      minZ = Math.min(minZ, c.bounds.min[2] + dz);
      maxX = Math.max(maxX, c.bounds.max[0]);
      maxY = Math.max(maxY, c.bounds.max[1]);
      maxZ = Math.max(maxZ, c.bounds.max[2] + dz);
    }
    if (!isFinite(minX)) {
      return { cx: 0, cy: 0, cz: 5, radius: 10 };
    }
    const cx = 0.5 * (minX + maxX);
    const cy = 0.5 * (minY + maxY);
    const cz = 0.5 * (minZ + maxZ);
    const radius = Math.max(0.6, 0.5 * Math.hypot(maxX - minX, maxY - minY, maxZ - minZ));
    return { cx, cy, cz, radius };
  }

  async function mountViewer(rootEl) {
    const sceneUrl = rootEl.dataset.scene;
    if (!sceneUrl) return;

    rootEl.innerHTML = `<div style="padding:2rem;text-align:center;color:#9ba8bc;">Loading Palladio 3D architectural meshes…</div>`;
    let scene;
    try {
      const resp = await fetch(sceneUrl);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      scene = await resp.json();
    } catch (err) {
      rootEl.innerHTML = `<div style="padding:1.5rem;color:#f4a261;">Unable to load 3D scene (${err.message}). Rendered 3D studio plates and OBJ files remain available below.</div>`;
      return;
    }

    const isOrdersMulti = scene.mode === "five_orders_lineup";
    const isMonumentsMulti = scene.mode === "four_monuments_campus";
    const isMulti = isOrdersMulti || isMonumentsMulti;
    const isMonument = isMonumentsMulti || scene.mode === "single_monument";
    const totalTris = scene.components.reduce((acc, c) => acc + c.triangle_count, 0);

    const filterHtml = isOrdersMulti
      ? `<div>
           <div class="p3d-section-lbl">Filter Order</div>
           <div class="p3d-filter-pills">
             <button type="button" class="p3d-btn is-active" data-group-filter="all">All 5</button>
             <button type="button" class="p3d-btn" data-group-filter="tuscan">Tuscan</button>
             <button type="button" class="p3d-btn" data-group-filter="doric">Doric</button>
             <button type="button" class="p3d-btn" data-group-filter="ionic">Ionic</button>
             <button type="button" class="p3d-btn" data-group-filter="corinthian">Corinthian</button>
             <button type="button" class="p3d-btn" data-group-filter="composite">Composite</button>
           </div>
         </div>`
      : isMonumentsMulti
      ? `<div>
           <div class="p3d-section-lbl">Filter Monument</div>
           <div class="p3d-filter-pills">
             <button type="button" class="p3d-btn is-active" data-group-filter="all">All 4</button>
             <button type="button" class="p3d-btn" data-group-filter="la_rotonda">La Rotonda</button>
             <button type="button" class="p3d-btn" data-group-filter="basilica_serliana">Basilica Serliana</button>
             <button type="button" class="p3d-btn" data-group-filter="cismone_bridge">Cismone Bridge</button>
             <button type="button" class="p3d-btn" data-group-filter="pantheon_rome">Pantheon</button>
           </div>
         </div>`
      : "";

    const presetButtons = isMonument
      ? `<button type="button" class="p3d-btn is-active" data-preset="full">3/4 View</button>
         <button type="button" class="p3d-btn" data-preset="aerial">Aerial / Oculus</button>
         <button type="button" class="p3d-btn" data-preset="front">Front</button>
         <button type="button" class="p3d-btn" data-preset="side">Side</button>
         <button type="button" class="p3d-btn" data-preset="top">Plan</button>`
      : `<button type="button" class="p3d-btn is-active" data-preset="full">Full View</button>
         <button type="button" class="p3d-btn" data-preset="capital">Capital</button>
         <button type="button" class="p3d-btn" data-preset="entablature">Entablature</button>
         <button type="button" class="p3d-btn" data-preset="base">Pedestal &amp; Base</button>
         <button type="button" class="p3d-btn" data-preset="front">Front</button>
         <button type="button" class="p3d-btn" data-preset="top">Plan</button>`;

    rootEl.innerHTML = `
      <div class="p3d-toolbar">
        <div class="p3d-title-group">
          <span class="p3d-title">${scene.title}</span>
          <span class="p3d-subtitle">${scene.components.length} Watertight 3D Components · ${totalTris.toLocaleString()} Triangles · ${scene.subtitle}</span>
        </div>
        <div class="p3d-controls">${presetButtons}</div>
      </div>
      <div class="p3d-body">
        <div class="p3d-stage">
          <canvas class="p3d-canvas"></canvas>
          <div class="p3d-hud-bottom">
            <span class="p3d-hint">Drag to orbit · Shift-drag / Right-drag to pan · Scroll to zoom · Click component to isolate</span>
          </div>
        </div>
        <aside class="p3d-sidebar">
          <div class="p3d-slider-wrap">
            <div class="p3d-slider-hdr">
              <span class="p3d-section-lbl" style="margin:0;">Explode Components</span>
              <span class="p3d-explode-val">0%</span>
            </div>
            <input type="range" class="p3d-slider" min="0" max="100" step="1" value="0" />
          </div>
          <div>
            <div class="p3d-section-lbl">Shading Mode</div>
            <div class="p3d-shade-pills">
              <button type="button" class="p3d-btn is-active" data-shade="travertine">Stone</button>
              <button type="button" class="p3d-btn" data-shade="components">Parts</button>
              <button type="button" class="p3d-btn" data-shade="clay">Clay</button>
              <button type="button" class="p3d-btn" data-shade="wire">Wire</button>
            </div>
          </div>
          ${filterHtml}
          <div>
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
              <span class="p3d-section-lbl" style="margin:0;">3D Components</span>
              <button type="button" class="p3d-btn p3d-show-all" style="padding:2px 6px;font-size:0.68rem;">Show All</button>
            </div>
            <div class="p3d-comp-list"></div>
          </div>
        </aside>
      </div>
    `;

    const canvas = rootEl.querySelector(".p3d-canvas");
    const gl = canvas.getContext("webgl2", { antialias: true, alpha: false });
    if (!gl) {
      rootEl.querySelector(".p3d-stage").innerHTML =
        `<div style="padding:2rem;color:#f4a261;">WebGL2 is unavailable in this browser; see the studio plates and OBJ files below.</div>`;
      return;
    }

    const progSolid = createProgram(gl, VS_SOLID, FS_SOLID);
    const progEdge = createProgram(gl, VS_EDGE, FS_EDGE);

    const gpuItems = scene.components.map((comp) => {
      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);

      const posBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(comp.positions), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);

      const nrmBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, nrmBuf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(comp.normals), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(1);
      gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);

      const edgeVao = gl.createVertexArray();
      gl.bindVertexArray(edgeVao);
      const edgeBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, edgeBuf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(comp.edges), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);

      gl.bindVertexArray(null);
      return {
        comp,
        vao,
        vertCount: comp.positions.length / 3,
        edgeVao,
        edgeVertCount: comp.edges.length / 3,
        visible: true,
      };
    });

    const state = {
      yaw: isMonument ? -0.58 : isOrdersMulti ? -0.34 : -0.52,
      pitch: isMonument ? 0.36 : isOrdersMulti ? 0.16 : 0.22,
      dist: 24.0,
      target: [0, 0, 5.0],
      explode: 0.0,
      shade: "travertine",
      groupFilter: "all",
      isolatedCompName: null,
    };

    function activeItems() {
      return gpuItems.filter((item) => {
        if (!item.visible) return false;
        if (state.groupFilter !== "all" && item.comp.group !== state.groupFilter) return false;
        if (state.isolatedCompName && item.comp.name !== state.isolatedCompName) return false;
        return true;
      });
    }

    function frameItems(items, yaw, pitch, distScale = 2.05) {
      const b = computeBounds(
        items.map((x) => x.comp),
        state.explode,
        scene.explode_unit_m
      );
      state.target = [b.cx, b.cy, b.cz];
      state.dist = b.radius * distScale;
      if (typeof yaw === "number") state.yaw = yaw;
      if (typeof pitch === "number") state.pitch = pitch;
    }

    function applyPreset(name) {
      const pool = gpuItems.filter(
        (it) => state.groupFilter === "all" || it.comp.group === state.groupFilter
      );
      const isSingle = !isMulti || state.groupFilter !== "all";
      if (name === "full") {
        frameItems(
          pool,
          isMonument ? -0.58 : isSingle ? -0.52 : -0.34,
          isMonument ? 0.36 : isSingle ? 0.22 : 0.16,
          isSingle ? 2.05 : 1.75
        );
      } else if (name === "aerial") {
        frameItems(pool, -0.56, 0.86, 1.95);
      } else if (name === "side") {
        frameItems(pool, -Math.PI / 2, 0.08, 2.05);
      } else if (name === "capital") {
        const subset = pool.filter((it) => it.comp.name === "column_capital");
        frameItems(subset.length ? subset : pool, -0.56, 0.24, 2.35);
      } else if (name === "entablature") {
        const subset = pool.filter((it) =>
          ["column_capital", "architrave", "frieze", "cornice"].includes(it.comp.name)
        );
        frameItems(subset.length ? subset : pool, -0.55, 0.22, 2.2);
      } else if (name === "base") {
        const subset = pool.filter((it) =>
          ["pedestal_base", "pedestal_dado", "pedestal_cornice", "column_base"].includes(it.comp.name)
        );
        frameItems(subset.length ? subset : pool, -0.54, 0.24, 2.25);
      } else if (name === "front") {
        frameItems(pool, 0.0, 0.02, 2.05);
      } else if (name === "top") {
        frameItems(pool, 0.0, 1.48, 2.10);
      }
      requestDraw();
    }

    const compListEl = rootEl.querySelector(".p3d-comp-list");
    const hiddenNames = new Set();

    function rebuildCompList() {
      compListEl.innerHTML = "";
      const pool = gpuItems.filter(
        (it) => state.groupFilter === "all" || it.comp.group === state.groupFilter
      );
      const uniqueNames = [];
      const sampleByName = {};
      for (const item of pool) {
        if (!sampleByName[item.comp.name]) {
          uniqueNames.push(item.comp.name);
          sampleByName[item.comp.name] = item.comp;
        }
      }
      const topDown = uniqueNames.slice().reverse();
      for (const cname of topDown) {
        const c = sampleByName[cname];
        const rgb = PALETTE_SWATCHES[c.explode_step % PALETTE_SWATCHES.length];
        const cssCol = `rgb(${Math.round(rgb[0] * 255)}, ${Math.round(rgb[1] * 255)}, ${Math.round(rgb[2] * 255)})`;
        const isIso = state.isolatedCompName === cname;
        const isHidden = hiddenNames.has(cname);
        const row = document.createElement("div");
        row.className = "p3d-comp-row" + (isIso ? " is-isolated" : "");
        row.innerHTML = `
          <span class="p3d-swatch" style="background:${cssCol};"></span>
          <button type="button" class="p3d-comp-btn" title="Click to isolate ${c.title}">
            <span class="p3d-comp-name">${c.title}</span>
            <span class="p3d-comp-meta">${c.italian_name} · ${c.ifc_class}</span>
          </button>
          <button type="button" class="p3d-comp-eye${isHidden ? " is-off" : ""}" title="Toggle visibility">&#128065;</button>
        `;
        row.querySelector(".p3d-comp-btn").addEventListener("click", () => {
          state.isolatedCompName = isIso ? null : cname;
          if (state.isolatedCompName) {
            hiddenNames.delete(cname);
            gpuItems.forEach((it) => { if (it.comp.name === cname) it.visible = true; });
            const focused = activeItems();
            if (focused.length) frameItems(focused, -0.52, 0.24, 2.05);
          } else {
            applyPreset("full");
          }
          rebuildCompList();
          requestDraw();
        });
        row.querySelector(".p3d-comp-eye").addEventListener("click", () => {
          if (hiddenNames.has(cname)) {
            hiddenNames.delete(cname);
          } else {
            hiddenNames.add(cname);
            if (state.isolatedCompName === cname) state.isolatedCompName = null;
          }
          gpuItems.forEach((it) => {
            if (it.comp.name === cname) it.visible = !hiddenNames.has(cname);
          });
          rebuildCompList();
          requestDraw();
        });
        compListEl.appendChild(row);
      }
    }

    rootEl.querySelectorAll("[data-preset]").forEach((btn) => {
      btn.addEventListener("click", () => {
        rootEl.querySelectorAll("[data-preset]").forEach((b) => b.classList.remove("is-active"));
        btn.classList.add("is-active");
        state.isolatedCompName = null;
        rebuildCompList();
        applyPreset(btn.dataset.preset);
      });
    });

    const slider = rootEl.querySelector(".p3d-slider");
    const sliderVal = rootEl.querySelector(".p3d-explode-val");
    slider.addEventListener("input", () => {
      state.explode = parseFloat(slider.value) / 100.0;
      sliderVal.textContent = `${slider.value}%`;
      requestDraw();
    });

    rootEl.querySelectorAll("[data-shade]").forEach((btn) => {
      btn.addEventListener("click", () => {
        rootEl.querySelectorAll("[data-shade]").forEach((b) => b.classList.remove("is-active"));
        btn.classList.add("is-active");
        state.shade = btn.dataset.shade;
        requestDraw();
      });
    });

    rootEl.querySelectorAll("[data-group-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        rootEl.querySelectorAll("[data-group-filter]").forEach((b) => b.classList.remove("is-active"));
        btn.classList.add("is-active");
        state.groupFilter = btn.dataset.groupFilter;
        state.isolatedCompName = null;
        rebuildCompList();
        applyPreset("full");
      });
    });

    rootEl.querySelector(".p3d-show-all").addEventListener("click", () => {
      hiddenNames.clear();
      state.isolatedCompName = null;
      gpuItems.forEach((it) => { it.visible = true; });
      rebuildCompList();
      applyPreset("full");
    });

    let dragMode = null;
    let lastX = 0, lastY = 0;

    canvas.addEventListener("contextmenu", (e) => e.preventDefault());
    canvas.addEventListener("pointerdown", (e) => {
      canvas.setPointerCapture(e.pointerId);
      dragMode = e.button === 2 || e.shiftKey ? "pan" : "orbit";
      lastX = e.clientX;
      lastY = e.clientY;
    });
    canvas.addEventListener("pointermove", (e) => {
      if (!dragMode) return;
      const dx = e.clientX - lastX;
      const dy = e.clientY - lastY;
      lastX = e.clientX;
      lastY = e.clientY;
      if (dragMode === "orbit") {
        state.yaw -= dx * 0.008;
        state.pitch = Math.max(-1.42, Math.min(1.52, state.pitch + dy * 0.008));
      } else {
        const panScale = state.dist * 0.0014;
        const rx = Math.cos(state.yaw), ry = Math.sin(state.yaw);
        state.target[0] -= dx * rx * panScale;
        state.target[1] -= dx * ry * panScale;
        state.target[2] += dy * panScale;
      }
      requestDraw();
    });
    canvas.addEventListener("pointerup", () => { dragMode = null; });
    canvas.addEventListener("pointercancel", () => { dragMode = null; });
    canvas.addEventListener("wheel", (e) => {
      e.preventDefault();
      const factor = Math.exp(e.deltaY * 0.0012);
      state.dist = Math.max(0.8, Math.min(350.0, state.dist * factor));
      requestDraw();
    }, { passive: false });
    canvas.addEventListener("dblclick", () => applyPreset("full"));

    let rafPending = false;
    function requestDraw() {
      if (!rafPending) {
        rafPending = true;
        window.requestAnimationFrame(draw);
      }
    }

    function draw() {
      rafPending = false;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const cw = Math.max(200, Math.floor(canvas.clientWidth * dpr));
      const ch = Math.max(200, Math.floor(canvas.clientHeight * dpr));
      if (canvas.width !== cw || canvas.height !== ch) {
        canvas.width = cw;
        canvas.height = ch;
      }

      gl.viewport(0, 0, cw, ch);
      gl.clearColor(0.062, 0.078, 0.114, 1.0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);

      const cp = Math.cos(state.pitch);
      const eye = [
        state.target[0] + state.dist * Math.sin(state.yaw) * cp,
        state.target[1] - state.dist * Math.cos(state.yaw) * cp,
        state.target[2] + state.dist * Math.sin(state.pitch),
      ];
      const proj = mat4Perspective((38 * Math.PI) / 180, cw / ch, 0.15, 700.0);
      const view = mat4LookAt(eye, state.target, [0, 0, 1]);
      const mvp = mat4Mul(proj, view);

      const visibleList = activeItems();

      gl.useProgram(progSolid);
      gl.uniformMatrix4fv(gl.getUniformLocation(progSolid, "uMVP"), false, mvp);
      gl.uniform3fv(gl.getUniformLocation(progSolid, "uCamPos"), new Float32Array(eye));
      const locOffS = gl.getUniformLocation(progSolid, "uOffset");
      const locColS = gl.getUniformLocation(progSolid, "uColor");
      const locAlpS = gl.getUniformLocation(progSolid, "uAlpha");
      const solidAlpha = state.shade === "wire" ? 0.20 : 1.0;
      gl.uniform1f(locAlpS, solidAlpha);
      if (state.shade === "wire") gl.depthMask(false);

      for (const item of visibleList) {
        const dz = item.comp.explode_step * scene.explode_unit_m * state.explode;
        gl.uniform3f(locOffS, 0.0, 0.0, dz);
        let col = item.comp.color;
        if (state.shade === "components") {
          col = PALETTE_SWATCHES[item.comp.explode_step % PALETTE_SWATCHES.length];
        } else if (state.shade === "clay") {
          col = CLAY_COLOR;
        } else if (state.shade === "wire") {
          col = [0.22, 0.32, 0.48];
        }
        gl.uniform3fv(locColS, new Float32Array(col));
        gl.bindVertexArray(item.vao);
        gl.drawArrays(gl.TRIANGLES, 0, item.vertCount);
      }
      gl.depthMask(true);

      gl.useProgram(progEdge);
      gl.uniformMatrix4fv(gl.getUniformLocation(progEdge, "uMVP"), false, mvp);
      const locOffE = gl.getUniformLocation(progEdge, "uOffset");
      const locColE = gl.getUniformLocation(progEdge, "uEdgeColor");
      const edgeRgba =
        state.shade === "wire"
          ? [0.92, 0.74, 0.36, 0.92]
          : [0.09, 0.11, 0.16, 0.42];
      gl.uniform4fv(locColE, new Float32Array(edgeRgba));

      for (const item of visibleList) {
        if (!item.edgeVertCount) continue;
        const dz = item.comp.explode_step * scene.explode_unit_m * state.explode;
        gl.uniform3f(locOffE, 0.0, 0.0, dz);
        gl.bindVertexArray(item.edgeVao);
        gl.drawArrays(gl.LINES, 0, item.edgeVertCount);
      }
      gl.bindVertexArray(null);
    }

    const ro = new ResizeObserver(() => requestDraw());
    ro.observe(canvas);

    rebuildCompList();
    applyPreset("full");
  }

  function initAll() {
    document.querySelectorAll(".palladio-3d-viewer").forEach((el) => {
      mountViewer(el);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initAll);
  } else {
    initAll();
  }
})();
