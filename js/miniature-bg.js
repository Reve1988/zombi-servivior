window.ZS = window.ZS || {};

/*
 * #153 pilot runtime: Blender miniature diorama compositing (file:// safe).
 *  - Ground: one pre-rendered full-board image baked into ensureTerrainCache (no fixed plateau/rock shadows).
 *  - Procedural Terrain (100% map-compatible): modular plateau (16 masks + 3 variants), ramps (4 dirs),
 *    and modern urban obstacles replacing mountain rocks (obs_low_v0..5 / obs_tall_v0..5).
 *  - Decorative modern-ruin edge props (car, container, pole, barrier, fence, lamps): auto-hide if occupied.
 *  - Buildings: sandbag barricade_wall (16 masks), vulcan_turret (8 dirs), missile_pod (8 dirs).
 */
ZS.MiniatureBg = (function () {
  const PILOT = ZS.MINIATURE_PILOT || null;
  const TERRAIN_MANIFEST = ZS.MINIATURE_PILOT_TERRAIN || null;
  const BLDG_MANIFEST = ZS.MINIATURE_PILOT_BUILDINGS || null;
  const UNIT_MANIFEST = ZS.MINIATURE_PILOT_UNITS || null;
  const SLICE_MARGIN = 0.32;

  let backdropVersion = 1;
  let terrainVersion = 1;
  let initStarted = false;
  let total = 0;
  let loaded = 0;
  let failed = 0;
  const recs = {};
  const terrainRecs = {};
  let terrainCount = 0;
  let terrainLoadedCount = 0;
  let floorCount = 0;
  let floorLoadedCount = 0;
  const bldgRecs = {};
  let bldgCount = 0;
  const unitRecs = {};
  let unitCount = 0;
  const sprites = [];
  const propSprites = [];

  function cellKey(x, y) {
    return x + ',' + y;
  }

  function prepSprite(id, meta) {
    const cells = (meta.cells || []).map((c) => ({ x: c[0], y: c[1] }));
    const inFoot = new Set(cells.map((c) => cellKey(c.x, c.y)));
    const order = cells.map((c, i) => i).sort((a, b) => {
      const da = cells[a].x + cells[a].y;
      const db = cells[b].x + cells[b].y;
      return da !== db ? da - db : cells[a].y - cells[b].y;
    });
    const rank = new Array(cells.length);
    for (let r = 0; r < order.length; r++) rank[order[r]] = r;
    const later = cells.map((c, i) => cells.map((d, j) => j).filter((j) => rank[j] > rank[i]));
    const cols = cells.map((c) => {
      const exN = !inFoot.has(cellKey(c.x, c.y - 1));
      const exS = !inFoot.has(cellKey(c.x, c.y + 1));
      const exW = !inFoot.has(cellKey(c.x - 1, c.y));
      const exE = !inFoot.has(cellKey(c.x + 1, c.y));
      const m = SLICE_MARGIN;
      const x0 = c.x - (exW ? m : 0);
      const x1 = c.x + 1 + (exE ? m : 0);
      const y0 = c.y - (exN ? m : 0);
      const y1 = c.y + 1 + (exS ? m : 0);
      const hOut = meta.h || 400;
      const hIn = meta.hBase != null ? meta.hBase : hOut;
      const hRight = exN || exE ? hOut : hIn;
      const hTop = exN || exW ? hOut : hIn;
      const hLeft = exW || exS ? hOut : hIn;
      return [[x0, y1, 0], [x1, y1, 0], [x1, y0, 0], [x1, y0, hRight], [x0, y0, hTop], [x0, y1, hLeft]];
    });
    return {
      id,
      kind: meta.kind,
      type: meta.type,
      src: meta.src,
      wx: meta.wx,
      wy: meta.wy,
      ww: meta.ww,
      wh: meta.wh,
      cells,
      cols,
      rank,
      later,
      rec: null
    };
  }

  if (PILOT && PILOT.sprites) {
    const ids = Object.keys(PILOT.sprites);
    for (let i = 0; i < ids.length; i++) {
      const sp = prepSprite(ids[i], PILOT.sprites[ids[i]]);
      if (sp.kind === 'prop') {
        sprites.push(sp);
        propSprites.push(sp);
      }
    }
  }

  function registerRec(targetMap, key, src, extra, category) {
    const rec = Object.assign({ src, img: null, bmp: null, loading: false, ready: false, failed: false, category: category || 'misc' }, extra || {});
    targetMap[key] = rec;
    total += 1;
    return rec;
  }

  function ensureRec(rec) {
    if (!rec || rec.ready || rec.loading || rec.failed || typeof Image === 'undefined') return rec;
    rec.loading = true;
    const img = new Image();
    rec.img = img;
    img.onload = () => {
      if (rec.ready) return;
      rec.ready = true;
      rec.loading = false;
      loaded += 1;
      const cat = rec.category;
      if (cat === 'backdrop') {
        backdropVersion += 1;
      } else if (cat === 'ground') {
        terrainVersion += 1;
      } else if (cat === 'floor') {
        terrainLoadedCount += 1;
        floorLoadedCount += 1;
        if (floorLoadedCount === floorCount) terrainVersion += 1;
      } else if (cat === 'terrain') {
        terrainLoadedCount += 1;
      }
      if ((cat === 'terrain' || cat === 'floor' || cat === 'unit') && typeof createImageBitmap === 'function') {
        createImageBitmap(img).then((b) => {
          rec.bmp = b;
          rec.img = null;
        }).catch(() => {});
      }
    };
    img.onerror = () => {
      if (rec.failed) return;
      rec.failed = true;
      rec.loading = false;
      failed += 1;
    };
    img.src = rec.src;
    return rec;
  }

  function warmBuildingPrefix(key) {
    if (!key) return;
    let mf = /^(led_floodlight(?:_lv[23])?(?:_(?:hesco|conc))?)_d[0-3]$/.exec(key);
    if (mf) {
      const pfx = mf[1];
      for (let d = 0; d < 4; d++) {
        const k = pfx + '_d' + d;
        if (bldgRecs[k]) ensureRec(bldgRecs[k]);
      }
      return;
    }
    let mb = /^(?:b1_[a-z0-9_]+|vending_machine|arcade_neon)_d[0-3]$/.exec(key);
    if (mb) {
      const pfx = key.slice(0, -3);
      for (let d = 0; d < 4; d++) {
        const k = pfx + '_d' + d;
        if (bldgRecs[k]) ensureRec(bldgRecs[k]);
      }
      return;
    }
    let m = /^(.+)_d[0-7]$/.exec(key);
    if (m) {
      const pfx = m[1];
      for (let d = 0; d < 8; d++) {
        const k = pfx + '_d' + d;
        if (bldgRecs[k]) ensureRec(bldgRecs[k]);
      }
      return;
    }
    m = /^(wall(?:_lv[13])?)_m\d+$/.exec(key);
    if (m) {
      const pfx = m[1];
      for (let mask = 0; mask < 16; mask++) {
        const k = pfx + '_m' + mask;
        if (bldgRecs[k]) ensureRec(bldgRecs[k]);
      }
      return;
    }
    m = /^(wind(?:_lv[23])?)_f[0-3]$/.exec(key);
    if (m) {
      const pfx = m[1];
      for (let f = 0; f < 4; f++) {
        const k = pfx + '_f' + f;
        if (bldgRecs[k]) ensureRec(bldgRecs[k]);
      }
      return;
    }
    m = /^(gate(?:_lv[13])?)_(?:ew|ns)$/.exec(key);
    if (m) {
      if (bldgRecs[m[1] + '_ew']) ensureRec(bldgRecs[m[1] + '_ew']);
      if (bldgRecs[m[1] + '_ns']) ensureRec(bldgRecs[m[1] + '_ns']);
    }
  }

  function preload() {
    if (initStarted || typeof Image === 'undefined' || !PILOT) return;
    initStarted = true;
    if (PILOT.ground) ensureRec(registerRec(recs, 'ground', PILOT.ground.src, null, 'ground'));
    if (PILOT.backdrops) {
      if (PILOT.backdrops.day) ensureRec(registerRec(recs, 'bg_day', PILOT.backdrops.day, null, 'backdrop'));
      if (PILOT.backdrops.night) ensureRec(registerRec(recs, 'bg_night', PILOT.backdrops.night, null, 'backdrop'));
    }
    for (let i = 0; i < sprites.length; i++) {
      sprites[i].rec = ensureRec(registerRec(recs, 'sp_' + sprites[i].id, sprites[i].src, null, 'prop'));
    }
    if (TERRAIN_MANIFEST) {
      const tKeys = Object.keys(TERRAIN_MANIFEST);
      terrainCount = tKeys.length;
      for (let i = 0; i < tKeys.length; i++) {
        const k = tKeys[i];
        const cat = k.startsWith('floor_') ? 'floor' : 'terrain';
        if (cat === 'floor') floorCount += 1;
        ensureRec(registerRec(terrainRecs, k, TERRAIN_MANIFEST[k].src, TERRAIN_MANIFEST[k], cat));
      }
    }
    if (BLDG_MANIFEST) {
      const bKeys = Object.keys(BLDG_MANIFEST);
      bldgCount = bKeys.length;
      for (let i = 0; i < bKeys.length; i++) {
        const k = bKeys[i];
        registerRec(bldgRecs, k, BLDG_MANIFEST[k].src, BLDG_MANIFEST[k], 'building');
      }
      // Eagerly warm ONLY starter Lv.1 assets (~39 sprites); remaining 380+ variants load lazily on demand
      [
        'hq_lv1', 'razor_pad', 'gate_lv1_ew', 'gate_lv1_ns',
        'b1_elevator', 'b1_edge_door_x', 'b1_edge_door_y', 'b1_edge_wall_x', 'b1_edge_wall_y',
        'b1_tile_rock_t1', 'b1_tile_rock_t2',
        'b1_tile_rock_t3', 'b1_tile_rock_t3_v1', 'b1_tile_rock_t3_v2', 'b1_tile_rock_t3_v3',
        'b1_tile_bedrock', 'b1_tile_dug_dirt',
        'b1_tile_corridor_perm_y', 'b1_tile_corridor_perm_x',
        'b1_tile_corridor_conn_y', 'b1_tile_corridor_conn_x',
        'b1_tile_corridor_disc_y', 'b1_tile_corridor_disc_x',
        'b1_tile_room_floor_a', 'b1_tile_room_floor_b'
      ].forEach((k) => {
        if (bldgRecs[k]) ensureRec(bldgRecs[k]);
      });
      for (let m = 0; m < 16; m++) {
        if (bldgRecs['wall_lv1_m' + m]) ensureRec(bldgRecs['wall_lv1_m' + m]);
      }
      for (let d = 0; d < 8; d++) {
        if (bldgRecs['rifle_d' + d]) ensureRec(bldgRecs['rifle_d' + d]);
      }
    }
    if (UNIT_MANIFEST) {
      const uKeys = Object.keys(UNIT_MANIFEST);
      unitCount = uKeys.length;
      for (let i = 0; i < uKeys.length; i++) {
        const k = uKeys[i];
        ensureRec(registerRec(unitRecs, k, UNIT_MANIFEST[k].src, UNIT_MANIFEST[k], 'unit'));
      }
    }
  }

  function isEnabled() {
    return !!PILOT;
  }

  function isBuildingsEnabled() {
    return !!PILOT && bldgCount > 0;
  }

  function isFloorReady() {
    preload();
    return floorCount > 0 && floorLoadedCount === floorCount;
  }

  function isTerrainReady() {
    preload();
    return terrainCount > 0 && terrainLoadedCount === terrainCount;
  }

  function getStats() {
    preload();
    return {
      total,
      loaded,
      failed,
      sprites: sprites.length,
      terrain: terrainCount,
      buildings: bldgCount,
      units: unitCount
    };
  }

  function getStateKey(isSil) {
    preload();
    if (isSil || !isEnabled()) return 'off';
    const g = recs.ground && recs.ground.ready ? 1 : 0;
    const f = isFloorReady() ? 1 : 0;
    return `pilot_${g}_${f}_${terrainVersion}`;
  }

  function getBackdropStateKey(isSil, isNight) {
    preload();
    if (isSil || !isEnabled()) return 'off';
    const r = isNight ? recs.bg_night : recs.bg_day;
    return `bg_${isNight ? 1 : 0}_${r && r.ready ? 1 : 0}_${backdropVersion}`;
  }

  function getB1StateKey(isSil) {
    preload();
    if (isSil || !isBuildingsEnabled()) return 'off';
    const keys = [
      'b1_tile_dug_dirt',
      'b1_tile_rock_t1',
      'b1_tile_rock_t2',
      'b1_tile_rock_t3',
      'b1_tile_rock_t3_v1',
      'b1_tile_rock_t3_v2',
      'b1_tile_rock_t3_v3',
      'b1_tile_bedrock',
      'b1_tile_corridor_perm_y',
      'b1_tile_corridor_perm_x',
      'b1_tile_corridor_conn_y',
      'b1_tile_corridor_conn_x',
      'b1_tile_corridor_disc_y',
      'b1_tile_corridor_disc_x',
      'b1_tile_room_floor_a',
      'b1_tile_room_floor_b'
    ];
    let mask = 0;
    for (let i = 0; i < keys.length; i++) {
      const r = bldgRecs[keys[i]];
      if (r && r.ready) mask |= (1 << i);
    }
    return 'b1_' + mask;
  }

  function getIslandImage() {
    preload();
    return isEnabled() && recs.ground && recs.ground.ready ? recs.ground.img : null;
  }

  function getBackdropImage(isNight) {
    preload();
    const rec = isNight ? recs.bg_night : recs.bg_day;
    return isEnabled() && rec && rec.ready ? rec.img : null;
  }

  function terrainAt(state, x, y) {
    const g = state && state.terrainGrid;
    return (g && g[y] && g[y][x]) || null;
  }

  function addColumn(ctx, col) {
    const Iso = ZS.Iso;
    for (let i = 0; i < col.length; i++) {
      const p = Iso.gridToScreen(col[i][0], col[i][1], col[i][2]);
      if (i === 0) ctx.moveTo(p.x, p.y);
      else ctx.lineTo(p.x, p.y);
    }
    ctx.closePath();
  }

  function drawSlice(ctx, sp, idx, zScale) {
    const img = sp.rec && sp.rec.img;
    if (!img) return false;
    const p0 = ZS.Iso.gridToScreen(0, 0, 0);
    const dx = p0.x + sp.wx * zScale;
    const dy = p0.y + sp.wy * zScale;
    const dw = sp.ww * zScale;
    const dh = sp.wh * zScale;
    if (sp.cells.length <= 1) {
      ctx.drawImage(img, dx, dy, dw, dh);
      return true;
    }
    ctx.save();
    ctx.beginPath();
    addColumn(ctx, sp.cols[idx]);
    ctx.clip();
    const later = sp.later[idx];
    for (let i = 0; i < later.length; i++) {
      ctx.beginPath();
      ctx.rect(-1e5, -1e5, 2e5, 2e5);
      addColumn(ctx, sp.cols[later[i]]);
      ctx.clip('evenodd');
    }
    ctx.drawImage(img, dx, dy, dw, dh);
    ctx.restore();
    return true;
  }

  function drawTileSprite(ctx, recMap, key, tx, ty, zScale, zOffset, scaleMult) {
    const rec = recMap[key];
    if (!rec) return false;
    const drawable = rec.bmp || rec.img;
    if (!rec.ready || !drawable) {
      ensureRec(rec);
      if (recMap === bldgRecs) warmBuildingPrefix(key);
      return false;
    }
    const sc = (scaleMult || 1.0) * zScale;
    const p = ZS.Iso.gridToScreen(tx + 0.5, ty + 0.5, zOffset || 0);
    ctx.drawImage(drawable, p.x - rec.originX * sc, p.y - rec.originY * sc, rec.logW * sc, rec.logH * sc);
    return true;
  }

  function getFloorSpriteKey(floorId, tx, ty, state) {
    if (!floorId) return null;
    if (floorId === 'steel_deck') return 'floor_steel_deck';
    if (floorId === 'lounge_tile') return 'floor_lounge_tile';
    if (floorId === 'hazard_mat') return 'floor_hazard_mat';
    if (floorId === 'asphalt') {
      const fg = state && state.floorGrid;
      if (!fg) return 'floor_asphalt_m10';
      const tg = state.terrainGrid;
      const tHere = tg && tg[ty] && tg[ty][tx];
      const onPlat = Boolean(tHere && tHere.kind === 'plateau');
      const isConn = (nx, ny) => {
        if (ny < 0 || nx < 0 || ny >= fg.length || nx >= (fg[ny] ? fg[ny].length : 0)) return false;
        if (fg[ny][nx] !== 'asphalt') return false;
        const tNbr = tg && tg[ny] && tg[ny][nx];
        if (tNbr && (tNbr.kind === 'rock' || tNbr.kind === 'ramp')) return false;
        return Boolean(tNbr && tNbr.kind === 'plateau') === onPlat;
      };
      const mask = (isConn(tx, ty - 1) ? 1 : 0)
        | (isConn(tx + 1, ty) ? 2 : 0)
        | (isConn(tx, ty + 1) ? 4 : 0)
        | (isConn(tx - 1, ty) ? 8 : 0);
      return 'floor_asphalt_m' + mask;
    }
    return null;
  }

  function tryDrawFloorTile(ctx, tx, ty, floorId, state, zScale) {
    preload();
    if (!isEnabled()) return false;
    const key = getFloorSpriteKey(floorId, tx, ty, state);
    if (!key) return false;
    return drawTileSprite(ctx, terrainRecs, key, tx, ty, zScale, 0);
  }

  function tryDrawPlateauTile(ctx, tx, ty, connMask, zScale) {
    preload();
    if (!isEnabled()) return false;
    const m = (connMask || 0) & 15;
    let key;
    if (m === 15) {
      const vIdx = ((tx * 7 + ty * 13) & 255) % 3;
      key = `plateau_m15_v${vIdx}`;
    } else {
      key = `plateau_m${m}`;
    }
    return drawTileSprite(ctx, terrainRecs, key, tx, ty, zScale);
  }

  function tryDrawRampTile(ctx, tx, ty, dx, dy, zScale) {
    preload();
    if (!isEnabled()) return false;
    let key = 'ramp_e';
    if (dx === -1) key = 'ramp_w';
    else if (dy === 1) key = 'ramp_s';
    else if (dy === -1) key = 'ramp_n';
    return drawTileSprite(ctx, terrainRecs, key, tx, ty, zScale);
  }

  function tryDrawRockTile(ctx, tx, ty, isPeak, variant, flip, mask, zScale) {
    preload();
    if (!isEnabled()) return false;
    const idx = ((tx * 7 + ty * 13 + (variant || 0) + (flip ? 3 : 0)) & 255) % 6;
    const key = (isPeak ? 'obs_tall_v' : 'obs_low_v') + idx;
    return drawTileSprite(ctx, terrainRecs, key, tx, ty, zScale);
  }

  function quantizeDir8(angle) {
    const raw = Math.round((angle || 0) / (Math.PI * 0.25));
    return ((raw % 8) + 8) % 8;
  }

  function quantizeDir4(angle) {
    const raw = Math.round((angle || 0) / (Math.PI * 0.5));
    return ((raw % 4) + 4) % 4;
  }

  const BLENDER_BUILDING_IDS = new Set([
    'command_hq',
    'barricade_wall',
    'tactical_gate',
    'razor_pad',
    'rifle_bunker',
    'shotgun_post',
    'sniper_tower',
    'vulcan_turret',
    'missile_pod',
    'solar_array',
    'wind_turbine',
    'battery_bank',
    'field_tent',
    'shelter_pod',
    'supply_workshop',
    'research_lab',
    'repair_bay',
    'led_floodlight',
    'urban_planter',
    'vending_machine',
    'lounge_set',
    'arcade_neon',
    'boss_trophy',
    'b1_elevator'
  ]);

  function getStructureSpriteKey(st, state, wallMask, tx, ty, timeSec) {
    if (!st) return null;
    const id = st.id;
    const lv = st.level || 1;
    const aim = st.aimAngle != null ? st.aimAngle : 0.8;
    if (id === 'command_hq') {
      const hqLv = Math.max(1, Math.min(5, st.level || (state && state.hqLevel) || 1));
      return 'hq_lv' + hqLv;
    }
    if (id === 'barricade_wall') {
      const m = (wallMask || 0) & 15;
      return (lv <= 1 ? 'wall_lv1_m' : lv >= 3 ? 'wall_lv3_m' : 'wall_m') + m;
    }
    if (id === 'tactical_gate') {
      const alongY = Boolean(((wallMask || 0) & 5) && !((wallMask || 0) & 10));
      const ori = alongY ? 'ns' : 'ew';
      return (lv <= 1 ? 'gate_lv1_' : lv >= 3 ? 'gate_lv3_' : 'gate_') + ori;
    }
    if (id === 'razor_pad') return lv <= 1 ? 'razor_pad' : lv === 2 ? 'razor_pad_lv2' : 'razor_pad_lv3';
    if (id === 'rifle_bunker') return (lv <= 1 ? 'rifle_d' : lv === 2 ? 'rifle_lv2_d' : 'rifle_lv3_d') + quantizeDir8(aim);
    if (id === 'shotgun_post') return (lv <= 1 ? 'shotgun_d' : lv === 2 ? 'shotgun_lv2_d' : 'shotgun_lv3_d') + quantizeDir8(aim);
    if (id === 'sniper_tower') return (lv <= 1 ? 'sniper_d' : lv === 2 ? 'sniper_lv2_d' : 'sniper_lv3_d') + quantizeDir8(aim);
    if (id === 'vulcan_turret') return (lv <= 1 ? 'vulcan_d' : lv === 2 ? 'vulcan_lv2_d' : 'vulcan_lv3_d') + quantizeDir8(aim);
    if (id === 'missile_pod') return (lv <= 1 ? 'missile_d' : lv === 2 ? 'missile_lv2_d' : 'missile_lv3_d') + quantizeDir8(aim);
    if (id === 'solar_array') return lv <= 1 ? 'solar_lv1' : lv >= 3 ? 'solar_lv3' : 'solar_array';
    if (id === 'wind_turbine') {
      const wCell = state && state.terrainGrid && state.terrainGrid[ty] && state.terrainGrid[ty][tx];
      const speed = wCell && wCell.kind === 'wind' ? (wCell.tier === 2 ? 7.5 : 6.0) : 4.2;
      const phase = st.isPreview ? 0 : Math.floor(((timeSec || 0) * speed + tx + ty) % 4);
      const prefix = lv <= 1 ? 'wind_f' : lv === 2 ? 'wind_lv2_f' : 'wind_lv3_f';
      return prefix + (((phase % 4) + 4) % 4);
    }
    if (id === 'battery_bank') return lv <= 1 ? 'battery_lv1' : lv >= 3 ? 'battery_lv3' : 'battery_bank';
    if (id === 'shelter_pod') return 'field_tent_lv3';
    if (id === 'field_tent') return lv <= 1 ? 'field_tent' : lv === 2 ? 'field_tent_lv2' : lv === 3 ? 'field_tent_lv3' : 'field_tent_lv4';
    if (id === 'supply_workshop') return lv <= 1 ? 'supply_workshop' : lv === 2 ? 'supply_workshop_lv2' : lv === 3 ? 'supply_workshop_lv3' : 'supply_workshop_lv4';
    if (id === 'research_lab') return lv <= 1 ? 'research_lab' : lv === 2 ? 'research_lab_lv2' : lv === 3 ? 'research_lab_lv3' : 'research_lab_lv4';
    if (id === 'repair_bay') return lv <= 1 ? 'repair_bay' : lv === 2 ? 'repair_bay_lv2' : 'repair_bay_lv3';
    if (id === 'led_floodlight') {
      const fDir = st.dir != null ? ((st.dir | 0) % 4 + 4) % 4 : (st.aimAngle != null ? quantizeDir4(st.aimAngle) : 0);
      return (lv <= 1 ? 'led_floodlight_d' : lv === 2 ? 'led_floodlight_lv2_d' : 'led_floodlight_lv3_d') + fDir;
    }
    if (BLENDER_BUILDING_IDS.has(id)) return id;
    return null;
  }

  function getItemThumbnailUrl(itemId, tierOpt) {
    preload();
    if (!itemId) return '';
    if (TERRAIN_MANIFEST) {
      if (itemId === 'asphalt' && TERRAIN_MANIFEST.floor_asphalt_m10 && TERRAIN_MANIFEST.floor_asphalt_m10.src) {
        return TERRAIN_MANIFEST.floor_asphalt_m10.src;
      }
      if ((itemId === 'steel_deck' || itemId === 'lounge_tile' || itemId === 'hazard_mat') && TERRAIN_MANIFEST['floor_' + itemId] && TERRAIN_MANIFEST['floor_' + itemId].src) {
        return TERRAIN_MANIFEST['floor_' + itemId].src;
      }
    }
    if (!isBuildingsEnabled() || !BLDG_MANIFEST) return '';
    if ((itemId.startsWith('b1_') || itemId === 'vending_machine' || itemId === 'arcade_neon') && BLDG_MANIFEST[itemId] && BLDG_MANIFEST[itemId].src) {
      return BLDG_MANIFEST[itemId].src;
    }
    const wallMask = (itemId === 'barricade_wall' || itemId === 'tactical_gate') ? 10 : 0;
    const previewAim = (itemId === 'rifle_bunker' || itemId === 'shotgun_post' || itemId === 'sniper_tower' || itemId === 'vulcan_turret' || itemId === 'missile_pod' || itemId === 'led_floodlight') ? 0 : 0.785;
    const key = getStructureSpriteKey({ id: itemId, level: tierOpt || 1, aimAngle: previewAim, isPreview: true }, null, wallMask, 0, 0, 0);
    const meta = key && BLDG_MANIFEST[key];
    return meta && meta.src ? meta.src : '';
  }

  function hasStructureSprite(id) {
    preload();
    if (!isBuildingsEnabled() || !BLENDER_BUILDING_IDS.has(id)) return false;
    const sampleKey =
      id === 'command_hq' ? 'hq_lv1' :
      id === 'barricade_wall' ? 'wall_m0' :
      id === 'tactical_gate' ? 'gate_ew' :
      id === 'rifle_bunker' ? 'rifle_d0' :
      id === 'shotgun_post' ? 'shotgun_d0' :
      id === 'sniper_tower' ? 'sniper_d0' :
      id === 'vulcan_turret' ? 'vulcan_d0' :
      id === 'missile_pod' ? 'missile_d0' :
      id === 'wind_turbine' ? 'wind_f0' :
      id === 'led_floodlight' ? 'led_floodlight_d0' :
      id === 'shelter_pod' ? 'field_tent' :
      id;
    const rec = bldgRecs[sampleKey];
    if (rec && !rec.ready) ensureRec(rec);
    return !!(rec && rec.ready && (rec.bmp || rec.img));
  }

  function tryDrawStructure(ctx, st, tx, ty, state, powered, zScale, wallMask, timeSec) {
    preload();
    if (!isBuildingsEnabled() || !st) return false;
    const tCell = state && state.terrainGrid && state.terrainGrid[ty] && state.terrainGrid[ty][tx];
    if (tCell && tCell.kind === 'ramp' && (st.id === 'barricade_wall' || st.id === 'tactical_gate')) {
      const rDir = tCell.rampDir || tCell;
      let dirTok = 'e';
      if (rDir.dx === -1) dirTok = 'w';
      else if (rDir.dy === 1) dirTok = 's';
      else if (rDir.dy === -1) dirTok = 'n';
      const rKey = (st.id === 'barricade_wall' ? 'ramp_wire_' : 'ramp_gate_') + dirTok;
      const zOff = -(ZS.Iso && ZS.Iso.getElevationOffset ? ZS.Iso.getElevationOffset() : 0);
      return drawTileSprite(ctx, terrainRecs, rKey, tx, ty, zScale, zOff);
    }
    const key = getStructureSpriteKey(st, state, wallMask, tx, ty, timeSec);
    if (!key) return false;
    if (!drawTileSprite(ctx, bldgRecs, key, tx, ty, zScale)) return false;

    const R = ZS._Renderer;
    if (R && Array.isArray(R.emissiveList)) {
      if (st.id === 'command_hq') {
        const hqLv = Math.max(1, Math.min(5, st.level || (state && state.hqLevel) || 1));
        const beaconZ = [42, 47, 52, 55, 60][hqLv - 1];
        const bx = hqLv <= 2 ? tx + 0.27 : tx + 0.29;
        const by = hqLv <= 2 ? ty + 0.73 : ty + 0.29;
        R.emissiveList.push({
          kind: 'dot',
          p: ZS.Iso.gridToScreen(bx, by, beaconZ),
          r: 8 * zScale,
          hex: '#F59E0B',
          alpha: 0.18
        });
      } else if ((st.id === 'vulcan_turret' || st.id === 'missile_pod') && powered && !(st.empStunTimer > 0)) {
        const glowZ = st.id === 'missile_pod' ? 7.5 : 7.0;
        R.emissiveList.push({
          kind: 'dot',
          p: ZS.Iso.gridToScreen(tx + 0.5, ty + 0.5, glowZ),
          r: 9 * zScale,
          hex: '#5EF2FF',
          alpha: 0.22
        });
      } else if (st.id === 'battery_bank' && state && state.power > 0) {
        R.emissiveList.push({ kind: 'dot', p: ZS.Iso.gridToScreen(tx + 0.5, ty + 0.5, 14), r: 8 * zScale, hex: '#5EF2FF', alpha: 0.16 });
      } else if (st.id === 'led_floodlight' && powered && !(st.empStunTimer > 0)) {
        R.emissiveList.push({ kind: 'dot', p: ZS.Iso.gridToScreen(tx + 0.5, ty + 0.5, 26), r: 11 * zScale, hex: '#5EF2FF', alpha: 0.24 });
      } else if (st.id === 'arcade_neon' && powered && !(st.empStunTimer > 0)) {
        R.emissiveList.push({ kind: 'dot', p: ZS.Iso.gridToScreen(tx + 0.5, ty + 0.5, 16), r: 9 * zScale, hex: '#FF4D8D', alpha: 0.22 });
      } else if (st.id === 'repair_bay') {
        R.emissiveList.push({ kind: 'dot', p: ZS.Iso.gridToScreen(tx + 0.5, ty + 0.5, 20), r: 9 * zScale, hex: '#4ADE80', alpha: 0.20 });
      } else if (st.id === 'research_lab') {
        const rLz = (st.level || 1) >= 4 ? 26 : 20;
        R.emissiveList.push({ kind: 'dot', p: ZS.Iso.gridToScreen(tx + 0.45, ty + 0.45, rLz), r: 8 * zScale, hex: '#A855F7', alpha: 0.18 });
      } else if (st.id === 'tactical_gate' && (st.level || 1) >= 2) {
        const bz = (st.level || 1) >= 3 ? 16 : 17;
        R.emissiveList.push({ kind: 'dot', p: ZS.Iso.gridToScreen(tx + 0.5, ty + 0.5, bz), r: 7.5 * zScale, hex: '#F59E0B', alpha: 0.18 });
      } else if (st.id === 'razor_pad' && (st.level || 1) >= 3) {
        R.emissiveList.push({ kind: 'dot', p: ZS.Iso.gridToScreen(tx + 0.5, ty + 0.5, 5), r: 8 * zScale, hex: '#F59E0B', alpha: 0.16 });
      } else if (st.id === 'field_tent' || st.id === 'shelter_pod' || st.id === 'boss_trophy') {
        const bz = st.id === 'boss_trophy' ? 26 : 9;
        R.emissiveList.push({ kind: 'dot', p: ZS.Iso.gridToScreen(tx + 0.5, ty + 0.5, bz), r: 8 * zScale, hex: '#F59E0B', alpha: 0.16 });
      }
    }
    return true;
  }

  function tryDrawB1Elevator(ctx, tx, ty, zScale) {
    preload();
    if (!isBuildingsEnabled()) return false;
    return drawTileSprite(ctx, bldgRecs, 'b1_elevator', tx, ty, zScale, 0);
  }

  function tryDrawB1PartitionEdge(ctx, axis, gx, gy, hasDoor, zScale) {
    preload();
    if (!isBuildingsEnabled()) return false;
    const key = hasDoor
      ? (axis === 'x' ? 'b1_edge_door_x' : 'b1_edge_door_y')
      : (axis === 'x' ? 'b1_edge_wall_x' : 'b1_edge_wall_y');
    const rec = bldgRecs[key];
    if (!rec) return false;
    const drawable = rec.bmp || rec.img;
    if (!rec.ready || !drawable) {
      ensureRec(rec);
      return false;
    }
    const p = ZS.Iso.gridToScreen(axis === 'x' ? gx + 0.5 : gx, axis === 'x' ? gy : gy + 0.5, 0);
    ctx.drawImage(drawable, p.x - rec.originX * zScale, p.y - rec.originY * zScale, rec.logW * zScale, rec.logH * zScale);
    return true;
  }

  function tryDrawB1DugDirtTile(ctx, tx, ty, zScale) {
    preload();
    if (!isBuildingsEnabled()) return false;
    return drawTileSprite(ctx, bldgRecs, 'b1_tile_dug_dirt', tx, ty, zScale, 0);
  }

  function tryDrawB1RockTile(ctx, tx, ty, cell, zScale) {
    preload();
    if (!isBuildingsEnabled() || !cell) return false;
    let key;
    if (cell.bedrock) {
      key = 'b1_tile_bedrock';
    } else if (cell.rockTier === 1) {
      key = 'b1_tile_rock_t1';
    } else if (cell.rockTier === 2) {
      key = 'b1_tile_rock_t2';
    } else {
      const v = (tx * 7 + ty * 13) & 3;
      key = v === 0 ? 'b1_tile_rock_t3' : 'b1_tile_rock_t3_v' + v;
    }
    return drawTileSprite(ctx, bldgRecs, key, tx, ty, zScale, 0);
  }

  function tryDrawB1CorridorTile(ctx, ug, tx, ty, cell, B1_SIZE, zScale) {
    preload();
    if (!isBuildingsEnabled() || !ug || !cell) return false;
    const isCorrConn = cell.permanentCorridor || !!(ug.corridorConnected && ug.corridorConnected[ty * B1_SIZE + tx]);
    const isLink = (nx, ny) => {
      if (nx < 0 || ny < 0 || nx >= B1_SIZE || ny >= B1_SIZE) return false;
      const nc = ug.grid && ug.grid[ny] && ug.grid[ny][nx];
      return !!(nc && nc.excavated && (nc.permanentCorridor || nc.corridor || nc.elevator));
    };
    let axis = 'y';
    if (cell.permanentCorridor) {
      if (ty === 11 && tx !== 11) axis = 'x';
      else if (tx === 11 && ty !== 11) axis = 'y';
      else axis = (isLink(tx < 11 ? tx - 1 : tx + 1, ty) && !isLink(tx, ty < 11 ? ty - 1 : ty + 1)) ? 'x' : 'y';
    } else {
      const hasX = isLink(tx - 1, ty) || isLink(tx + 1, ty);
      const hasY = isLink(tx, ty - 1) || isLink(tx, ty + 1);
      axis = (hasX && !hasY) ? 'x' : 'y';
    }
    const key = cell.permanentCorridor
      ? ('b1_tile_corridor_perm_' + axis)
      : ('b1_tile_corridor_' + (isCorrConn ? 'conn_' : 'disc_') + axis);
    return drawTileSprite(ctx, bldgRecs, key, tx, ty, zScale, 0);
  }

  function tryDrawB1RoomFloorTile(ctx, tx, ty, zScale) {
    preload();
    if (!isBuildingsEnabled()) return false;
    const key = ((tx + ty) & 1) === 0 ? 'b1_tile_room_floor_a' : 'b1_tile_room_floor_b';
    return drawTileSprite(ctx, bldgRecs, key, tx, ty, zScale, 0);
  }

  function tryDrawB1Gadget(ctx, gadgetId, rot, tx, ty, zScale, zOff) {
    preload();
    if (!isBuildingsEnabled() || !gadgetId) return false;
    const d = (((rot || 0) | 0) % 4 + 4) % 4;
    return drawTileSprite(ctx, bldgRecs, `${gadgetId}_d${d}`, tx, ty, zScale, zOff || 0);
  }

  const WALK_CYCLE = [0, 1, 2, 1];

  function getMountedSpriteKey(unit, wallLv) {
    if (!unit) return null;
    const id = unit.id;
    const lv = unit.level || 1;
    const mTok = (wallLv || 2) >= 3 ? 'conc' : 'hesco';
    const lvTok = lv <= 1 ? '' : lv === 2 ? '_lv2' : '_lv3';
    if (id === 'rifle_bunker') {
      const aim = unit.aimAngle != null ? unit.aimAngle : 0.8;
      return `rifle${lvTok}_${mTok}_d${quantizeDir8(aim)}`;
    }
    if (id === 'shotgun_post') {
      const aim = unit.aimAngle != null ? unit.aimAngle : 0.8;
      return `shotgun${lvTok}_${mTok}_d${quantizeDir8(aim)}`;
    }
    if (id === 'vulcan_turret') {
      const aim = unit.aimAngle != null ? unit.aimAngle : 0.8;
      return `vulcan${lvTok}_${mTok}_d${quantizeDir8(aim)}`;
    }
    if (id === 'led_floodlight') {
      const fDir = unit.dir != null ? ((unit.dir | 0) % 4 + 4) % 4 : (unit.aimAngle != null ? quantizeDir4(unit.aimAngle) : 0);
      return `led_floodlight${lvTok}_${mTok}_d${fDir}`;
    }
    return null;
  }

  function tryDrawMountedUnit(ctx, unit, tx, ty, baseZ, state, powered, zScale) {
    preload();
    if (!isBuildingsEnabled() || !unit) return false;
    const id = unit.id;
    if (id !== 'rifle_bunker' && id !== 'shotgun_post' && id !== 'vulcan_turret' && id !== 'led_floodlight') return false;
    const wallCell = state && state.structGrid && state.structGrid[ty] && state.structGrid[ty][tx];
    const wallLv = (wallCell && wallCell.id === 'barricade_wall' && wallCell.level) ? wallCell.level : (baseZ >= 20 ? 3 : 2);
    const mKey = getMountedSpriteKey(unit, wallLv);
    let drew = false;
    if (mKey && bldgRecs[mKey]) {
      if (bldgRecs[mKey].ready && (bldgRecs[mKey].bmp || bldgRecs[mKey].img)) {
        drew = drawTileSprite(ctx, bldgRecs, mKey, tx, ty, zScale, baseZ, 1.0);
      } else {
        ensureRec(bldgRecs[mKey]);
        warmBuildingPrefix(mKey);
      }
    }
    if (!drew) {
      const key = getStructureSpriteKey(unit, state, 0, tx, ty, 0);
      if (!key) return false;
      if (!drawTileSprite(ctx, bldgRecs, key, tx, ty, zScale, baseZ, 0.78)) return false;
    }
    const R = ZS._Renderer;
    if ((id === 'vulcan_turret' || id === 'led_floodlight') && powered && !(unit.empStunTimer > 0) && R && Array.isArray(R.emissiveList)) {
      const gz = baseZ + (id === 'led_floodlight' ? 20 : 6);
      R.emissiveList.push({
        kind: 'dot',
        p: ZS.Iso.gridToScreen(tx + 0.5, ty + 0.5, gz),
        r: 8 * zScale,
        hex: '#5EF2FF',
        alpha: 0.20
      });
    }
    return true;
  }

  function tryDrawZombie(ctx, z, zDef, timeSec, zScale, state, opts) {
    preload();
    if (!isBuildingsEnabled() || unitCount === 0 || !z) return false;
    const type = z.type || 'walker';
    const rec = unitRecs[type] || unitRecs.walker;
    const drawable = rec && (rec.bmp || rec.img);
    if (!rec || !rec.ready || !drawable) return false;

    const isGhost = !!(opts && opts.isGhost);
    const col = quantizeDir8(typeof z.facingAngle === 'number' ? z.facingAngle : Math.PI * 0.75);
    const speed =
      type === 'runner' || type === 'leaper'
        ? 11.5
        : type === 'brute' || type === 'shocker' || type === 'boss'
        ? 5.2
        : 7.4;
    let row = 1;
    let leapZ = 0;
    if (z.leapState) {
      if (z.leapState.phase === 'crouch') {
        leapZ = -1.5;
      } else if (z.leapState.phase === 'air') {
        const u = Math.max(0, Math.min(1, z.leapState.timer / (z.leapState.airDur || 0.42)));
        leapZ = Math.sin(Math.PI * u) * 24;
      }
    } else {
      const step = Math.floor(((timeSec * speed + (z.seed || 0)) % 4 + 4) % 4);
      row = WALK_CYCLE[step];
    }

    const p = ZS.Iso.gridToScreen(z.x, z.y, leapZ);
    const dw = rec.logW * zScale;
    const dh = rec.logH * zScale;
    ctx.drawImage(drawable, col * rec.cellW, row * rec.cellH, rec.cellW, rec.cellH, p.x - rec.originX * zScale, p.y - rec.originY * zScale, dw, dh);

    if ((z.hitFlash || 0) > 0.05) {
      const sc = (zDef && zDef.scale) || 1.0;
      ctx.save();
      ctx.fillStyle = `rgba(255, 255, 255, ${Math.min(0.65, z.hitFlash * 0.7).toFixed(2)})`;
      ctx.beginPath();
      ctx.ellipse(p.x, p.y - 11 * sc * zScale, 7.5 * sc * zScale, 11 * sc * zScale, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
    return true;
  }

  function tryDrawDyingZombie(ctx, dz, zScale) {
    preload();
    if (!isBuildingsEnabled() || unitCount === 0 || !dz) return false;
    const rec = unitRecs[dz.type || 'walker'] || unitRecs.walker;
    const drawable = rec && (rec.bmp || rec.img);
    if (!rec || !rec.ready || !drawable) return false;

    const t = Math.max(0, Math.min(1, dz.timer / (dz.duration || 0.32)));
    const ease = t * t;
    const alpha = Math.max(0, 1 - Math.max(0, (t - 0.58) / 0.42));
    const col = quantizeDir8(typeof dz.facingAngle === 'number' ? dz.facingAngle : Math.PI * 0.75);
    const p = ZS.Iso.gridToScreen(dz.x, dz.y, 0);

    ctx.save();
    ctx.globalAlpha *= alpha;
    ctx.translate(p.x, p.y);
    ctx.rotate((dz.fallDir || 1) * ease * 1.45);
    ctx.drawImage(drawable, col * rec.cellW, rec.cellH, rec.cellW, rec.cellH, -rec.originX * zScale, -rec.originY * zScale, rec.logW * zScale, rec.logH * zScale);
    ctx.restore();
    return true;
  }

  function collectPropItems(renderList, state) {
    preload();
    if (!isEnabled()) return;
    const sg = state && state.structGrid;
    for (let s = 0; s < propSprites.length; s++) {
      const sp = propSprites[s];
      if (!sp.rec || !sp.rec.ready) continue;
      let blocked = false;
      for (let i = 0; i < sp.cells.length && !blocked; i++) {
        const c = sp.cells[i];
        if ((sg && sg[c.y] && sg[c.y][c.x]) || terrainAt(state, c.x, c.y)) blocked = true;
      }
      if (blocked) continue;
      for (let i = 0; i < sp.cells.length; i++) {
        const c = sp.cells[i];
        renderList.push({ kind: 'mini_prop', depth: c.x + c.y + 0.9 + sp.rank[i] * 1e-4, sp, idx: i });
      }
    }
  }

  function drawPropItem(ctx, item, zScale) {
    drawSlice(ctx, item.sp, item.idx, zScale);
  }

  function getNightLights() {
    if (!isEnabled() || !PILOT || !PILOT.lights) return null;
    const state = ZS.Game && ZS.Game.state;
    const sg = state && state.structGrid;
    const out = [];
    for (let i = 0; i < PILOT.lights.length; i++) {
      const l = PILOT.lights[i];
      const sp = propSprites.find((p) => p.id === l.id);
      if (sp && sp.cells.some((c) => (sg && sg[c.y] && sg[c.y][c.x]) || terrainAt(state, c.x, c.y))) continue;
      out.push(l);
    }
    return out;
  }

  function applyPilotTerrain(state) {
    if (!PILOT || !state || !state.terrainGrid) return false;
    const map = PILOT.map;
    const ox = map.origin[0];
    const oy = map.origin[1];
    for (let y = oy; y < oy + map.size; y++) {
      for (let x = ox; x < ox + map.size; x++) {
        if (state.terrainGrid[y]) state.terrainGrid[y][x] = null;
      }
    }
    (map.plateaus || []).forEach((p) => {
      p.cells.forEach((c) => {
        state.terrainGrid[c[1]][c[0]] = { kind: 'plateau' };
      });
      (p.ramps || []).forEach((r) => {
        state.terrainGrid[r.cell[1]][r.cell[0]] = { kind: 'ramp', rampDir: { dx: r.dir[0], dy: r.dir[1] } };
      });
    });
    (map.rockClusters || []).forEach((rc) => {
      rc.cells.forEach((c, i) => {
        const isPeak = c[0] === rc.peak[0] && c[1] === rc.peak[1];
        state.terrainGrid[c[1]][c[0]] = { kind: 'rock', isPeak, variant: i % 6, flip: false };
      });
    });
    terrainVersion += 1;
    return true;
  }

  function getPropFootprints() {
    return propSprites.map((sp) => ({ id: sp.id, type: sp.type, cells: sp.cells.map((c) => [c.x, c.y]) }));
  }

  if (typeof document !== 'undefined') {
    preload();
  }

  return {
    isEnabled,
    isBuildingsEnabled,
    isTerrainReady,
    isFloorReady,
    getStats,
    getStateKey,
    getBackdropStateKey,
    getB1StateKey,
    getIslandImage,
    getBackdropImage,
    tryDrawFloorTile,
    tryDrawPlateauTile,
    tryDrawRampTile,
    tryDrawRockTile,
    hasStructureSprite,
    getItemThumbnailUrl,
    tryDrawStructure,
    tryDrawB1Elevator,
    tryDrawB1PartitionEdge,
    tryDrawB1DugDirtTile,
    tryDrawB1RockTile,
    tryDrawB1CorridorTile,
    tryDrawB1RoomFloorTile,
    tryDrawB1Gadget,
    tryDrawMountedUnit,
    tryDrawZombie,
    tryDrawDyingZombie,
    collectPropItems,
    drawPropItem,
    getNightLights,
    applyPilotTerrain,
    getPropFootprints
  };
})();
