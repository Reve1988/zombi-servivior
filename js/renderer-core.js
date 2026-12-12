window.ZS = window.ZS || {};

(function () {
  const LIGHT_SCALE = 0.5;
  const lightCanvas = document.createElement('canvas');
  const lightCtx = lightCanvas.getContext('2d');
  const eyeHaloCache = new Map();
  const glowStampCache = new Map();
  const emissiveStampCache = new Map();
  const thumbnailCache = new Map();
  let punchHoleStamp = null;
  let cloudShadowStamp = null;
  const bgCache = {
    canvas: document.createElement('canvas'),
    ctx: null,
    w: 0,
    h: 0,
    dpr: 0,
    isSil: null,
    isNight: null,
    bakeCount: 0
  };
  const terrainCache = {
    canvas: document.createElement('canvas'),
    ctx: null,
    N: 0,
    seed: null,
    terrainGridRef: null,
    isSil: null,
    bakeScale: 0,
    worldMinX: 0,
    worldMinY: 0,
    worldW: 0,
    worldH: 0,
    floorIds: null,
    isDaylit: null,
    bakeCount: 0
  };
  const occludeAlphaMap = new Map();
  let lastOccTimeSec = -1;
  const R = (ZS._Renderer = {
    lightCanvas,
    lightCtx,
    LIGHT_SCALE,
    lightScaleX: LIGHT_SCALE,
    lightScaleY: LIGHT_SCALE,
    eyeHaloCache,
    glowStampCache,
    emissiveStampCache,
    thumbnailCache,
    occludeAlphaMap,
    bgCache,
    terrainCache,
    emissiveList: null,
    currentEntityAlpha: 1.0,
    hoverOccludedByFront: false,
    cachedTerrainN: 0,
    terrainMeta: null
  });

  function tileHash01(x, y, salt) {
    let h = ((x * 374761393) ^ (y * 668265263) ^ ((salt || 0) * 1442695041)) >>> 0;
    h = Math.imul(h ^ (h >>> 13), 1274126177) >>> 0;
    return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
  }

  function ensureTerrainMeta(N) {
    if (R.terrainMeta && R.cachedTerrainN === N) return R.terrainMeta;
    R.cachedTerrainN = N;
    const grid = Array.from({ length: N }, (_, y) =>
      Array.from({ length: N }, (_, x) => ({
        isEdge: x === 0 || y === 0 || x === N - 1 || y === N - 1
      }))
    );
    R.terrainMeta = { grid };
    return R.terrainMeta;
  }

  function ensureLightCanvas(w, h) {
    const lw = Math.max(1, Math.round(w * LIGHT_SCALE));
    const lh = Math.max(1, Math.round(h * LIGHT_SCALE));
    if (lightCanvas.width !== lw || lightCanvas.height !== lh) {
      lightCanvas.width = lw;
      lightCanvas.height = lh;
    }
    R.lightScaleX = lw / Math.max(1, w);
    R.lightScaleY = lh / Math.max(1, h);
    return { lw, lh, scaleX: R.lightScaleX, scaleY: R.lightScaleY };
  }

  function getGlowStamp(glowColor, innerFrac) {
    const frac = innerFrac != null ? innerFrac : 0.04;
    const key = `${glowColor}|${frac}`;
    let stamp = glowStampCache.get(key);
    if (stamp) return stamp;
    const sz = 64;
    stamp = document.createElement('canvas');
    stamp.width = sz;
    stamp.height = sz;
    const sctx = stamp.getContext('2d');
    const half = sz * 0.5;
    const grad = sctx.createRadialGradient(half, half, Math.max(1, half * frac), half, half, half);
    grad.addColorStop(0, glowColor);
    grad.addColorStop(1, 'rgba(0, 0, 0, 0)');
    sctx.fillStyle = grad;
    sctx.fillRect(0, 0, sz, sz);
    if (glowStampCache.size > 128) glowStampCache.clear();
    glowStampCache.set(key, stamp);
    return stamp;
  }

  function getPunchHoleStamp() {
    if (punchHoleStamp) return punchHoleStamp;
    const sz = 128;
    const stamp = document.createElement('canvas');
    stamp.width = sz;
    stamp.height = sz;
    const sctx = stamp.getContext('2d');
    const half = sz * 0.5;
    const grad = sctx.createRadialGradient(half, half, 0, half, half, half);
    grad.addColorStop(0.00, 'rgba(0, 0, 0, 1.00)');
    grad.addColorStop(0.24, 'rgba(0, 0, 0, 0.82)');
    grad.addColorStop(0.52, 'rgba(0, 0, 0, 0.42)');
    grad.addColorStop(0.78, 'rgba(0, 0, 0, 0.12)');
    grad.addColorStop(1.00, 'rgba(0, 0, 0, 0.00)');
    sctx.fillStyle = grad;
    sctx.fillRect(0, 0, sz, sz);
    punchHoleStamp = stamp;
    return stamp;
  }

  function getCloudShadowStamp() {
    if (cloudShadowStamp) return cloudShadowStamp;
    const sz = 96;
    const stamp = document.createElement('canvas');
    stamp.width = sz;
    stamp.height = sz;
    const sctx = stamp.getContext('2d');
    const puffs = [
      { x: 48, y: 48, r: 44, a: 0.72 },
      { x: 35, y: 50, r: 30, a: 0.34 },
      { x: 61, y: 46, r: 28, a: 0.32 }
    ];
    for (let i = 0; i < puffs.length; i++) {
      const pf = puffs[i];
      const grad = sctx.createRadialGradient(pf.x, pf.y, pf.r * 0.14, pf.x, pf.y, pf.r);
      grad.addColorStop(0, `rgba(8, 16, 26, ${pf.a})`);
      grad.addColorStop(0.5, `rgba(8, 16, 26, ${(pf.a * 0.52).toFixed(3)})`);
      grad.addColorStop(0.82, `rgba(10, 18, 28, ${(pf.a * 0.16).toFixed(3)})`);
      grad.addColorStop(1, 'rgba(10, 18, 28, 0)');
      sctx.fillStyle = grad;
      sctx.fillRect(0, 0, sz, sz);
    }
    cloudShadowStamp = stamp;
    return stamp;
  }

  const _cloudPts = [
    { x: 0, y: 0 },
    { x: 0, y: 0 },
    { x: 0, y: 0 },
    { x: 0, y: 0 }
  ];
  const _cloudCenter = { x: 0, y: 0 };

  function drawDriftingCloudShadows(ctx, N, state, timeSec, zScale, w, h) {
    const Iso = ZS.Iso;
    const stamp = getCloudShadowStamp();
    const nightT = Math.max(0, Math.min(1, state.nightAlpha || 0));
    const tSec = Number.isFinite(timeSec) ? timeSec : 0;

    const periods = [44, 56, 49];
    const offsets = [0.14, 0.48, 0.81];
    const lanes = [-5.8, 0.6, 6.2];
    const baseRadii = [82, 98, 90];
    const dayAlphas = [0.064, 0.072, 0.058];
    const nightAlphas = [0.024, 0.027, 0.023];

    Iso.projectTo(0, 0, 0, _cloudPts[0]);
    Iso.projectTo(N, 0, 0, _cloudPts[1]);
    Iso.projectTo(N, N, 0, _cloudPts[2]);
    Iso.projectTo(0, N, 0, _cloudPts[3]);

    ctx.save();
    ctx.beginPath();
    ctx.moveTo(_cloudPts[0].x, _cloudPts[0].y);
    ctx.lineTo(_cloudPts[1].x, _cloudPts[1].y);
    ctx.lineTo(_cloudPts[2].x, _cloudPts[2].y);
    ctx.lineTo(_cloudPts[3].x, _cloudPts[3].y);
    ctx.closePath();
    ctx.clip();

    for (let i = 0; i < 3; i++) {
      const phase = (((tSec / periods[i]) + offsets[i]) % 1 + 1) % 1;
      const edgeFade = Math.min(1, Math.min(phase, 1 - phase) / 0.14);
      const alpha = (dayAlphas[i] * (1 - nightT) + nightAlphas[i] * nightT) * edgeFade;
      if (alpha <= 0.002) continue;

      const travel = -5.5 + phase * (N + 11);
      const lane = lanes[i];
      const gx = travel + lane * 0.65;
      const gy = travel * 0.92 - lane * 0.65;
      const p = Iso.projectTo(gx, gy, 0, _cloudCenter);
      const rx = baseRadii[i] * 2.4 * zScale;
      const ry = baseRadii[i] * 1.15 * zScale;
      if (!isScreenVisible(p.x, p.y, rx, ry, ry, w, h)) continue;

      ctx.globalAlpha = alpha;
      ctx.drawImage(stamp, p.x - rx, p.y - ry, rx * 2, ry * 2);
    }

    ctx.restore();
  }

  function parseColorRgb(hex) {
    let r = 255;
    let g = 210;
    let b = 122;
    if (typeof hex === 'string' && hex[0] === '#') {
      if (hex.length >= 7) {
        r = parseInt(hex.slice(1, 3), 16) || 0;
        g = parseInt(hex.slice(3, 5), 16) || 0;
        b = parseInt(hex.slice(5, 7), 16) || 0;
      } else if (hex.length === 4) {
        r = parseInt(hex[1] + hex[1], 16) || 0;
        g = parseInt(hex[2] + hex[2], 16) || 0;
        b = parseInt(hex[3] + hex[3], 16) || 0;
      }
    }
    return { r, g, b };
  }

  function getEmissiveGlowStamp(hex) {
    const key = hex || '#FFD27A';
    let stamp = emissiveStampCache.get(key);
    if (stamp) return stamp;
    const sz = 64;
    stamp = document.createElement('canvas');
    stamp.width = sz;
    stamp.height = sz;
    const sctx = stamp.getContext('2d');
    const half = sz * 0.5;
    const { r, g, b } = parseColorRgb(key);
    const grad = sctx.createRadialGradient(half, half, 1.5, half, half, half);
    grad.addColorStop(0, `rgba(${r}, ${g}, ${b}, 0.28)`);
    grad.addColorStop(1, `rgba(${r}, ${g}, ${b}, 0)`);
    sctx.fillStyle = grad;
    sctx.fillRect(0, 0, sz, sz);
    if (emissiveStampCache.size > 128) emissiveStampCache.clear();
    emissiveStampCache.set(key, stamp);
    return stamp;
  }

  function mergeGlowCluster(clusters, cx, cy, hex, count, mergeR2) {
    let matched = null;
    for (let j = clusters.length - 1; j >= 0; j--) {
      const cl = clusters[j];
      if (cl.hex !== hex) continue;
      const dx = cx - cl.cx;
      const dy = cy - cl.cy;
      if (dx * dx + dy * dy <= mergeR2) {
        matched = cl;
        break;
      }
    }
    if (matched) {
      const n = matched.count;
      const total = n + count;
      matched.cx = (matched.cx * n + cx * count) / total;
      matched.cy = (matched.cy * n + cy * count) / total;
      matched.count = total;
    } else {
      clusters.push({ hex, cx, cy, count });
    }
  }

  function isScreenVisible(sx, sy, padX, padTop, padBot, w, h) {
    return sx >= -padX && sx <= w + padX && sy >= -padTop && sy <= h + padBot;
  }

  const _visPt = { x: 0, y: 0 };

  function isGridVisible(gx, gy, padX, padTop, padBot, w, h) {
    const p = ZS.Iso.projectTo(gx, gy, 0, _visPt);
    return p.x >= -padX && p.x <= w + padX && p.y >= -padTop && p.y <= h + padBot;
  }

  function getEyeHaloStamp(glowColor) {
    let stamp = eyeHaloCache.get(glowColor);
    if (stamp) return stamp;
    const sz = 48;
    stamp = document.createElement('canvas');
    stamp.width = sz;
    stamp.height = sz;
    const sctx = stamp.getContext('2d');
    const half = sz * 0.5;
    const grad = sctx.createRadialGradient(half, half, 1.5, half, half, half);
    grad.addColorStop(0, glowColor);
    grad.addColorStop(1, 'rgba(0, 0, 0, 0)');
    sctx.fillStyle = grad;
    sctx.fillRect(0, 0, sz, sz);
    eyeHaloCache.set(glowColor, stamp);
    return stamp;
  }

  function computeBlackoutElectricPowered(state, timeSec) {
    if (!state.isNight) return true;
    if (!state.blackoutActive) return true;
    const flk = state.blackoutFlickerTimer || 0;
    if (flk > 0) {
      // Rapid fluorescent stutter over 0.5s before plunging into full blackout (#8)
      const wave = Math.sin(timeSec * 62) + 0.55 * Math.cos(timeSec * 97);
      return wave > -0.15 + (0.5 - flk) * 0.9;
    }
    return false;
  }

  function getTileElevAt(state, gx, gy) {
    if (ZS.Game && ZS.Game.getTerrainElevationAt) {
      return ZS.Game.getTerrainElevationAt(gx, gy);
    }
    const tGrid = state && state.terrainGrid;
    if (!tGrid) return 0;
    const tx = Math.floor(gx);
    const ty = Math.floor(gy);
    const t = tGrid[ty] && tGrid[ty][tx];
    if (!t) return 0;
    if (t.kind === 'plateau') return t.elev != null ? t.elev : 10;
    if (t.kind === 'ramp') return t.elev != null ? t.elev : 5;
    return 0;
  }

  function ensureTerrainCache(N, meta, state, P, isSil) {
    const Iso = ZS.Iso;
    const dpr = Math.min((typeof window !== 'undefined' && window.devicePixelRatio) || 1, 2.5);
    const worldMinX = -N * (Iso.TILE_W * 0.5) - 24;
    const worldMaxX = N * (Iso.TILE_W * 0.5) + 24;
    const worldMinY = -24;
    const worldMaxY = (N + 0.4) * Iso.TILE_H + 36;
    const worldW = Math.ceil(worldMaxX - worldMinX);
    const worldH = Math.ceil(worldMaxY - worldMinY);
    const bakeScale = Math.min(2.5, Math.max(2.0, dpr * 1.25), 4540 / Math.max(1, worldW));
    const totalCells = N * N;
    const tSeed = state.terrainSeed || 0;
    const tGrid = state.terrainGrid || null;

    const miniBgKey = ZS.MiniatureBg ? ZS.MiniatureBg.getStateKey(isSil) : 'off';
    const isDaylit = !isSil && (state.nightAlpha || 0) <= 0.4;

    let dirty =
      terrainCache.N !== N ||
      terrainCache.seed !== tSeed ||
      terrainCache.terrainGridRef !== tGrid ||
      terrainCache.isSil !== isSil ||
      terrainCache.isDaylit !== isDaylit ||
      terrainCache.bakeScale !== bakeScale ||
      terrainCache.miniBgKey !== miniBgKey ||
      !terrainCache.floorIds ||
      terrainCache.floorIds.length !== totalCells;

    if (!dirty) {
      const fg = state.floorGrid;
      for (let y = 0; y < N && !dirty; y++) {
        const fRow = fg && fg[y];
        const rowOff = y * N;
        for (let x = 0; x < N; x++) {
          const fid = (fRow && fRow[x]) || null;
          if (terrainCache.floorIds[rowOff + x] !== fid) {
            dirty = true;
            break;
          }
        }
      }
    }

    if (!dirty) return terrainCache;

    if (!terrainCache.floorIds || terrainCache.floorIds.length !== totalCells) {
      terrainCache.floorIds = new Array(totalCells);
    }

    terrainCache.N = N;
    terrainCache.seed = tSeed;
    terrainCache.terrainGridRef = tGrid;
    terrainCache.isSil = isSil;
    terrainCache.isDaylit = isDaylit;
    terrainCache.bakeScale = bakeScale;
    terrainCache.miniBgKey = miniBgKey;
    terrainCache.worldMinX = worldMinX;
    terrainCache.worldMinY = worldMinY;
    terrainCache.worldW = worldW;
    terrainCache.worldH = worldH;

    const cw = Math.max(1, Math.round(worldW * bakeScale));
    const ch = Math.max(1, Math.round(worldH * bakeScale));
    if (terrainCache.canvas.width !== cw || terrainCache.canvas.height !== ch) {
      terrainCache.canvas.width = cw;
      terrainCache.canvas.height = ch;
    }
    const tctx = terrainCache.ctx || (terrainCache.ctx = terrainCache.canvas.getContext('2d'));

    const prevVp = Iso.getViewport();
    const prevMinZoom = Iso.cam.minZoom;
    const prevCamX = Iso.cam.x;
    const prevCamY = Iso.cam.y;
    const prevZoom = Iso.cam.zoom;
    const prevElev = Iso.getElevationOffset ? Iso.getElevationOffset() : 0;

    try {
      if (Iso.setElevationOffset) Iso.setElevationOffset(0);
      Iso.setViewport(worldW, worldH);
      Iso.cam.zoom = 1.0;
      Iso.cam.x = worldMinX + worldW * 0.5;
      Iso.cam.y = worldMinY + worldH * 0.5;
      tctx.setTransform(bakeScale, 0, 0, bakeScale, 0, 0);
      tctx.imageSmoothingEnabled = true;
      tctx.imageSmoothingQuality = 'high';
      tctx.clearRect(0, 0, worldW, worldH);

      if (isSil) {
        Iso.resetRenderModifiers();
      } else if (isDaylit) {
        Iso.setSceneTint('#FFE9C7', 0.095);
      } else {
        Iso.setSceneTint('#FFE8BA', 0.055);
      }

      const miniIslandImg = !isSil && ZS.MiniatureBg && ZS.MiniatureBg.isEnabled() ? ZS.MiniatureBg.getIslandImage() : null;
      if (miniIslandImg) {
        tctx.drawImage(miniIslandImg, 0, 0, worldW, worldH);
        if (isDaylit) {
          tctx.save();
          tctx.globalCompositeOperation = 'lighter';
          tctx.globalAlpha = 0.18;
          tctx.drawImage(miniIslandImg, 0, 0, worldW, worldH);
          tctx.restore();
        }
      } else {
        const baseFill = isSil ? '#D5DBE1' : (isDaylit ? '#3E5144' : '#242D28');
        const c0 = Iso.gridToScreen(0, 0, 0);
        const c1 = Iso.gridToScreen(N, 0, 0);
        const c2 = Iso.gridToScreen(N, N, 0);
        const c3 = Iso.gridToScreen(0, N, 0);
        tctx.fillStyle = baseFill;
        tctx.beginPath();
        tctx.moveTo(c0.x, c0.y);
        tctx.lineTo(c1.x, c1.y);
        tctx.lineTo(c2.x, c2.y);
        tctx.lineTo(c3.x, c3.y);
        tctx.closePath();
        tctx.fill();
      }
      for (let y = 0; y < N; y++) {
        const fRow = state.floorGrid && state.floorGrid[y];
        const tRow = tGrid && tGrid[y];
        const rowOff = y * N;
        for (let x = 0; x < N; x++) {
          const tCell = (tRow && tRow[x]) || null;
          const fid = (fRow && fRow[x]) || null;
          terrainCache.floorIds[rowOff + x] = fid;
          if (tCell && (tCell.kind === 'rock' || tCell.kind === 'ramp' || tCell.kind === 'plateau')) continue;
          if (fid) {
            drawFloorTile(tctx, x, y, fid, 1.0, state);
            if (isDaylit) {
              tctx.save();
              tctx.globalCompositeOperation = 'lighter';
              tctx.globalAlpha = 0.15;
              drawFloorTile(tctx, x, y, fid, 1.0, state);
              tctx.restore();
            }
          }
        }
      }
      terrainCache.bakeCount += 1;
    } finally {
      if (Iso.setElevationOffset) Iso.setElevationOffset(prevElev);
      Iso.setViewport(prevVp.w, prevVp.h);
      Iso.cam.minZoom = prevMinZoom;
      Iso.cam.x = prevCamX;
      Iso.cam.y = prevCamY;
      Iso.cam.zoom = prevZoom;
    }

    return terrainCache;
  }

  function drawEditGridOverlay(ctx, N, meta, uiState, w, h, zScale) {
    const Iso = ZS.Iso;
    ctx.save();

    // Inner buildable grid lines (batched into 1 path)
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.14)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let i = 1; i <= N - 1; i++) {
      const a = Iso.gridToScreen(i, 1, 0);
      const b = Iso.gridToScreen(i, N - 1, 0);
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      const c = Iso.gridToScreen(1, i, 0);
      const d = Iso.gridToScreen(N - 1, i, 0);
      ctx.moveTo(c.x, c.y);
      ctx.lineTo(d.x, d.y);
    }
    ctx.stroke();

    // Outer quarantine ring grid lines (batched into 1 path)
    ctx.strokeStyle = 'rgba(255, 77, 109, 0.28)';
    ctx.beginPath();
    const o0 = Iso.gridToScreen(0, 0, 0);
    const o1 = Iso.gridToScreen(N, 0, 0);
    const o2 = Iso.gridToScreen(N, N, 0);
    const o3 = Iso.gridToScreen(0, N, 0);
    ctx.moveTo(o0.x, o0.y);
    ctx.lineTo(o1.x, o1.y);
    ctx.lineTo(o2.x, o2.y);
    ctx.lineTo(o3.x, o3.y);
    ctx.closePath();
    for (let i = 1; i < N; i++) {
      let pA = Iso.gridToScreen(i, 0, 0);
      let pB = Iso.gridToScreen(i, 1, 0);
      ctx.moveTo(pA.x, pA.y);
      ctx.lineTo(pB.x, pB.y);
      pA = Iso.gridToScreen(i, N - 1, 0);
      pB = Iso.gridToScreen(i, N, 0);
      ctx.moveTo(pA.x, pA.y);
      ctx.lineTo(pB.x, pB.y);
      pA = Iso.gridToScreen(0, i, 0);
      pB = Iso.gridToScreen(1, i, 0);
      ctx.moveTo(pA.x, pA.y);
      ctx.lineTo(pB.x, pB.y);
      pA = Iso.gridToScreen(N - 1, i, 0);
      pB = Iso.gridToScreen(N, i, 0);
      ctx.moveTo(pA.x, pA.y);
      ctx.lineTo(pB.x, pB.y);
    }
    ctx.stroke();

    // Outer edge build-prohibition X markers (culled & batched)
    if (uiState.mode === 'build') {
      const pad = 20 * zScale;
      ctx.strokeStyle = 'rgba(255, 77, 109, 0.22)';
      ctx.lineWidth = Math.max(1, 1.1 * zScale);
      ctx.beginPath();
      for (let y = 0; y < N; y++) {
        for (let x = 0; x < N; x++) {
          if (!meta.grid[y][x].isEdge) continue;
          const c = Iso.gridToScreen(x + 0.5, y + 0.5, 0.4);
          if (!isScreenVisible(c.x, c.y, pad, pad, pad, w, h)) continue;
          ctx.moveTo(c.x - 4 * zScale, c.y - 2 * zScale);
          ctx.lineTo(c.x + 4 * zScale, c.y + 2 * zScale);
          ctx.moveTo(c.x + 4 * zScale, c.y - 2 * zScale);
          ctx.lineTo(c.x - 4 * zScale, c.y + 2 * zScale);
        }
      }
      ctx.stroke();
    }

    // Highlighted quarantine perimeter border during edit mode
    const q0 = Iso.gridToScreen(1, 1, 0.5);
    const q1 = Iso.gridToScreen(N - 1, 1, 0.5);
    const q2 = Iso.gridToScreen(N - 1, N - 1, 0.5);
    const q3 = Iso.gridToScreen(1, N - 1, 0.5);
    ctx.strokeStyle = 'rgba(255, 77, 109, 0.68)';
    ctx.lineWidth = Math.max(1.0, 1.35 * zScale);
    ctx.setLineDash([6 * zScale, 5 * zScale]);
    ctx.beginPath();
    ctx.moveTo(q0.x, q0.y);
    ctx.lineTo(q1.x, q1.y);
    ctx.lineTo(q2.x, q2.y);
    ctx.lineTo(q3.x, q3.y);
    ctx.closePath();
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.restore();
  }

  function render(ctx, w, h, state, uiState, timeSec) {
    const Iso = ZS.Iso;
    const DATA = ZS.DATA;
    const P = DATA.PALETTE;
    const N = DATA.GRID_SIZE;
    const zScale = Iso.cam.zoom;
    const isSil = !!window.ZS_SILHOUETTE_MODE;
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'low';

    // Optional mild camera shake ONLY on Airstrike, Boss spawn, and HQ hit (#8 + accessibility toggle)
    const shakeActive =
      (!ZS.Game || !ZS.Game.isScreenShakeEnabled || ZS.Game.isScreenShakeEnabled()) &&
      state.shakeTimer > 0 &&
      state.shakeAmp > 0;
    if (shakeActive) {
      const decay = Math.min(1, state.shakeTimer / (state.shakeDuration || 0.28));
      const amp = state.shakeAmp * decay;
      const sx = Math.sin(timeSec * 67) * amp + Math.cos(timeSec * 41) * amp * 0.35;
      const sy = Math.cos(timeSec * 59) * amp * 0.78;
      ctx.save();
      ctx.translate(sx, sy);
    }

    // Subterranean B1 Layer Render Branch (uses isolated b1TerrainCache, never dirties surface terrainCache)
    if (state.activeLayer === 'underground' && R.renderUnderground) {
      R.renderUnderground(ctx, w, h, state, uiState, timeSec, zScale, isSil);
      R.drawParticles(ctx, state.particles, zScale, w, h);
      R.drawFloatingTexts(ctx, state.floatingTexts, zScale, w, h);
      if (shakeActive) ctx.restore();
      return;
    }

    // 1. Cached Background Sky / Diorama Silhouette Backdrop (1x offscreen bake at physical DPR)
    const isNightBg = state.nightAlpha > 0.4;
    const bgDpr = Math.min((typeof window !== 'undefined' && window.devicePixelRatio) || 1, 2.5);
    const miniBgKey = ZS.MiniatureBg
      ? (ZS.MiniatureBg.getBackdropStateKey ? ZS.MiniatureBg.getBackdropStateKey(isSil, isNightBg) : ZS.MiniatureBg.getStateKey(isSil))
      : 'off';
    if (
      bgCache.w !== w ||
      bgCache.h !== h ||
      bgCache.dpr !== bgDpr ||
      bgCache.isSil !== isSil ||
      bgCache.isNight !== isNightBg ||
      bgCache.miniBgKey !== miniBgKey
    ) {
      bgCache.w = w;
      bgCache.h = h;
      bgCache.dpr = bgDpr;
      bgCache.isSil = isSil;
      bgCache.isNight = isNightBg;
      bgCache.miniBgKey = miniBgKey;
      bgCache.canvas.width = Math.max(1, Math.round(w * bgDpr));
      bgCache.canvas.height = Math.max(1, Math.round(h * bgDpr));
      const bctx = bgCache.ctx || (bgCache.ctx = bgCache.canvas.getContext('2d'));
      bctx.setTransform(bgDpr, 0, 0, bgDpr, 0, 0);
      bctx.imageSmoothingEnabled = true;
      bctx.imageSmoothingQuality = 'medium';
      bctx.clearRect(0, 0, w, h);
      const miniBgImg = !isSil && ZS.MiniatureBg && ZS.MiniatureBg.isEnabled() ? ZS.MiniatureBg.getBackdropImage(isNightBg) : null;
      if (miniBgImg) {
        const iw = miniBgImg.naturalWidth || 1920;
        const ih = miniBgImg.naturalHeight || 1080;
        const scale = Math.max(w / iw, h / ih);
        const dw = iw * scale;
        const dh = ih * scale;
        bctx.drawImage(miniBgImg, (w - dw) * 0.5, (h - dh) * 0.5, dw, dh);
        if (!isNightBg && !isSil) {
          bctx.save();
          bctx.globalCompositeOperation = 'lighter';
          bctx.globalAlpha = 0.18;
          bctx.drawImage(miniBgImg, (w - dw) * 0.5, (h - dh) * 0.5, dw, dh);
          bctx.restore();
        }
      } else {
        bctx.fillStyle = isSil ? '#EEF1F4' : (isNightBg ? '#0A1220' : '#2F4056');
        bctx.fillRect(0, 0, w, h);
      }
      bgCache.bakeCount += 1;
    }
    ctx.drawImage(bgCache.canvas, 0, 0, bgCache.canvas.width, bgCache.canvas.height, 0, 0, w, h);

    const meta = ensureTerrainMeta(N);
    const showEditGrid =
      (state.phase === 'day' &&
        (uiState.mode === 'build' || uiState.mode === 'move' || uiState.mode === 'remove')) ||
      uiState.activeSkill === 'airstrike';

    // 2 & 3. World-Baked Static Terrain, Blender Diorama Ground & Surface Floor Tiles (single GPU blit)
    const tc = ensureTerrainCache(N, meta, state, P, isSil);
    const dstX = (tc.worldMinX - Iso.cam.x) * zScale + w * 0.5;
    const dstY = (tc.worldMinY - Iso.cam.y) * zScale + h * 0.5;
    const dstW = tc.worldW * zScale;
    const dstH = tc.worldH * zScale;
    const visX0 = Math.max(0, dstX);
    const visY0 = Math.max(0, dstY);
    const visX1 = Math.min(w, dstX + dstW);
    const visY1 = Math.min(h, dstY + dstH);
    if (visX1 > visX0 && visY1 > visY0) {
      const invX = tc.canvas.width / dstW;
      const invY = tc.canvas.height / dstH;
      ctx.drawImage(
        tc.canvas,
        (visX0 - dstX) * invX,
        (visY0 - dstY) * invY,
        (visX1 - visX0) * invX,
        (visY1 - visY0) * invY,
        visX0,
        visY0,
        visX1 - visX0,
        visY1 - visY0
      );
    }

    // Apply day warm-afternoon vs night cool-moonlight ambient tint to matte voxel surfaces
    if (state.nightAlpha > 0.02) {
      Iso.setSceneTint('#6F9CE8', 0.085 * state.nightAlpha);
    } else {
      Iso.setSceneTint('#FFE9C7', 0.095);
    }

    // Lightweight edit grid overlay (build/move/remove/airstrike without rebaking terrain)
    if (showEditGrid && !isSil) {
      drawEditGridOverlay(ctx, N, meta, uiState, w, h, zScale);
    }

    // Fading zombie death ground stains (#8: drawn flat on ground above tiles/floors, below structures)
    if (!isSil && state.groundDecals && state.groundDecals.length > 0) {
      R.drawGroundStains(ctx, state.groundDecals, zScale, w, h);
    }

    // Lightweight drifting cloud shadows over island terrain (3 pre-baked 96x96 drawImage calls)
    if (!isSil) {
      drawDriftingCloudShadows(ctx, N, state, timeSec, zScale, w, h);
    }

    // Warm afternoon sunlight wash over the inner base during daytime (pre-baked glow stamp)
    if (!isSil && state.nightAlpha < 0.95) {
      const sunCenter = Iso.gridToScreen(DATA.HQ_POS.x + 0.2, DATA.HQ_POS.y + 0.2, 4);
      const sunRad = N * 23 * zScale;
      const dayFactor = Math.max(0, 1 - state.nightAlpha * 1.15);
      if (dayFactor > 0.01 && isScreenVisible(sunCenter.x, sunCenter.y, sunRad, sunRad, sunRad, w, h)) {
        const sunStamp = getGlowStamp('rgba(255, 228, 170, 1)', 0.10);
        ctx.save();
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = 0.14 * dayFactor;
        ctx.drawImage(sunStamp, sunCenter.x - sunRad, sunCenter.y - sunRad, sunRad * 2, sunRad * 2);
        ctx.restore();
      }
    }

    // 4. Hover / Placement Range & Aura Rings (Under structures)
    if (uiState.hoverTile) {
      const { tx, ty } = uiState.hoverTile;
      if (tx >= 0 && ty >= 0 && tx < N && ty < N) {
        const hovElev = getTileElevAt(state, tx + 0.5, ty + 0.5);
        Iso.setElevationOffset(hovElev);
        try {
          drawHoverOverlay(ctx, state, uiState, tx, ty, zScale);
        } finally {
          Iso.setElevationOffset(0);
        }
      }
    }

    // Selected structure range / aura indicator + base tile floor highlight (occluded by 3D structures)
    if (uiState.inspectedTile) {
      const { tx, ty } = uiState.inspectedTile;
      if (tx >= 0 && ty >= 0 && tx < N && ty < N) {
        const selElev = getTileElevAt(state, tx + 0.5, ty + 0.5);
        Iso.setElevationOffset(selElev);
        try {
          Iso.drawTilePoly(ctx, tx, ty, 2.2, P.selectFill, P.selectStroke, 1.8);
          const st = state.structGrid[ty] && state.structGrid[ty][tx];
          if (st) {
            if (st.id === 'command_hq') {
              const hqInfo = ZS.Game.getHqLevelInfo ? ZS.Game.getHqLevelInfo(state.hqLevel) : null;
              if (hqInfo && hqInfo.weapon && hqInfo.weapon.range > 0) {
                drawCombatRangeOverlay(ctx, state, DATA.HQ_STATS, tx + 0.5, ty + 0.5, hqInfo.weapon.range, 0, zScale);
              }
            } else {
              const def = DATA.ITEMS[st.id];
              if (st.id === 'barricade_wall' && st.mounted) {
                const mDef = DATA.ITEMS[st.mounted.id];
                if (mDef) {
                  if (mDef.range > 0 && ZS.Game.getStructureEffectiveStats) {
                    const groundEff = ZS.Game.getStructureEffectiveStats(st.mounted, tx, ty, undefined, false);
                    const mountEff = ZS.Game.getStructureEffectiveStats(st.mounted, tx, ty, undefined, true);
                    drawDualRangeRings(ctx, tx + 0.5, ty + 0.5, groundEff.range, mountEff.range, zScale);
                    if (isDirectFireDef(mDef)) {
                      drawPeakShadowSectors(ctx, state, tx + 0.5, ty + 0.5, mountEff.range, zScale);
                    }
                  }
                  if (mDef.aura && mDef.aura.radius && ZS.Game.getStructureEffectiveStats) {
                    const mEff = ZS.Game.getStructureEffectiveStats(st.mounted, tx, ty, undefined, true);
                    const auraR = mEff.auraRadius || (mDef.aura.radius + (mDef.id === 'led_floodlight' ? 0.4 : 0));
                    if (mDef.id === 'led_floodlight') {
                      const beamLen = mEff.lightRadius || (mDef.lightRadius || 5.5) + 0.8;
                      const halfAng = mEff.beamHalfAngle || Math.PI * 0.22;
                      drawFloodlightConeOverlay(ctx, tx + 0.5, ty + 0.5, st.mounted.dir || 0, beamLen, halfAng, auraR, P, zScale);
                    } else {
                      drawIsoCircle(ctx, tx + 0.5, ty + 0.5, auraR, P.goldStroke, P.goldFill);
                    }
                  }
                }
              } else if (def) {
                const eff = ZS.Game.getStructureEffectiveStats(st, tx, ty);
                if (eff.range > 0) {
                  drawCombatRangeOverlay(ctx, state, def, tx + 0.5, ty + 0.5, eff.range, eff.minRange || def.minRange || 0, zScale);
                }
                if (eff.auraRadius > 0) {
                  if (st.id === 'led_floodlight') {
                    drawFloodlightConeOverlay(ctx, tx + 0.5, ty + 0.5, st.dir || 0, eff.lightRadius || 5.5, eff.beamHalfAngle || Math.PI * 0.22, eff.auraRadius, P, zScale);
                  } else {
                    drawIsoCircle(ctx, tx + 0.5, ty + 0.5, eff.auraRadius, P.goldStroke, P.goldFill);
                  }
                }
                const gateSlowR = (eff.prof && eff.prof.gateSlowRadius) || eff.gateSlowRadius || def.gateSlowRadius;
                if (gateSlowR) {
                  drawIsoCircle(ctx, tx + 0.5, ty + 0.5, gateSlowR, P.rangeStroke, 'rgba(255, 255, 255, 0.08)');
                }
              }
            }
          }
        } finally {
          Iso.setElevationOffset(0);
        }
      }
    }

    // 5. Collect & Depth-Sort Visible Structures + Perimeter Props + Zombies (Safe-Margin Frustum Culling)
    const cullPadX = Math.max(85, 110 * zScale);
    const cullPadTop = Math.max(55, 72 * zScale);
    const cullPadBot = Math.max(95, 130 * zScale);
    const zPadX = Math.max(90, 120 * zScale);
    const zPadTop = Math.max(60, 80 * zScale);
    const zPadBot = Math.max(95, 125 * zScale);

    const renderList = [];
    const tGrid = state.terrainGrid;
    for (let y = 0; y < N; y++) {
      for (let x = 0; x < N; x++) {
        const tCell = tGrid && tGrid[y] && tGrid[y][x];
        if (tCell && (tCell.kind === 'plateau' || tCell.kind === 'ramp' || tCell.kind === 'rock')) {
          if (isGridVisible(x + 0.5, y + 0.5, cullPadX, cullPadTop, cullPadBot, w, h)) {
            renderList.push({
              kind: tCell.kind,
              depth: (x + 0.48) + (y + 0.48),
              tx: x,
              ty: y,
              terrain: tCell
            });
          }
        }

        const st = state.structGrid[y][x];
        if (!st) continue;
        if (!isGridVisible(x + 0.5, y + 0.5, cullPadX, cullPadTop, cullPadBot, w, h)) continue;
        const def = st.id === 'command_hq' ? DATA.HQ_STATS : DATA.ITEMS[st.id];
        const onElevTerrain = !!(tCell && (tCell.kind === 'plateau' || tCell.kind === 'ramp'));
        const depthOffset = def && def.passable ? (onElevTerrain ? 0.98 : 0.15) : 1.0;
        renderList.push({
          kind: 'struct',
          depth: x + y + depthOffset,
          tx: x,
          ty: y,
          st
        });
      }
    }

    // #153 pilot: Blender miniature ruin props (per-footprint-cell slices, depth sorted)
    if (!isSil && ZS.MiniatureBg && ZS.MiniatureBg.isEnabled() && ZS.MiniatureBg.collectPropItems) {
      ZS.MiniatureBg.collectPropItems(renderList, state);
    }

    for (let i = 0; i < state.zombies.length; i++) {
      const z = state.zombies[i];
      let visible = isGridVisible(z.x, z.y, zPadX, zPadTop, zPadBot, w, h);
      if (!visible && z.leapState) {
        visible = isGridVisible(z.leapState.targetX, z.leapState.targetY, zPadX, zPadTop, zPadBot, w, h);
      }
      if (!visible && z.chargeState) {
        visible = isGridVisible(z.chargeState.targetX, z.chargeState.targetY, zPadX, zPadTop, zPadBot, w, h);
      }
      if (!visible) continue;
      const zElev = getTileElevAt(state, z.x, z.y);
      const rawZDepth = z.x + z.y + 0.05;
      const zDepth = zElev > 0 ? Math.max(rawZDepth, Math.floor(z.x) + Math.floor(z.y) + 0.99) : rawZDepth;
      renderList.push({
        kind: 'zombie',
        depth: zDepth,
        z
      });
    }

    if (state.dyingZombies) {
      for (let i = 0; i < state.dyingZombies.length; i++) {
        const dz = state.dyingZombies[i];
        if (!isGridVisible(dz.x, dz.y, zPadX, zPadTop, zPadBot, w, h)) continue;
        const dzElev = getTileElevAt(state, dz.x, dz.y);
        const rawDzDepth = dz.x + dz.y + 0.04;
        const dzDepth = dzElev > 0 ? Math.max(rawDzDepth, Math.floor(dz.x) + Math.floor(dz.y) + 0.985) : rawDzDepth;
        renderList.push({
          kind: 'dying_zombie',
          depth: dzDepth,
          dz
        });
      }
    }

    renderList.sort((a, b) => a.depth - b.depth);

    const occDt = lastOccTimeSec >= 0 ? Math.min(0.1, Math.max(0, timeSec - lastOccTimeSec)) : 0.016;
    lastOccTimeSec = timeSec;
    const occStep = window.ZS_INSTANT_OCCLUDE ? 1 : (1 - Math.exp(-occDt * 22));
    const activeHoverTile =
      !window.ZS_SILHOUETTE_MODE &&
      !uiState.mainMenuOpen &&
      uiState.pointerClient &&
      uiState.pointerClient.inside &&
      uiState.hoverTile
        ? uiState.hoverTile
        : null;
    let hoverOccluded = false;
    const seenOcc = occludeAlphaMap.size > 0 ? new Set() : null;
    for (let i = 0; i < renderList.length; i++) {
      const item = renderList[i];
      if (item.kind !== 'struct' && item.kind !== 'rock') continue;
      const shouldFade = !!(
        activeHoverTile &&
        (item.kind === 'struct'
          ? doesStructOccludeTarget(item.st, item.tx, item.ty, activeHoverTile.tx, activeHoverTile.ty, state)
          : doesRockOccludeTarget(item.tx, item.ty, activeHoverTile.tx, activeHoverTile.ty, state))
      );
      if (shouldFade) hoverOccluded = true;
      const occPrefix = item.kind === 'rock' ? 'r:' : 's:';
      const occKey = (shouldFade || occludeAlphaMap.size > 0) ? (occPrefix + item.tx + ',' + item.ty) : null;
      if (seenOcc && occKey) seenOcc.add(occKey);
      let occA = 1.0;
      if (shouldFade) {
        const prev = occludeAlphaMap.get(occKey);
        const cur = prev != null ? prev : 1.0;
        occA = occStep >= 1 ? 0.28 : cur + (0.28 - cur) * occStep;
        occludeAlphaMap.set(occKey, occA);
      } else if (occKey && occludeAlphaMap.has(occKey)) {
        const cur = occludeAlphaMap.get(occKey);
        const next = occStep >= 1 ? 1.0 : cur + (1.0 - cur) * occStep;
        if (next >= 0.992) {
          occludeAlphaMap.delete(occKey);
          occA = 1.0;
        } else {
          occludeAlphaMap.set(occKey, next);
          occA = next;
        }
      }
      item.occAlpha = occA;
    }
    if (seenOcc) {
      for (const k of occludeAlphaMap.keys()) {
        if (!seenOcc.has(k)) occludeAlphaMap.delete(k);
      }
    }
    R.hoverOccludedByFront = hoverOccluded;

    const powered = computeBlackoutElectricPowered(state, timeSec);
    const statusPowered = !state.isNight || !state.blackoutActive;
    const nightEmissives = state.nightAlpha > 0.02 ? [] : null;
    const useMiniZombies = !!(ZS.MiniatureBg && ZS.MiniatureBg.isBuildingsEnabled && ZS.MiniatureBg.isBuildingsEnabled());
    R.emissiveList = nightEmissives;

    try {
      for (let i = 0; i < renderList.length; i++) {
        const item = renderList[i];
        if (item.kind === 'plateau') {
          Iso.setElevationOffset(0);
          R.emissiveList = null;
          drawPlateauTile(ctx, item.tx, item.ty, item.terrain, state, P, isSil, zScale);
          R.emissiveList = nightEmissives;
        } else if (item.kind === 'ramp') {
          Iso.setElevationOffset(0);
          R.emissiveList = null;
          drawRampTile(ctx, item.tx, item.ty, item.terrain, state, P, isSil, zScale);
          R.emissiveList = nightEmissives;
        } else if (item.kind === 'rock') {
          Iso.setElevationOffset(0);
          R.emissiveList = null;
          const occA = item.occAlpha != null ? item.occAlpha : 1.0;
          if (occA < 0.995) {
            ctx.save();
            ctx.globalAlpha *= occA;
            drawRockTile(ctx, item.tx, item.ty, item.terrain, state, P, isSil, zScale);
            ctx.restore();
          } else {
            drawRockTile(ctx, item.tx, item.ty, item.terrain, state, P, isSil, zScale);
          }
          R.emissiveList = nightEmissives;
        } else if (item.kind === 'struct') {
          const elev = getTileElevAt(state, item.tx + 0.5, item.ty + 0.5);
          Iso.setElevationOffset(elev);
          const occA = item.occAlpha != null ? item.occAlpha : 1.0;
          if (occA < 0.995) {
            ctx.save();
            ctx.globalAlpha *= occA;
            R.currentEntityAlpha = occA;
            R.drawStructure(ctx, item.st, item.tx, item.ty, state, powered, timeSec, zScale);
            R.currentEntityAlpha = 1.0;
            ctx.restore();
          } else {
            R.currentEntityAlpha = 1.0;
            R.drawStructure(ctx, item.st, item.tx, item.ty, state, powered, timeSec, zScale);
          }
        } else if (item.kind === 'mini_prop') {
          Iso.setElevationOffset(0);
          ZS.MiniatureBg.drawPropItem(ctx, item, zScale);
        } else if (item.kind === 'zombie') {
          const z = item.z;
          const elev = getTileElevAt(state, z.x, z.y);
          Iso.setElevationOffset(elev);
          const zDef = DATA.ZOMBIES[z.type] || DATA.ZOMBIES.walker;
          const pose = R.getQuantizedZombiePoseMetrics
            ? R.getQuantizedZombiePoseMetrics(z, zDef, timeSec, zScale)
            : R.getZombiePoseMetrics(z, zDef, timeSec);
          const eyes = !useMiniZombies ? R.getZombieEyePositions(z, zDef, timeSec, zScale, pose) : null;
          const occluded = eyes && nightEmissives ? R.isZombieEyesOccluded(state, z, eyes, zScale) : true;
          z._framePose = pose;
          z._frameEyes = eyes;
          z._frameEyesOccluded = occluded;
          R.emissiveList = nightEmissives && eyes && !occluded ? nightEmissives : null;
          R.drawZombie(ctx, z, timeSec, zScale, state);
          R.emissiveList = nightEmissives;
        } else if (item.kind === 'dying_zombie') {
          const elev = getTileElevAt(state, item.dz.x, item.dz.y);
          Iso.setElevationOffset(elev);
          R.emissiveList = null;
          R.drawDyingZombie(ctx, item.dz, zScale);
          R.emissiveList = nightEmissives;
        }
      }
    } finally {
      Iso.setElevationOffset(0);
    }
    R.emissiveList = null;

    // Creeping perimeter mist / fog band along the 4 outer edges ("outside = danger")
    if (!isSil) {
      drawPerimeterFog(ctx, N, state.nightAlpha, timeSec, zScale, w, h);
    }

    // 6. Ghost Preview of Structure Being Built or Moved
    if (uiState.hoverTile && state.phase === 'day') {
      const { tx, ty } = uiState.hoverTile;
      if (tx >= 0 && ty >= 0 && tx < N && ty < N) {
        const ghostElev = getTileElevAt(state, tx + 0.5, ty + 0.5);
        Iso.setElevationOffset(ghostElev);
        try {
          drawBuildGhost(ctx, state, uiState, tx, ty, timeSec, zScale);
        } finally {
          Iso.setElevationOffset(0);
        }
      }
    }

    Iso.resetRenderModifiers();

    // 7. Muzzle Flashes, Projectiles & Voxel Debris / Dust Particles (World Space)
    if (state.muzzleFlashes && state.muzzleFlashes.length > 0) {
      R.drawMuzzleFlashes(ctx, state.muzzleFlashes, zScale, w, h);
    }
    R.drawProjectiles(ctx, state.projectiles, zScale, w, h);
    R.drawParticles(ctx, state.particles, zScale, w, h);

    // Warm central base glow on Cozy Tier-Up (radius 3 tiles, 0.8s — pre-baked glow stamp)
    if (!isSil && state.cozyTierUpTimer && state.cozyTierUpTimer > 0) {
      const progress = 1 - Math.max(0, Math.min(1, state.cozyTierUpTimer / 0.8));
      const alpha = Math.sin(progress * Math.PI) * 0.55;
      const center = Iso.gridToScreen(DATA.HQ_POS.x + 0.5, DATA.HQ_POS.y + 0.5, 10);
      const rPx = (1.6 + progress * 1.4) * 38 * zScale;
      if (alpha > 0.01 && isScreenVisible(center.x, center.y, rPx, rPx, rPx, w, h)) {
        const cozyStamp = getGlowStamp('rgba(255, 204, 86, 1)', 0.06);
        ctx.save();
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = alpha;
        ctx.drawImage(cozyStamp, center.x - rPx, center.y - rPx, rPx * 2, rPx * 2);
        ctx.restore();
      }
    }

    // Daytime warm exposure lift for foreground buildings/units (fades to 0 at night)
    if (!isSil && state.nightAlpha < 0.95) {
      const dayFactor = Math.max(0, 1 - state.nightAlpha * 1.15);
      if (dayFactor > 0.02) {
        ctx.save();
        ctx.globalCompositeOperation = 'screen';
        ctx.fillStyle = `rgba(255, 242, 212, ${(0.06 * dayFactor).toFixed(3)})`;
        ctx.fillRect(0, 0, w, h);
        ctx.restore();
      }
    }

    // 8. Nighttime Tactical Darkness & Dynamic Glow Layer
    if (!isSil && state.nightAlpha > 0.02) {
      R.drawNightLighting(ctx, w, h, state, powered, timeSec, zScale);
      if (nightEmissives && nightEmissives.length > 0) {
        R.drawEmissivePass(ctx, nightEmissives, state.nightAlpha, zScale, w, h);
      }
    }

    // ── Info Layer (Drawn above darkness: identical daytime brightness & contrast) ──
    // 9. Selection Outline, Structure/Zombie HP Bars, and Blackout OFF Warnings
    if (!isSil) {
      R.drawInfoLayer(ctx, state, uiState, renderList, statusPowered, timeSec, zScale, w, h);
    }

    for (let i = 0; i < renderList.length; i++) {
      if (renderList[i].kind === 'zombie') {
        const z = renderList[i].z;
        z._framePose = null;
        z._frameEyes = null;
        z._frameEyesOccluded = false;
      }
    }

    // 10. Floating Texts (Damage, Loot, Buff Callouts)
    R.drawFloatingTexts(ctx, state.floatingTexts, zScale, w, h);

    if (shakeActive) {
      ctx.restore();
    }
  }

  function drawPerimeterFog(ctx, N, nightAlpha, timeSec, zScale, viewW, viewH) {
    const Iso = ZS.Iso;
    const vp = viewW != null ? { w: viewW, h: viewH } : Iso.getViewport();
    const isNightFog = nightAlpha > 0.35;
    const mistKey = isNightFog ? 'rgba(26, 44, 78, 1)' : 'rgba(176, 192, 204, 1)';
    const dangerKey = isNightFog ? 'rgba(255, 77, 109, 1)' : 'rgba(120, 96, 104, 1)';
    const mistAlpha = isNightFog ? (0.20 + nightAlpha * 0.14) : 0.13;
    const dangerAlpha = isNightFog ? (0.045 * nightAlpha) : 0.05;
    const mistStamp = getGlowStamp(mistKey, 0.05);
    const dangerStamp = getGlowStamp(dangerKey, 0.05);

    ctx.save();
    const wispCount = N >= 26 ? 24 : N >= 22 ? 20 : 16;
    for (let i = 0; i < wispCount; i++) {
      const side = i % 4;
      const t = ((i * 0.23 + timeSec * 0.018) % 1) * (N - 1) + 0.5;
      let gx = 0.35;
      let gy = 0.35;
      if (side === 0) {
        gx = t;
        gy = 0.32;
      } else if (side === 1) {
        gx = N - 0.32;
        gy = t;
      } else if (side === 2) {
        gx = t;
        gy = N - 0.32;
      } else {
        gx = 0.32;
        gy = t;
      }
      const p = Iso.gridToScreen(gx, gy, 2.5);
      const rx = (28 + (i % 3) * 8) * zScale;
      const ry = (13 + (i % 3) * 4) * zScale;
      if (!isScreenVisible(p.x, p.y, rx, ry, ry, vp.w, vp.h)) continue;
      const isDanger = i % 3 === 0;
      const alpha = isDanger ? dangerAlpha : mistAlpha;
      if (alpha <= 0.002) continue;
      ctx.globalAlpha = alpha;
      ctx.drawImage(isDanger ? dangerStamp : mistStamp, p.x - rx, p.y - ry, rx * 2, ry * 2);
    }
    ctx.restore();
  }

  function drawFloorTile(ctx, x, y, floorId, zScale, stateOpt) {
    if (ZS.MiniatureBg && ZS.MiniatureBg.tryDrawFloorTile) {
      const floorState = stateOpt !== undefined ? stateOpt : (ZS.Game && ZS.Game.state) || null;
      if (ZS.MiniatureBg.tryDrawFloorTile(ctx, x, y, floorId, floorState, zScale)) return;
    }
    const Iso = ZS.Iso;
    const isPlain = isPlainDetailFallback();
    if (floorId === 'asphalt') {
      drawDetailedIsoBox(ctx, x + 0.02, y + 0.02, 0, 0.96, 0.96, 1.5, '#2B323C', { bevel: false, gradDrop: 0.05 }, zScale);
      if (isPlain) return;

      // Subtle tactical curb seam inset along tile perimeter
      const cCol = Iso.resolveFaceColor('#3D4754', 1.0, false, 0) || '#3D4754';
      const cA = Iso.gridToScreen(x + 0.05, y + 0.07, 1.55);
      const cB = Iso.gridToScreen(x + 0.95, y + 0.07, 1.55);
      const cC = Iso.gridToScreen(x + 0.05, y + 0.93, 1.55);
      const cD = Iso.gridToScreen(x + 0.95, y + 0.93, 1.55);
      ctx.strokeStyle = cCol;
      ctx.lineWidth = Math.max(0.65, 0.85 * zScale);
      ctx.beginPath();
      ctx.moveTo(cA.x, cA.y);
      ctx.lineTo(cB.x, cB.y);
      ctx.moveTo(cC.x, cC.y);
      ctx.lineTo(cD.x, cD.y);
      ctx.stroke();

      // Crisp double white road dashes (separated from Gold #FFC94A)
      const dashCol = Iso.resolveFaceColor('#E2E8F0', 1.0, false, 0) || '#E2E8F0';
      ctx.strokeStyle = dashCol;
      ctx.lineWidth = Math.max(0.85, 1.25 * zScale);
      ctx.lineCap = 'butt';
      ctx.beginPath();
      const segs = [[0.18, 0.42], [0.58, 0.82]];
      const ys = [0.45, 0.55];
      for (let yi = 0; yi < ys.length; yi++) {
        for (let si = 0; si < segs.length; si++) {
          const p1 = Iso.gridToScreen(x + segs[si][0], y + ys[yi], 1.65);
          const p2 = Iso.gridToScreen(x + segs[si][1], y + ys[yi], 1.65);
          ctx.moveTo(p1.x, p1.y);
          ctx.lineTo(p2.x, p2.y);
        }
      }
      ctx.stroke();
    } else if (floorId === 'steel_deck') {
      drawDetailedIsoBox(ctx, x + 0.02, y + 0.02, 0, 0.96, 0.96, 2.0, '#546270', { bevel: true, gradDrop: 0.05 }, zScale);
      if (isPlain) return;

      // Cross quadrant plate seam lines + 1px highlight lip
      drawIsoFaceSeams(ctx, 'topX', x + 0.02, y + 0.02, 0, 0.96, 0.96, 2.0, 2, 'rgba(14, 20, 28, 0.46)', zScale);
      drawIsoFaceSeams(ctx, 'topY', x + 0.02, y + 0.02, 0, 0.96, 0.96, 2.0, 2, 'rgba(14, 20, 28, 0.46)', zScale);
      const hiCol = 'rgba(215, 232, 248, 0.18)';
      ctx.strokeStyle = hiCol;
      ctx.lineWidth = Math.max(0.5, 0.65 * zScale);
      const sX0 = Iso.gridToScreen(x + 0.52, y + 0.05, 2.04);
      const sX1 = Iso.gridToScreen(x + 0.52, y + 0.95, 2.04);
      const sY0 = Iso.gridToScreen(x + 0.05, y + 0.52, 2.04);
      const sY1 = Iso.gridToScreen(x + 0.95, y + 0.52, 2.04);
      ctx.beginPath();
      ctx.moveTo(sX0.x, sX0.y);
      ctx.lineTo(sX1.x, sX1.y);
      ctx.moveTo(sY0.x, sY0.y);
      ctx.lineTo(sY1.x, sY1.y);
      ctx.stroke();

      // 4 corner micro rivets & subtle checker plate diamond ticks per quadrant
      drawIsoCornerRivets(ctx, x + 0.04, y + 0.04, 2.02, 0.92, 0.92, 0.06, 0.75, '#C4D0DC', zScale);
      ctx.strokeStyle = 'rgba(220, 236, 252, 0.28)';
      ctx.lineWidth = Math.max(0.6, 0.78 * zScale);
      ctx.beginPath();
      const qCenters = [[0.27, 0.27], [0.73, 0.27], [0.27, 0.73], [0.73, 0.73]];
      for (let i = 0; i < qCenters.length; i++) {
        const qx = x + qCenters[i][0];
        const qy = y + qCenters[i][1];
        const tA = Iso.gridToScreen(qx - 0.055, qy + 0.025, 2.05);
        const tB = Iso.gridToScreen(qx + 0.055, qy - 0.025, 2.05);
        const tC = Iso.gridToScreen(qx - 0.025, qy - 0.055, 2.05);
        const tD = Iso.gridToScreen(qx + 0.025, qy + 0.055, 2.05);
        ctx.moveTo(tA.x, tA.y);
        ctx.lineTo(tB.x, tB.y);
        ctx.moveTo(tC.x, tC.y);
        ctx.lineTo(tD.x, tD.y);
      }
      ctx.stroke();
    } else if (floorId === 'lounge_tile') {
      const sub = (x + y) % 2 === 0 ? '#CBC3B4' : '#BFB6A6';
      drawDetailedIsoBox(ctx, x + 0.02, y + 0.02, 0, 0.96, 0.96, 2.0, sub, { bevel: true, gradDrop: 0.04 }, zScale);
      if (isPlain) return;

      // Refined 3x3 mosaic stone paver grout lines + sunlit subtle center tile glint
      drawIsoFaceSeams(ctx, 'topX', x + 0.02, y + 0.02, 0, 0.96, 0.96, 2.0, 3, 'rgba(72, 65, 54, 0.30)', zScale);
      drawIsoFaceSeams(ctx, 'topY', x + 0.02, y + 0.02, 0, 0.96, 0.96, 2.0, 3, 'rgba(72, 65, 54, 0.30)', zScale);
      const centerPts = [
        Iso.gridToScreen(x + 0.36, y + 0.36, 2.04),
        Iso.gridToScreen(x + 0.64, y + 0.36, 2.04),
        Iso.gridToScreen(x + 0.64, y + 0.64, 2.04),
        Iso.gridToScreen(x + 0.36, y + 0.64, 2.04)
      ];
      drawPolyFace(ctx, centerPts, (x + y) % 2 === 0 ? '#D5CEC0' : '#C9C0B0', 1.0, false, false, zScale);
    } else if (floorId === 'hazard_mat') {
      // Base gunmetal frame (1.5px) + diagonal hazard corner trim + central non-slip mat (0.7px)
      drawDetailedIsoBox(ctx, x + 0.02, y + 0.02, 0, 0.96, 0.96, 1.5, '#3B4552', { bevel: true, gradDrop: 0.05 }, zScale);
      if (!isPlain) {
        const hazY = '#DFAC2E';
        const corners = [
          [0.035, 0.035], [0.815, 0.035], [0.035, 0.815], [0.815, 0.815]
        ];
        for (let i = 0; i < corners.length; i++) {
          const cx = x + corners[i][0];
          const cy = y + corners[i][1];
          const cPts = [
            Iso.gridToScreen(cx, cy, 1.54),
            Iso.gridToScreen(cx + 0.15, cy, 1.54),
            Iso.gridToScreen(cx + 0.15, cy + 0.15, 1.54),
            Iso.gridToScreen(cx, cy + 0.15, 1.54)
          ];
          drawPolyFace(ctx, cPts, hazY, 1.0, false, false, zScale);
          const diagA = Iso.gridToScreen(cx + 0.02, cy + 0.13, 1.56);
          const diagB = Iso.gridToScreen(cx + 0.13, cy + 0.02, 1.56);
          ctx.strokeStyle = Iso.resolveFaceColor('#232B35', 1.0, false, 0) || '#232B35';
          ctx.lineWidth = Math.max(0.8, 1.2 * zScale);
          ctx.beginPath();
          ctx.moveTo(diagA.x, diagA.y);
          ctx.lineTo(diagB.x, diagB.y);
          ctx.stroke();
        }
      }
      drawDetailedIsoBox(ctx, x + 0.12, y + 0.12, 1.5, 0.76, 0.76, 0.7, '#2E3540', { bevel: true, gradDrop: 0.05 }, zScale);
      if (!isPlain) {
        drawIsoFaceSeams(ctx, 'topX', x + 0.15, y + 0.15, 1.5, 0.70, 0.70, 0.7, 4, 'rgba(12, 16, 22, 0.48)', zScale);
        drawIsoFaceSeams(ctx, 'topY', x + 0.15, y + 0.15, 1.5, 0.70, 0.70, 0.7, 4, 'rgba(12, 16, 22, 0.42)', zScale);
        drawIsoCornerRivets(ctx, x + 0.13, y + 0.13, 2.22, 0.74, 0.74, 0.045, 0.65, '#9AA8B6', zScale);
      }
    }
  }

  const _circPt = { x: 0, y: 0 };

  function drawIsoCircle(ctx, cx, cy, radiusTiles, strokeColor, fillColor, lineDash, lineWidth) {
    const Iso = ZS.Iso;
    const steps = 48;
    ctx.beginPath();
    for (let i = 0; i <= steps; i++) {
      const ang = (i / steps) * Math.PI * 2;
      const gx = cx + Math.cos(ang) * radiusTiles;
      const gy = cy + Math.sin(ang) * radiusTiles;
      const p = Iso.projectTo(gx, gy, 2, _circPt);
      if (i === 0) ctx.moveTo(p.x, p.y);
      else ctx.lineTo(p.x, p.y);
    }
    ctx.closePath();
    if (fillColor) {
      ctx.fillStyle = fillColor;
      ctx.fill();
    }
    if (strokeColor) {
      ctx.strokeStyle = strokeColor;
      ctx.lineWidth = lineWidth || 1.6;
      if (lineDash && lineDash.length > 0) ctx.setLineDash(lineDash);
      else if (lineDash === undefined) ctx.setLineDash([5, 4]);
      else ctx.setLineDash([]);
      ctx.stroke();
      ctx.setLineDash([]);
    }
  }

  function drawFloodlightConeOverlay(ctx, cx, cy, dir, beamLen, halfAng, auraR, P, zScale) {
    const Iso = ZS.Iso;
    if (auraR > 0) {
      drawIsoCircle(ctx, cx, cy, auraR, P.goldStroke, P.goldFill);
    }
    const len = Math.max(1.5, beamLen || 5.5);
    const hAng = Math.max(0.15, halfAng || Math.PI * 0.22);
    const normDir = ((((dir != null ? (dir | 0) : 0) % 4) + 4) % 4);
    const ang = normDir * (Math.PI * 0.5);
    const a0 = ang - hAng;
    const a1 = ang + hAng;
    const steps = 14;
    const cP = Iso.gridToScreen(cx, cy, 0);
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(cP.x, cP.y);
    for (let i = 0; i <= steps; i++) {
      const a = a0 + ((a1 - a0) * i) / steps;
      const p = Iso.gridToScreen(cx + Math.cos(a) * len, cy + Math.sin(a) * len, 0);
      ctx.lineTo(p.x, p.y);
    }
    ctx.closePath();
    ctx.fillStyle = 'rgba(255, 224, 130, 0.16)';
    ctx.fill();
    ctx.strokeStyle = 'rgba(255, 232, 150, 0.85)';
    ctx.lineWidth = Math.max(1.4, 1.6 * (zScale || 1));
    ctx.stroke();
    const tipP = Iso.gridToScreen(cx + Math.cos(ang) * Math.min(len, 2.2), cy + Math.sin(ang) * Math.min(len, 2.2), 0);
    ctx.beginPath();
    ctx.moveTo(cP.x, cP.y);
    ctx.lineTo(tipP.x, tipP.y);
    ctx.setLineDash([4, 3]);
    ctx.strokeStyle = 'rgba(255, 240, 170, 0.9)';
    ctx.lineWidth = Math.max(1.2, 1.3 * (zScale || 1));
    ctx.stroke();
    ctx.restore();
  }

  function clipPlateauTopPoly(ctx, tx, ty, state) {
    const Iso = ZS.Iso;
    const expNorth = !isNeighborPlateau(state, tx, ty - 1) && !isNeighborRampInto(state, tx, ty - 1, tx, ty);
    const expWest = !isNeighborPlateau(state, tx - 1, ty) && !isNeighborRampInto(state, tx - 1, ty, tx, ty);
    const expSouth = !isNeighborPlateau(state, tx, ty + 1) && !isNeighborRampInto(state, tx, ty + 1, tx, ty);
    const expEast = !isNeighborPlateau(state, tx + 1, ty) && !isNeighborRampInto(state, tx + 1, ty, tx, ty);
    const inset = 0.075;
    const bev = 0.10;
    const w = expWest ? tx + inset : tx;
    const e = expEast ? tx + 1 - inset : tx + 1;
    const n = expNorth ? ty + inset : ty;
    const s = expSouth ? ty + 1 - inset : ty + 1;
    const pts = [];
    if (expWest && expNorth) { pts.push([w, n + bev], [w + bev, n]); } else { pts.push([w, n]); }
    if (expNorth && expEast) { pts.push([e - bev, n], [e, n + bev]); } else { pts.push([e, n]); }
    if (expEast && expSouth) { pts.push([e, s - bev], [e - bev, s]); } else { pts.push([e, s]); }
    if (expSouth && expWest) { pts.push([w + bev, s], [w, s - bev]); } else { pts.push([w, s]); }
    ctx.beginPath();
    for (let i = 0; i < pts.length; i++) {
      const p = Iso.gridToScreen(pts[i][0], pts[i][1], 0);
      if (i === 0) ctx.moveTo(p.x, p.y);
      else ctx.lineTo(p.x, p.y);
    }
    ctx.closePath();
    ctx.clip();
  }

  function isDirectFireDef(def) {
    if (!def) return false;
    if (def.id === 'missile_pod' || def.projType === 'rocket') {
      return false;
    }
    return def.id === 'command_hq' || def.subType === 'manned' || def.subType === 'turret';
  }

  function drawPeakShadowSectors(ctx, state, cx, cy, maxRange, zScale) {
    const tGrid = state && state.terrainGrid;
    if (!tGrid || !(maxRange > 0.5)) return;
    const N = ZS.DATA.GRID_SIZE;
    const Iso = ZS.Iso;
    const minX = Math.max(0, Math.floor(cx - maxRange));
    const maxX = Math.min(N - 1, Math.ceil(cx + maxRange));
    const minY = Math.max(0, Math.floor(cy - maxRange));
    const maxY = Math.min(N - 1, Math.ceil(cy + maxRange));

    ctx.save();
    for (let py = minY; py <= maxY; py++) {
      const row = tGrid[py];
      if (!row) continue;
      for (let px = minX; px <= maxX; px++) {
        const t = row[px];
        if (!t || t.kind !== 'rock' || !t.isPeak) continue;
        const ox = px + 0.5;
        const oy = py + 0.5;
        const dx = ox - cx;
        const dy = oy - cy;
        const dist = Math.hypot(dx, dy);
        if (dist < 0.45 || dist >= maxRange - 0.15) continue;
        const ang0 = Math.atan2(dy, dx);
        const halfAng = Math.asin(Math.min(0.90, 0.45 / dist));
        const rStart = Math.max(0.45, dist + 0.15);
        if (rStart >= maxRange) continue;

        const steps = 10;
        ctx.beginPath();
        for (let s = 0; s <= steps; s++) {
          const a = (ang0 - halfAng) + (halfAng * 2 * s) / steps;
          const p = Iso.gridToScreen(cx + Math.cos(a) * rStart, cy + Math.sin(a) * rStart, 2);
          if (s === 0) ctx.moveTo(p.x, p.y);
          else ctx.lineTo(p.x, p.y);
        }
        for (let s = steps; s >= 0; s--) {
          const a = (ang0 - halfAng) + (halfAng * 2 * s) / steps;
          const p = Iso.gridToScreen(cx + Math.cos(a) * maxRange, cy + Math.sin(a) * maxRange, 2);
          ctx.lineTo(p.x, p.y);
        }
        ctx.closePath();
        ctx.fillStyle = 'rgba(255, 77, 109, 0.17)';
        ctx.fill();

        const pA0 = Iso.gridToScreen(cx + Math.cos(ang0 - halfAng) * rStart, cy + Math.sin(ang0 - halfAng) * rStart, 2);
        const pA1 = Iso.gridToScreen(cx + Math.cos(ang0 - halfAng) * maxRange, cy + Math.sin(ang0 - halfAng) * maxRange, 2);
        const pB0 = Iso.gridToScreen(cx + Math.cos(ang0 + halfAng) * rStart, cy + Math.sin(ang0 + halfAng) * rStart, 2);
        const pB1 = Iso.gridToScreen(cx + Math.cos(ang0 + halfAng) * maxRange, cy + Math.sin(ang0 + halfAng) * maxRange, 2);
        ctx.strokeStyle = 'rgba(255, 77, 109, 0.56)';
        ctx.lineWidth = Math.max(1.1, 1.3 * zScale);
        ctx.setLineDash([4, 3]);
        ctx.beginPath();
        ctx.moveTo(pA0.x, pA0.y);
        ctx.lineTo(pA1.x, pA1.y);
        ctx.moveTo(pB0.x, pB0.y);
        ctx.lineTo(pB1.x, pB1.y);
        ctx.stroke();
        ctx.setLineDash([]);
      }
    }
    ctx.restore();
  }

  function drawCombatRangeOverlay(ctx, state, def, cx, cy, maxRange, minRange, zScale) {
    const Iso = ZS.Iso;
    const P = ZS.DATA.PALETTE;
    const minR = minRange > 0.1 && minRange < maxRange - 0.1 ? minRange : 0;

    if (minR > 0) {
      const steps = 48;
      ctx.save();
      ctx.beginPath();
      for (let i = 0; i <= steps; i++) {
        const ang = (i / steps) * Math.PI * 2;
        const p = Iso.gridToScreen(cx + Math.cos(ang) * maxRange, cy + Math.sin(ang) * maxRange, 2);
        if (i === 0) ctx.moveTo(p.x, p.y);
        else ctx.lineTo(p.x, p.y);
      }
      ctx.closePath();
      for (let i = steps; i >= 0; i--) {
        const ang = (i / steps) * Math.PI * 2;
        const p = Iso.gridToScreen(cx + Math.cos(ang) * minR, cy + Math.sin(ang) * minR, 2);
        if (i === steps) ctx.moveTo(p.x, p.y);
        else ctx.lineTo(p.x, p.y);
      }
      ctx.closePath();
      ctx.fillStyle = P.rangeFill;
      ctx.fill('evenodd');
      ctx.restore();

      drawIsoCircle(ctx, cx, cy, minR, P.danger, 'rgba(255, 77, 109, 0.10)', [5, 4], Math.max(1.5, 1.7 * zScale));
      drawIsoCircle(ctx, cx, cy, maxRange, P.rangeStroke, null);
    } else {
      drawIsoCircle(ctx, cx, cy, maxRange, P.rangeStroke, P.rangeFill);
    }

    if (isDirectFireDef(def)) {
      drawPeakShadowSectors(ctx, state, cx, cy, maxRange, zScale);
    }
  }

  function drawDualRangeRings(ctx, cx, cy, groundR, mountR, zScale) {
    const Iso = ZS.Iso;
    const steps = 48;
    // Outer mounted solid circle + inner ground hole -> 6% white annulus band
    ctx.save();
    ctx.beginPath();
    for (let i = 0; i <= steps; i++) {
      const ang = (i / steps) * Math.PI * 2;
      const p = Iso.gridToScreen(cx + Math.cos(ang) * mountR, cy + Math.sin(ang) * mountR, 2);
      if (i === 0) ctx.moveTo(p.x, p.y);
      else ctx.lineTo(p.x, p.y);
    }
    ctx.closePath();
    if (groundR > 0.1 && groundR < mountR - 0.05) {
      for (let i = steps; i >= 0; i--) {
        const ang = (i / steps) * Math.PI * 2;
        const p = Iso.gridToScreen(cx + Math.cos(ang) * groundR, cy + Math.sin(ang) * groundR, 2);
        if (i === steps) ctx.moveTo(p.x, p.y);
        else ctx.lineTo(p.x, p.y);
      }
      ctx.closePath();
      ctx.fillStyle = 'rgba(255, 255, 255, 0.06)';
      ctx.fill('evenodd');
    }
    ctx.restore();

    if (groundR > 0.1) {
      drawIsoCircle(ctx, cx, cy, groundR, 'rgba(255, 255, 255, 0.58)', null, [4, 4], 1.4);
    }
    drawIsoCircle(ctx, cx, cy, mountR, 'rgba(255, 255, 255, 0.92)', null, [], Math.max(1.6, 1.8 * zScale));
  }

  function drawWallPillarHighlight(ctx, tx, ty, tier, fillColor, strokeColor, lineWidth) {
    const Iso = ZS.Iso;
    const zTop = tier >= 3 ? 25.4 : 15.2;
    const pad = tier >= 3 ? 0.25 : 0.27;
    const size = tier >= 3 ? 0.50 : 0.46;
    const pts = [
      Iso.gridToScreen(tx + pad, ty + pad, zTop),
      Iso.gridToScreen(tx + pad + size, ty + pad, zTop),
      Iso.gridToScreen(tx + pad + size, ty + pad + size, zTop),
      Iso.gridToScreen(tx + pad, ty + pad + size, zTop)
    ];
    ctx.save();
    ctx.beginPath();
    pts.forEach((p, idx) => (idx === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
    ctx.closePath();
    if (fillColor) {
      ctx.fillStyle = fillColor;
      ctx.fill();
    }
    if (strokeColor) {
      ctx.strokeStyle = strokeColor;
      ctx.lineWidth = lineWidth || 2.2;
      ctx.stroke();
    }
    ctx.restore();
  }

  function isRockAt(state, x, y) {
    const g = state && state.terrainGrid;
    const t = g && g[y] && g[y][x];
    return !!(t && t.kind === 'rock');
  }

  function drawRockTile(ctx, tx, ty, tCell, state, P, isSil, zScale) {
    let mask = 0;
    if (isRockAt(state, tx, ty - 1)) mask |= 1;
    if (isRockAt(state, tx + 1, ty)) mask |= 2;
    if (isRockAt(state, tx, ty + 1)) mask |= 4;
    if (isRockAt(state, tx - 1, ty)) mask |= 8;
    const isPeak = !!(tCell && tCell.isPeak);
    const variant = (tCell && tCell.variant != null) ? tCell.variant : ((tx * 5 + ty * 7) & 7);
    const flip = (tCell && tCell.flip) ? 1 : 0;
    if (!isSil && ZS.MiniatureBg && ZS.MiniatureBg.tryDrawRockTile) {
      if (ZS.MiniatureBg.tryDrawRockTile(ctx, tx, ty, isPeak, variant, flip, mask, zScale)) return;
    }
    ZS.Iso.drawTilePoly(ctx, tx + 0.14, ty + 0.14, 2, isSil ? '#949EA8' : '#4B525B', 'rgba(15, 23, 42, 0.35)', 1.0);
  }

  function isNeighborPlateau(state, nx, ny) {
    const tGrid = state && state.terrainGrid;
    const c = tGrid && tGrid[ny] && tGrid[ny][nx];
    return !!(c && c.kind === 'plateau');
  }

  function isNeighborRampInto(state, nx, ny, tx, ty) {
    const tGrid = state && state.terrainGrid;
    const c = tGrid && tGrid[ny] && tGrid[ny][nx];
    if (!c || c.kind !== 'ramp' || !c.rampDir) return false;
    return nx + c.rampDir.dx === tx && ny + c.rampDir.dy === ty;
  }

  function drawPlateauTile(ctx, tx, ty, tCell, state, P, isSil, zScale) {
    const Iso = ZS.Iso;
    const elev = ZS.DATA.PLATEAU_ELEV_Z != null ? ZS.DATA.PLATEAU_ELEV_Z : 10;
    const expNorth = !isNeighborPlateau(state, tx, ty - 1) && !isNeighborRampInto(state, tx, ty - 1, tx, ty);
    const expWest = !isNeighborPlateau(state, tx - 1, ty) && !isNeighborRampInto(state, tx - 1, ty, tx, ty);
    const expSouth = !isNeighborPlateau(state, tx, ty + 1) && !isNeighborRampInto(state, tx, ty + 1, tx, ty);
    const expEast = !isNeighborPlateau(state, tx + 1, ty) && !isNeighborRampInto(state, tx + 1, ty, tx, ty);

    const connMask = (!expNorth ? 1 : 0) | (!expEast ? 2 : 0) | (!expSouth ? 4 : 0) | (!expWest ? 8 : 0);
    const drew =
      !isSil &&
      ZS.MiniatureBg &&
      ZS.MiniatureBg.tryDrawPlateauTile &&
      ZS.MiniatureBg.tryDrawPlateauTile(ctx, tx, ty, connMask, zScale);
    if (!drew) {
      Iso.drawTilePoly(ctx, tx, ty, elev, isSil ? '#DFE5EC' : '#577054', 'rgba(16, 22, 18, 0.35)', 1.0);
    }

    const fid = state && state.floorGrid && state.floorGrid[ty] && state.floorGrid[ty][tx];
    if (fid && !isSil) {
      const prevElev = Iso.getElevationOffset ? Iso.getElevationOffset() : 0;
      Iso.setElevationOffset(elev);
      ctx.save();
      try {
        clipPlateauTopPoly(ctx, tx, ty, state);
        drawFloorTile(ctx, tx, ty, fid, zScale, state);
      } finally {
        ctx.restore();
        Iso.setElevationOffset(prevElev);
      }
    }
  }

  function drawRampTile(ctx, tx, ty, tCell, state, P, isSil, zScale) {
    const dir = (tCell && tCell.rampDir) || { dx: 1, dy: 0 };
    const dx = dir.dx || 0;
    const dy = dir.dy || 0;
    if (!isSil && ZS.MiniatureBg && ZS.MiniatureBg.tryDrawRampTile) {
      if (ZS.MiniatureBg.tryDrawRampTile(ctx, tx, ty, dx, dy, zScale)) return;
    }
    ZS.Iso.drawTilePoly(ctx, tx, ty, 3, isSil ? '#C8D0D8' : '#6B665D', 'rgba(16, 22, 18, 0.3)', 1.0);
  }

  function drawHoverOverlay(ctx, state, uiState, tx, ty, zScale) {
    const Iso = ZS.Iso;
    const DATA = ZS.DATA;
    const P = DATA.PALETTE;

    if (uiState.activeSkill === 'airstrike') {
      drawIsoCircle(ctx, tx + 0.5, ty + 0.5, 2.5, P.danger, P.dangerFill);
      return;
    }

    if (state.phase !== 'day') {
      Iso.drawTilePoly(ctx, tx, ty, 2, P.hoverFill, P.hoverStroke, 1.5);
      return;
    }

    if (uiState.mode === 'remove') {
      Iso.drawTilePoly(ctx, tx, ty, 2, P.dangerFill, P.danger, 2);
      return;
    }

    if (uiState.mode === 'move') {
      if (uiState.movingSource) {
        const srcCell = state.structGrid[uiState.movingSource.ty] && state.structGrid[uiState.movingSource.ty][uiState.movingSource.tx];
        const srcUnit = srcCell && (srcCell.mounted || srcCell);
        const srcDef = srcUnit ? DATA.ITEMS[srcUnit.id] : null;
        const dest = state.structGrid[ty] && state.structGrid[ty][tx];
        const destTerrain = ZS.Game.getTerrainAt ? ZS.Game.getTerrainAt(tx, ty) : (state.terrainGrid && state.terrainGrid[ty] && state.terrainGrid[ty][tx]);
        const inBounds = tx > 0 && ty > 0 && tx < DATA.GRID_SIZE - 1 && ty < DATA.GRID_SIZE - 1;
        let terrainOk = true;
        if (destTerrain) {
          if (destTerrain.kind === 'rock') terrainOk = false;
          else if (destTerrain.kind === 'ramp' && (!srcDef || (srcDef.id !== 'barricade_wall' && srcDef.id !== 'tactical_gate') || (srcUnit.level || 1) > 1)) terrainOk = false;
        }
        const canMountDest = !!(terrainOk && dest && srcDef && srcDef.canMountOnWall && dest.id === 'barricade_wall' && (dest.level || 1) >= 2 && !dest.mounted);
        const canDrop = inBounds && terrainOk && (!dest || canMountDest);
        if (inBounds && terrainOk && dest && dest.id === 'barricade_wall' && (dest.level || 1) >= 2 && srcDef && srcDef.canMountOnWall) {
          drawWallPillarHighlight(
            ctx,
            tx,
            ty,
            dest.level || 2,
            canDrop ? 'rgba(74, 222, 128, 0.18)' : 'rgba(255, 77, 109, 0.18)',
            canDrop ? P.health : P.danger,
            2.2
          );
          if (canDrop && srcDef.range && ZS.Game.getStructureEffectiveStats) {
            const groundEff = ZS.Game.getStructureEffectiveStats(srcUnit, tx, ty, undefined, false);
            const mountEff = ZS.Game.getStructureEffectiveStats(srcUnit, tx, ty, undefined, true);
            drawDualRangeRings(ctx, tx + 0.5, ty + 0.5, groundEff.range, mountEff.range, zScale);
            if (isDirectFireDef(srcDef)) {
              drawPeakShadowSectors(ctx, state, tx + 0.5, ty + 0.5, mountEff.range, zScale);
            }
          } else if (canDrop && srcDef.aura && srcDef.aura.radius && ZS.Game.getStructureEffectiveStats) {
            const mEff = ZS.Game.getStructureEffectiveStats(srcUnit, tx, ty, undefined, true);
            const auraR = mEff.auraRadius || (srcDef.aura.radius + 0.4);
            if (srcDef.id === 'led_floodlight') {
              const moveDir = uiState.surfaceBuildDir != null ? uiState.surfaceBuildDir : (srcUnit.dir || 0);
              drawFloodlightConeOverlay(ctx, tx + 0.5, ty + 0.5, moveDir, mEff.lightRadius || 6.3, mEff.beamHalfAngle || Math.PI * 0.22, auraR, P, zScale);
            } else {
              drawIsoCircle(ctx, tx + 0.5, ty + 0.5, auraR, P.goldStroke, P.goldFill);
            }
          }
        } else {
          Iso.drawTilePoly(
            ctx,
            tx,
            ty,
            2,
            canDrop ? P.healthFill : P.dangerFill,
            canDrop ? P.health : P.danger,
            2
          );
          if (inBounds && canDrop && srcDef && !(uiState.movingSource.tx === tx && uiState.movingSource.ty === ty)) {
            const eff = ZS.Game.getStructureEffectiveStats ? ZS.Game.getStructureEffectiveStats(srcUnit, tx, ty, undefined, false) : null;
            const moveRange = eff ? eff.range : srcDef.range;
            const moveMinRange = (eff && eff.minRange) || srcDef.minRange || 0;
            const moveAuraR = (eff && eff.auraRadius) || (srcDef.aura && srcDef.aura.radius);
            const srcProf = eff && eff.prof ? eff.prof : (ZS.Game.getStructLevelProfile ? ZS.Game.getStructLevelProfile(srcDef, srcUnit.level || 1) : null);
            const moveGateR = (srcProf && srcProf.gateSlowRadius) || srcDef.gateSlowRadius;
            if (moveRange > 0) {
              drawCombatRangeOverlay(ctx, state, srcDef, tx + 0.5, ty + 0.5, moveRange, moveMinRange, zScale);
            }
            if (moveAuraR > 0) {
              if (srcDef.id === 'led_floodlight') {
                const moveDir = uiState.surfaceBuildDir != null ? uiState.surfaceBuildDir : (srcUnit.dir || 0);
                drawFloodlightConeOverlay(ctx, tx + 0.5, ty + 0.5, moveDir, (eff && eff.lightRadius) || 5.5, (eff && eff.beamHalfAngle) || Math.PI * 0.22, moveAuraR, P, zScale);
              } else {
                drawIsoCircle(ctx, tx + 0.5, ty + 0.5, moveAuraR, P.goldStroke, P.goldFill);
              }
            }
            if (moveGateR > 0) {
              drawIsoCircle(ctx, tx + 0.5, ty + 0.5, moveGateR, P.rangeStroke, 'rgba(255, 255, 255, 0.08)');
            }
          }
        }
      } else {
        Iso.drawTilePoly(ctx, tx, ty, 2, P.selectFill, P.selectStroke, 2);
      }
      return;
    }

    if (uiState.selectedItemId) {
      const def = DATA.ITEMS[uiState.selectedItemId];
      if (!def) return;
      const check = ZS.Game.canPlaceItem(uiState.selectedItemId, tx, ty);
      const existing = state.structGrid[ty] && state.structGrid[ty][tx];

      if (existing && existing.id === 'barricade_wall' && (existing.level || 1) >= 2 && def.canMountOnWall) {
        drawWallPillarHighlight(
          ctx,
          tx,
          ty,
          existing.level || 2,
          check.ok ? 'rgba(74, 222, 128, 0.18)' : 'rgba(255, 77, 109, 0.18)',
          check.ok ? P.health : P.danger,
          2.2 * Math.min(1.2, zScale)
        );
        if (check.ok && def.range && ZS.Game.getStructureEffectiveStats) {
          const previewStub = { id: def.id, level: 1, hp: def.maxHp || 100, maxHp: def.maxHp || 100 };
          const groundEff = ZS.Game.getStructureEffectiveStats(previewStub, tx, ty, undefined, false);
          const mountEff = ZS.Game.getStructureEffectiveStats(previewStub, tx, ty, undefined, true);
          drawDualRangeRings(ctx, tx + 0.5, ty + 0.5, groundEff.range, mountEff.range, zScale);
          if (isDirectFireDef(def)) {
            drawPeakShadowSectors(ctx, state, tx + 0.5, ty + 0.5, mountEff.range, zScale);
          }
        } else if (check.ok && def.aura && def.aura.radius && ZS.Game.getStructureEffectiveStats) {
          const buildDir = uiState.surfaceBuildDir || 0;
          const previewStub = { id: def.id, level: 1, dir: buildDir, aimAngle: buildDir * (Math.PI * 0.5), hp: def.maxHp || 100, maxHp: def.maxHp || 100 };
          const mEff = ZS.Game.getStructureEffectiveStats(previewStub, tx, ty, undefined, true);
          const auraR = mEff.auraRadius || (def.aura.radius + 0.4);
          if (def.id === 'led_floodlight') {
            drawFloodlightConeOverlay(ctx, tx + 0.5, ty + 0.5, buildDir, mEff.lightRadius || 6.3, mEff.beamHalfAngle || Math.PI * 0.22, auraR, P, zScale);
          } else {
            drawIsoCircle(ctx, tx + 0.5, ty + 0.5, auraR, P.goldStroke, P.goldFill);
          }
        }
        return;
      }

      Iso.drawTilePoly(
        ctx,
        tx,
        ty,
        2,
        check.ok ? P.healthFill : P.dangerFill,
        check.ok ? P.health : P.danger,
        2 * Math.min(1.2, zScale)
      );
      if (check.autoUnderlay && existing) {
        const eDef = DATA.ITEMS[existing.id];
        if (eDef && eDef.range) {
          const groundEff = ZS.Game.getStructureEffectiveStats(existing, tx, ty, undefined, false);
          const mountEff = ZS.Game.getStructureEffectiveStats(existing, tx, ty, undefined, true);
          drawDualRangeRings(ctx, tx + 0.5, ty + 0.5, groundEff.range, mountEff.range, zScale);
          if (isDirectFireDef(eDef)) {
            drawPeakShadowSectors(ctx, state, tx + 0.5, ty + 0.5, mountEff.range, zScale);
          }
        } else if (eDef && eDef.aura && eDef.aura.radius) {
          const mEff = ZS.Game.getStructureEffectiveStats(existing, tx, ty, undefined, true);
          const auraR = mEff.auraRadius || (eDef.aura.radius + 0.4);
          if (eDef.id === 'led_floodlight') {
            drawFloodlightConeOverlay(ctx, tx + 0.5, ty + 0.5, existing.dir || 0, mEff.lightRadius || 6.3, mEff.beamHalfAngle || Math.PI * 0.22, auraR, P, zScale);
          } else {
            drawIsoCircle(ctx, tx + 0.5, ty + 0.5, auraR, P.goldStroke, P.goldFill);
          }
        }
      } else {
        const previewLv =
          def.id === 'field_tent' && state.freeVouchers && state.freeVouchers.shelter_pod > 0
            ? 3
            : def.id === 'shelter_pod'
            ? 3
            : 1;
        const buildDir = uiState.surfaceBuildDir || 0;
        const previewStub = {
          id: def.id === 'shelter_pod' ? 'field_tent' : def.id,
          level: previewLv,
          dir: def.id === 'led_floodlight' ? buildDir : 0,
          aimAngle: def.id === 'led_floodlight' ? buildDir * (Math.PI * 0.5) : 0,
          hp: def.maxHp || 100,
          maxHp: def.maxHp || 100
        };
        const eff = ZS.Game.getStructureEffectiveStats ? ZS.Game.getStructureEffectiveStats(previewStub, tx, ty, undefined, false) : null;
        const tier1Prof = (eff && eff.prof) || (ZS.Game.getStructLevelProfile ? ZS.Game.getStructLevelProfile(def, 1) : null);
        const buildRange = (eff && eff.range) || def.range;
        const buildMinRange = (eff && eff.minRange) || def.minRange || 0;
        const auraR = (eff && eff.auraRadius) || (tier1Prof && tier1Prof.auraRadius) || (def.aura && def.aura.radius);
        const gateSlowR = (tier1Prof && tier1Prof.gateSlowRadius) || def.gateSlowRadius;
        if (buildRange > 0) {
          drawCombatRangeOverlay(ctx, state, def, tx + 0.5, ty + 0.5, buildRange, buildMinRange, zScale);
        }
        if (auraR > 0) {
          if (def.id === 'led_floodlight') {
            drawFloodlightConeOverlay(ctx, tx + 0.5, ty + 0.5, buildDir, (eff && eff.lightRadius) || 5.5, (eff && eff.beamHalfAngle) || Math.PI * 0.22, auraR, P, zScale);
          } else {
            drawIsoCircle(ctx, tx + 0.5, ty + 0.5, auraR, P.goldStroke, P.goldFill);
          }
        }
        if (gateSlowR > 0) {
          drawIsoCircle(ctx, tx + 0.5, ty + 0.5, gateSlowR, P.rangeStroke, 'rgba(255, 255, 255, 0.08)');
        }
      }
    } else {
      Iso.drawTilePoly(ctx, tx, ty, 2, P.hoverFill, P.hoverStroke, 1.2);
    }
  }

  function drawBuildGhost(ctx, state, uiState, tx, ty, timeSec, zScale) {
    let previewObj = null;
    let previewMountHost = null;
    const tCell = state && state.terrainGrid && state.terrainGrid[ty] && state.terrainGrid[ty][tx];

    if (uiState.mode === 'build' && uiState.selectedItemId) {
      const def = ZS.DATA.ITEMS[uiState.selectedItemId];
      if (def && def.layer === 'floor') {
        if (ZS.Game.canPlaceItem && ZS.Game.canPlaceItem(uiState.selectedItemId, tx, ty).ok) {
          ctx.save();
          ctx.globalAlpha = 0.58;
          if (tCell && tCell.kind === 'plateau') {
            clipPlateauTopPoly(ctx, tx, ty, state);
          }
          drawFloorTile(ctx, tx, ty, def.id, zScale, state);
          ctx.restore();
        }
        return;
      }
      if (def && def.layer === 'struct') {
        const existing = state.structGrid[ty] && state.structGrid[ty][tx];
        const fDir = def.id === 'led_floodlight' ? (uiState.surfaceBuildDir || 0) : 0;
        const fAim = def.id === 'led_floodlight' ? fDir * (Math.PI * 0.5) : 0;
        const blockedByTerrain = !!(tCell && (tCell.kind === 'rock' || (tCell.kind === 'ramp' && def.id !== 'barricade_wall' && def.id !== 'tactical_gate')));
        if (!existing && !blockedByTerrain) {
          const previewLv =
            def.id === 'field_tent' && state.freeVouchers && state.freeVouchers.shelter_pod > 0
              ? 3
              : def.id === 'shelter_pod'
              ? 3
              : 1;
          previewObj = { id: def.id === 'shelter_pod' ? 'field_tent' : def.id, level: previewLv, hp: 100, maxHp: 100, dir: fDir, aimAngle: fAim };
        } else if (ZS.Game.canPlaceItem) {
          const check = ZS.Game.canPlaceItem(uiState.selectedItemId, tx, ty);
          if (check.ok && check.mountOnWall) {
            previewMountHost = { wallLv: existing.level || 2, unit: { id: def.id, level: 1, hp: 100, maxHp: 100, dir: fDir, aimAngle: fAim } };
          } else if (check.ok && check.autoUnderlay) {
            previewObj = { id: 'barricade_wall', level: 2, hp: 360, maxHp: 360, mounted: { ...existing, buildAnimTimer: 0 } };
          }
        }
      }
    } else if (uiState.mode === 'move' && uiState.movingSource) {
      const srcCell = state.structGrid[uiState.movingSource.ty] && state.structGrid[uiState.movingSource.ty][uiState.movingSource.tx];
      const src = srcCell && (srcCell.mounted || srcCell);
      const srcDef = src ? ZS.DATA.ITEMS[src.id] : null;
      const dest = state.structGrid[ty] && state.structGrid[ty][tx];
      if (src && !(uiState.movingSource.tx === tx && uiState.movingSource.ty === ty)) {
        const mDir = src.id === 'led_floodlight'
          ? (uiState.surfaceBuildDir != null ? uiState.surfaceBuildDir : (src.dir || 0))
          : (src.dir || 0);
        const mAim = src.id === 'led_floodlight' ? mDir * (Math.PI * 0.5) : (src.aimAngle || 0);
        const blockedByTerrain = !!(tCell && (tCell.kind === 'rock' || (tCell.kind === 'ramp' && ((src.id !== 'barricade_wall' && src.id !== 'tactical_gate') || (src.level || 1) > 1))));
        if (!dest && !blockedByTerrain) {
          previewObj = { id: src.id, level: src.level || 1, rank: src.rank || 0, hp: 100, maxHp: 100, dir: mDir, aimAngle: mAim };
        } else if (!blockedByTerrain && dest && srcDef && srcDef.canMountOnWall && dest.id === 'barricade_wall' && (dest.level || 1) >= 2 && !dest.mounted) {
          previewMountHost = {
            wallLv: dest.level || 2,
            unit: { id: src.id, level: src.level || 1, rank: src.rank || 0, hp: 100, maxHp: 100, dir: mDir, aimAngle: mAim }
          };
        }
      }
    }

    if (previewObj) {
      ctx.save();
      ctx.globalAlpha = 0.58;
      R.drawStructure(ctx, previewObj, tx, ty, state, true, timeSec, zScale);
      ctx.restore();
    } else if (previewMountHost) {
      ctx.save();
      ctx.globalAlpha = 0.58;
      const mBaseZ = previewMountHost.wallLv >= 3 ? 25.4 : 15.2;
      R.drawMountedUnit(ctx, previewMountHost.unit, tx, ty, mBaseZ, state, true, timeSec, zScale);
      ctx.restore();
    }
  }

  function getStructVisualTopZ(id, level) {
    switch (id) {
      case 'command_hq': return level >= 5 ? 56 : level === 4 ? 48 : level >= 3 ? 40 : level === 2 ? 34 : 36;
      case 'barricade_wall': return level >= 3 ? 27.7 : level === 2 ? 14 : 10.9;
      case 'tactical_gate': return [16.5, 26.5, 28.0][Math.min(3, Math.max(1, level || 1)) - 1];
      case 'hesco_wall': return level >= 3 ? 19 : 14;
      case 'blast_wall': return level >= 3 ? 29 : 25;
      case 'razor_pad': return [5.4, 5.8, 6.45][Math.min(3, Math.max(1, level || 1)) - 1];
      case 'rifle_bunker': return level >= 3 ? 26 : 23;
      case 'shotgun_post': return 23;
      case 'sniper_tower': return 60;
      case 'vulcan_turret': return level >= 2 ? 24 : 21;
      case 'missile_pod': return level >= 3 ? 28 : 25;
      case 'solar_array': return [12, 17, 24][Math.min(3, Math.max(1, level || 1)) - 1];
      case 'wind_turbine': return [34, 46, 60][Math.min(3, Math.max(1, level || 1)) - 1];
      case 'battery_bank': return [14, 22, 33][Math.min(3, Math.max(1, level || 1)) - 1];
      case 'field_tent': return [16, 19, 22, 32][Math.min(4, Math.max(1, level || 1)) - 1];
      case 'supply_workshop': return [17, 21, 25, 34][Math.min(4, Math.max(1, level || 1)) - 1];
      case 'research_lab': return [17, 21, 25, 34][Math.min(4, Math.max(1, level || 1)) - 1];
      case 'shelter_pod': return 22;
      case 'led_floodlight': return [22, 28, 34][Math.min(3, Math.max(1, level || 1)) - 1];
      case 'urban_planter': return 32;
      case 'vending_machine': return 23;
      case 'repair_bay': return [18, 25, 30][Math.min(3, Math.max(1, level || 1)) - 1];
      case 'lounge_set': return 28;
      case 'arcade_neon': return 27;
      case 'boss_trophy': return 37;
      case 'b1_bunk_bed': return 21;
      case 'b1_locker': return 22;
      case 'b1_shower_booth': return 22;
      case 'b1_air_purifier': return 21;
      case 'b1_research_desk': return 18;
      case 'b1_server_rack': return 23;
      case 'b1_specimen_bench': return 19;
      case 'b1_holo_table': return 19;
      case 'b1_pallet_rack': return 21;
      case 'b1_logistics_term': return 19;
      case 'b1_coffee_bar': return 18;
      case 'b1_media_screen': return 21;
      case 'b1_ess_rack': return 22;
      case 'b1_power_panel': return 21;
      case 'b1_backup_gen': return 22;
      case 'b1_ceiling_led': return 21;
      default: return 24;
    }
  }

  function getEffectiveStructTopZ(st) {
    if (!st) return 0;
    const lv = st.level || 1;
    let topZ = getStructVisualTopZ(st.id, lv);
    if (st.mounted) {
      const mDefTop = getStructVisualTopZ(st.mounted.id, st.mounted.level || 1);
      const deckZ = lv >= 3 ? 25.4 : 15.2;
      topZ = Math.max(topZ, deckZ + Math.min(28, mDefTop));
    }
    return topZ;
  }

  function doesStructOccludeTarget(st, sx, sy, tx, ty, state) {
    if (!st) return false;
    const dSum = (sx + sy) - (tx + ty);
    if (dSum < 1) return false;
    const dCol = Math.abs((sx - sy) - (tx - ty));
    if (dCol > 1) return false;
    const rawTopZ = getEffectiveStructTopZ(st);
    // Flat ground traps (< 10px, e.g. razor_pad 5.4..6.45) never hide behind tiles
    if (rawTopZ < 10) return false;
    const sElev = state ? getTileElevAt(state, sx + 0.5, sy + 0.5) : 0;
    const tElev = state ? getTileElevAt(state, tx + 0.5, ty + 0.5) : 0;
    const effTopZ = rawTopZ + (sElev - tElev);
    const minTopZ = dSum <= 2 ? 10 : (dSum - 1) * 15 - 3;
    return effTopZ >= minTopZ;
  }

  function doesRockOccludeTarget(rx, ry, tx, ty, state) {
    const dSum = (rx + ry) - (tx + ty);
    if (dSum < 1) return false;
    const dCol = Math.abs((rx - ry) - (tx - ty));
    if (dCol > 1) return false;
    const tRock = state && state.terrainGrid && state.terrainGrid[ry] && state.terrainGrid[ry][rx];
    const rockTopZ = tRock && tRock.isPeak
      ? (tRock.topZ || ZS.DATA.ROCK_PEAK_TOP_Z || 33)
      : ((tRock && tRock.topZ) || ZS.DATA.ROCK_TOP_Z || 16);
    const tElev = state ? getTileElevAt(state, tx + 0.5, ty + 0.5) : 0;
    const effTopZ = rockTopZ - tElev;
    const minTopZ = dSum <= 2 ? 10 : (dSum - 1) * 15 - 3;
    return effTopZ >= minTopZ;
  }

  // ===================== #6 SILHOUETTE PRIMITIVES (Top-Left 100% / 82% / 66% Shading) =====================
  function drawPolyFace(ctx, pts, hex, shadeFactor, isEmissive, withEdge, zScale) {
    const Iso = ZS.Iso;
    const f = isEmissive ? (shadeFactor >= 1 ? 1 : 0.92) : shadeFactor;
    const fill = Iso.resolveFaceColor(hex, f, !!isEmissive, 0);
    if (!fill) return;
    ctx.beginPath();
    for (let i = 0; i < pts.length; i++) {
      if (i === 0) ctx.moveTo(pts[i].x, pts[i].y);
      else ctx.lineTo(pts[i].x, pts[i].y);
    }
    ctx.closePath();
    ctx.fillStyle = fill;
    ctx.fill();
    if (withEdge !== false && !isEmissive && !window.ZS_SILHOUETTE_MODE) {
      ctx.strokeStyle = 'rgba(10, 14, 20, 0.28)';
      ctx.lineWidth = Math.max(0.65, 0.8 * zScale);
      ctx.stroke();
    }
    if (isEmissive && R.emissiveList && !window.ZS_SILHOUETTE_MODE) {
      const snap = new Array(pts.length);
      for (let i = 0; i < pts.length; i++) {
        snap[i] = { x: pts[i].x, y: pts[i].y };
      }
      R.emissiveList.push({
        kind: 'poly',
        pts: snap,
        fill,
        hex,
        alpha: R.currentEntityAlpha != null ? R.currentEntityAlpha : 1.0
      });
    }
  }

  const _ibA = { x: 0, y: 0 };
  const _ibB = { x: 0, y: 0 };
  const _ibC = { x: 0, y: 0 };
  const _ibD = { x: 0, y: 0 };
  const _ibBb = { x: 0, y: 0 };
  const _ibCb = { x: 0, y: 0 };
  const _ibDb = { x: 0, y: 0 };
  const _ibLeftQuad = [_ibD, _ibC, _ibCb, _ibDb];
  const _ibRightQuad = [_ibC, _ibB, _ibBb, _ibCb];
  const _ibTopQuad = [_ibA, _ibB, _ibC, _ibD];

  function drawIsoBox(ctx, gx, gy, z, w, d, h, hex, opts, zScale) {
    const Iso = ZS.Iso;
    const em = !!(opts && opts.emissive);
    const withEdge = !(opts && opts.edge === false);
    const noTop = !!(opts && opts.noTop);
    const zTop = z + h;
    Iso.projectTo(gx, gy, zTop, _ibA);
    Iso.projectTo(gx + w, gy, zTop, _ibB);
    Iso.projectTo(gx + w, gy + d, zTop, _ibC);
    Iso.projectTo(gx, gy + d, zTop, _ibD);
    if (h > 0) {
      Iso.projectTo(gx + w, gy, z, _ibBb);
      Iso.projectTo(gx + w, gy + d, z, _ibCb);
      Iso.projectTo(gx, gy + d, z, _ibDb);
      drawPolyFace(ctx, _ibLeftQuad, hex, 0.82, em, withEdge, zScale);
      drawPolyFace(ctx, _ibRightQuad, hex, 0.66, em, withEdge, zScale);
    }
    if (!noTop) {
      drawPolyFace(ctx, _ibTopQuad, hex, 1.0, em, withEdge, zScale);
    }
  }

  // ===================== #95 DIORAMA DETAIL KIT (Reusable Bevel & Micro-Surface Helpers) =====================
  const _dbA = { x: 0, y: 0 };
  const _dbB = { x: 0, y: 0 };
  const _dbC = { x: 0, y: 0 };
  const _dbD = { x: 0, y: 0 };
  const _dbBb = { x: 0, y: 0 };
  const _dbCb = { x: 0, y: 0 };
  const _dbDb = { x: 0, y: 0 };
  const _dbLeftQuad = [_dbD, _dbC, _dbCb, _dbDb];
  const _dbRightQuad = [_dbC, _dbB, _dbBb, _dbCb];
  const _dbTopQuad = [_dbA, _dbB, _dbC, _dbD];

  function isPlainDetailFallback() {
    return !!window.ZS_SILHOUETTE_MODE || ZS.Iso.getRenderModifiers().flash > 0.01;
  }

  function fillShadedGradFace(ctx, pts, hex, topFactor, botFactor, withEdge, zScale) {
    const Iso = ZS.Iso;
    const cTop = Iso.resolveFaceColor(hex, topFactor, false, 0);
    const cBot = Iso.resolveFaceColor(hex, botFactor, false, 0);
    if (!cTop || !cBot) return;
    let minY = pts[0].y;
    let maxY = pts[0].y;
    for (let i = 1; i < pts.length; i++) {
      if (pts[i].y < minY) minY = pts[i].y;
      if (pts[i].y > maxY) maxY = pts[i].y;
    }
    ctx.beginPath();
    for (let i = 0; i < pts.length; i++) {
      if (i === 0) ctx.moveTo(pts[i].x, pts[i].y);
      else ctx.lineTo(pts[i].x, pts[i].y);
    }
    ctx.closePath();
    if (maxY - minY > 1.5) {
      const grad = ctx.createLinearGradient(0, minY, 0, maxY);
      grad.addColorStop(0, cTop);
      grad.addColorStop(1, cBot);
      ctx.fillStyle = grad;
    } else {
      ctx.fillStyle = cTop;
    }
    ctx.fill();
    if (withEdge !== false) {
      ctx.strokeStyle = 'rgba(10, 14, 20, 0.30)';
      ctx.lineWidth = Math.max(0.65, 0.78 * zScale);
      ctx.stroke();
    }
  }

  function drawDetailedIsoBox(ctx, gx, gy, z, w, d, h, hex, opts, zScale) {
    const o = opts || {};
    if (o.emissive || isPlainDetailFallback()) {
      drawIsoBox(ctx, gx, gy, z, w, d, h, hex, o, zScale);
      return;
    }
    const Iso = ZS.Iso;
    const withEdge = o.edge !== false;
    const noTop = !!o.noTop;
    const bevel = o.bevel !== false;
    const groundCrease = !!o.groundCrease;
    const gradDrop = o.gradDrop != null ? o.gradDrop : 0.085;
    const zTop = z + h;

    Iso.projectTo(gx, gy, zTop, _dbA);
    Iso.projectTo(gx + w, gy, zTop, _dbB);
    Iso.projectTo(gx + w, gy + d, zTop, _dbC);
    Iso.projectTo(gx, gy + d, zTop, _dbD);

    if (h > 0) {
      Iso.projectTo(gx + w, gy, z, _dbBb);
      Iso.projectTo(gx + w, gy + d, z, _dbCb);
      Iso.projectTo(gx, gy + d, z, _dbDb);
      // Preserve Top 100% / Left 82% / Right 66% hierarchy with subtle top-to-bottom falloff
      fillShadedGradFace(ctx, _dbLeftQuad, hex, Math.min(0.86, 0.82 + gradDrop * 0.35), Math.max(0.70, 0.82 - gradDrop), withEdge, zScale);
      fillShadedGradFace(ctx, _dbRightQuad, hex, Math.min(0.70, 0.66 + gradDrop * 0.30), Math.max(0.54, 0.66 - gradDrop), withEdge, zScale);

      if (groundCrease) {
        ctx.strokeStyle = 'rgba(6, 10, 16, 0.42)';
        ctx.lineWidth = Math.max(0.8, 1.05 * zScale);
        ctx.beginPath();
        ctx.moveTo(_dbDb.x, _dbDb.y);
        ctx.lineTo(_dbCb.x, _dbCb.y);
        ctx.lineTo(_dbBb.x, _dbBb.y);
        ctx.stroke();
      }
    }

    if (!noTop) {
      const topHex = o.topHex || hex;
      fillShadedGradFace(ctx, _dbTopQuad, topHex, 1.03, 0.96, withEdge, zScale);
      if (bevel) {
        // 1px sunlit top-left specular bevel edge + front V-ridge crisp highlight
        ctx.strokeStyle = o.bevelColor || 'rgba(255, 255, 255, 0.32)';
        ctx.lineWidth = Math.max(0.7, 0.88 * zScale);
        ctx.lineCap = 'round';
        ctx.lineJoin = 'round';
        ctx.beginPath();
        ctx.moveTo(_dbD.x, _dbD.y);
        ctx.lineTo(_dbA.x, _dbA.y);
        ctx.lineTo(_dbB.x, _dbB.y);
        ctx.stroke();

        ctx.strokeStyle = 'rgba(255, 255, 255, 0.16)';
        ctx.lineWidth = Math.max(0.6, 0.72 * zScale);
        ctx.beginPath();
        ctx.moveTo(_dbD.x, _dbD.y);
        ctx.lineTo(_dbC.x, _dbC.y);
        ctx.stroke();
      }
    }
  }

  function drawIsoFaceSeams(ctx, face, gx, gy, z, w, d, h, divisions, seamColor, zScale) {
    if (isPlainDetailFallback() || divisions <= 1) return;
    const Iso = ZS.Iso;
    ctx.strokeStyle = seamColor || 'rgba(12, 18, 26, 0.34)';
    ctx.lineWidth = Math.max(0.55, 0.68 * zScale);
    ctx.beginPath();
    if (face === 'left') {
      const yFace = gy + d;
      for (let i = 1; i < divisions; i++) {
        const sx = gx + (w * i) / divisions;
        const p0 = Iso.gridToScreen(sx, yFace, z + 0.3);
        const p1 = Iso.gridToScreen(sx, yFace, z + h - 0.3);
        ctx.moveTo(p0.x, p0.y);
        ctx.lineTo(p1.x, p1.y);
      }
    } else if (face === 'right') {
      const xFace = gx + w;
      for (let i = 1; i < divisions; i++) {
        const sy = gy + (d * i) / divisions;
        const p0 = Iso.gridToScreen(xFace, sy, z + 0.3);
        const p1 = Iso.gridToScreen(xFace, sy, z + h - 0.3);
        ctx.moveTo(p0.x, p0.y);
        ctx.lineTo(p1.x, p1.y);
      }
    } else if (face === 'topX') {
      const zTop = z + h;
      for (let i = 1; i < divisions; i++) {
        const sx = gx + (w * i) / divisions;
        const p0 = Iso.gridToScreen(sx, gy + 0.02, zTop);
        const p1 = Iso.gridToScreen(sx, gy + d - 0.02, zTop);
        ctx.moveTo(p0.x, p0.y);
        ctx.lineTo(p1.x, p1.y);
      }
    } else if (face === 'topY') {
      const zTop = z + h;
      for (let i = 1; i < divisions; i++) {
        const sy = gy + (d * i) / divisions;
        const p0 = Iso.gridToScreen(gx + 0.02, sy, zTop);
        const p1 = Iso.gridToScreen(gx + w - 0.02, sy, zTop);
        ctx.moveTo(p0.x, p0.y);
        ctx.lineTo(p1.x, p1.y);
      }
    }
    ctx.stroke();
  }

  function drawIsoCornerRivets(ctx, gx, gy, zTop, w, d, inset, rPx, rivetHex, zScale) {
    if (isPlainDetailFallback()) return;
    const Iso = ZS.Iso;
    const insX = Math.min(w * 0.28, inset || 0.04);
    const insY = Math.min(d * 0.28, inset || 0.04);
    const col = Iso.resolveFaceColor(rivetHex || '#DCE5EE', 1.0, false, 0) || '#DCE5EE';
    const pts = [
      Iso.gridToScreen(gx + insX, gy + insY, zTop + 0.1),
      Iso.gridToScreen(gx + w - insX, gy + insY, zTop + 0.1),
      Iso.gridToScreen(gx + w - insX, gy + d - insY, zTop + 0.1),
      Iso.gridToScreen(gx + insX, gy + d - insY, zTop + 0.1)
    ];
    ctx.fillStyle = 'rgba(10, 14, 20, 0.45)';
    for (let i = 0; i < 4; i++) {
      ctx.beginPath();
      ctx.arc(pts[i].x, pts[i].y + 0.4 * zScale, (rPx + 0.25) * zScale, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.fillStyle = col;
    for (let i = 0; i < 4; i++) {
      ctx.beginPath();
      ctx.arc(pts[i].x, pts[i].y, rPx * zScale, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  function drawEmissivePass(ctx, list, nightAlpha, zScale, viewW, viewH) {
    if (!list || list.length === 0) return;
    const Iso = ZS.Iso;
    const vp = viewW != null ? { w: viewW, h: viewH } : Iso.getViewport();
    const mergeR = 14 * zScale;
    const mergeR2 = mergeR * mergeR;
    const cullPad = 28 * zScale;
    const clusters = [];

    for (let i = 0; i < list.length; i++) {
      const e = list[i];
      if ((e.alpha != null ? e.alpha : 1) < 0.55) continue;
      if (e.kind === 'stamp') {
        if (e.x + e.w < -cullPad || e.x > vp.w + cullPad || e.y + e.h < -cullPad || e.y > vp.h + cullPad) {
          continue;
        }
        const gcs = e.glowClusters;
        if (gcs) {
          for (let g = 0; g < gcs.length; g++) {
            const gc = gcs[g];
            const cx = e.originX + gc.dx * zScale;
            const cy = e.originY + gc.dy * zScale;
            if (!isScreenVisible(cx, cy, cullPad, cullPad, cullPad, vp.w, vp.h)) continue;
            mergeGlowCluster(clusters, cx, cy, gc.hex, gc.count || 1, mergeR2);
          }
        }
        continue;
      }

      let cx = 0;
      let cy = 0;
      if (e.kind === 'dot') {
        cx = e.p.x;
        cy = e.p.y;
      } else {
        for (let k = 0; k < e.pts.length; k++) {
          cx += e.pts[k].x;
          cy += e.pts[k].y;
        }
        cx /= e.pts.length;
        cy /= e.pts.length;
      }
      if (!isScreenVisible(cx, cy, cullPad, cullPad, cullPad, vp.w, vp.h)) continue;
      const hex = e.hex && e.hex[0] === '#' ? e.hex.toUpperCase() : '#FFD27A';
      mergeGlowCluster(clusters, cx, cy, hex, 1, mergeR2);
    }

    if (clusters.length > 0) {
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      for (let i = 0; i < clusters.length; i++) {
        const cl = clusters[i];
        const stamp = getEmissiveGlowStamp(cl.hex);
        const boost = Math.min(1.75, 1 + (cl.count - 1) * 0.18);
        const rad = (9 + Math.min(4, (cl.count - 1) * 1.0)) * zScale;
        ctx.globalAlpha = Math.min(0.42, nightAlpha * 0.32 * boost);
        ctx.drawImage(stamp, cl.cx - rad, cl.cy - rad, rad * 2, rad * 2);
      }
      ctx.restore();
    }

    ctx.save();
    const baseEmissiveAlpha = Math.min(1, 0.35 + nightAlpha * 0.65);
    ctx.globalAlpha = baseEmissiveAlpha;
    for (let i = 0; i < list.length; i++) {
      const e = list[i];
      const ea = e.alpha != null ? e.alpha : 1;
      if (ea <= 0.01) continue;
      ctx.globalAlpha = baseEmissiveAlpha * ea;
      if (e.kind === 'stamp') {
        if (e.x + e.w < -cullPad || e.x > vp.w + cullPad || e.y + e.h < -cullPad || e.y > vp.h + cullPad) {
          continue;
        }
        ctx.drawImage(e.canvas, e.x, e.y, e.w, e.h);
      } else if (e.kind === 'dot') {
        if (!isScreenVisible(e.p.x, e.p.y, cullPad, cullPad, cullPad, vp.w, vp.h)) continue;
        ctx.beginPath();
        ctx.arc(e.p.x, e.p.y, e.r * zScale, 0, Math.PI * 2);
        ctx.fillStyle = e.fill || Iso.shadeHex(e.hex, 1);
        ctx.fill();
      } else {
        ctx.beginPath();
        for (let k = 0; k < e.pts.length; k++) {
          if (k === 0) ctx.moveTo(e.pts[k].x, e.pts[k].y);
          else ctx.lineTo(e.pts[k].x, e.pts[k].y);
        }
        ctx.closePath();
        ctx.fillStyle = e.fill;
        ctx.fill();
      }
    }
    ctx.restore();
  }

  Object.assign(R, {
    tileHash01,
    getTileElevAt,
    doesStructOccludeTarget,
    doesRockOccludeTarget,
    ensureTerrainMeta,
    ensureTerrainCache,
    drawEditGridOverlay,
    drawPlateauTile,
    drawRampTile,
    drawRockTile,
    ensureLightCanvas,
    getGlowStamp,
    getPunchHoleStamp,
    getCloudShadowStamp,
    getEmissiveGlowStamp,
    isScreenVisible,
    isGridVisible,
    getEyeHaloStamp,
    computeBlackoutElectricPowered,
    render,
    drawPerimeterFog,
    drawFloorTile,
    drawIsoCircle,
    drawPeakShadowSectors,
    drawCombatRangeOverlay,
    drawDualRangeRings,
    drawWallPillarHighlight,
    drawHoverOverlay,
    drawBuildGhost,
    getStructVisualTopZ,
    drawPolyFace,
    drawIsoBox,
    drawDetailedIsoBox,
    drawIsoFaceSeams,
    drawIsoCornerRivets,
    drawEmissivePass
  });
})();
