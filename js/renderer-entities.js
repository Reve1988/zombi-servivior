window.ZS = window.ZS || {};

(function () {
  const R = ZS._Renderer;
  const TAU = Math.PI * 2;

  function getZombieStrideFreq(type, zDef) {
    return type === 'runner'
      ? 12.5
      : type === 'leaper'
      ? 13.0
      : type === 'brute'
      ? 5.8
      : type === 'shocker'
      ? 6.4
      : zDef && zDef.isBoss
      ? 4.8
      : 7.8;
  }

  function getQuantizedZombieParams(z, zDef, timeSec) {
    const type = (z && z.type) || 'walker';
    const ang = typeof (z && z.facingAngle) === 'number' ? z.facingAngle : Math.PI * 0.75;
    const dirIdx = Math.round((((ang % TAU) + TAU) % TAU) / TAU * 16) % 16;
    const qAng = (dirIdx / 16) * TAU;
    const freq = getZombieStrideFreq(type, zDef);
    const stride = z && z.leapState ? 0 : Math.sin(timeSec * freq + ((z && z.seed) || 0));
    const strideBucket = Math.max(-3, Math.min(3, Math.round(stride * 3)));
    const qStride = strideBucket / 3;
    return { dirIdx, qAng, strideBucket, qStride };
  }

  function getZombiePoseMetrics(z, zDef, timeSec, quantOverride) {
    const sc = zDef.scale || 1.0;
    const type = z.type || 'walker';
    const freq = getZombieStrideFreq(type, zDef);
    const stride = quantOverride
      ? quantOverride.qStride
      : z.leapState
      ? 0
      : Math.sin(timeSec * freq + (z.seed || 0));
    const bobAmp = type === 'runner'
      ? 1.8
      : type === 'leaper'
      ? 1.9
      : type === 'brute'
      ? 1.6
      : type === 'spitter'
      ? 1.8
      : 2.1;
    const bob = z.leapState ? 0 : Math.abs(stride) * bobAmp;

    let leapLift = 0;
    let crouch = 0;
    if (z.leapState) {
      if (z.leapState.phase === 'crouch') {
        crouch = -2.0;
      } else if (z.leapState.phase === 'air') {
        const u = Math.max(0, Math.min(1, z.leapState.timer / (z.leapState.airDur || 0.42)));
        leapLift = Math.sin(Math.PI * u) * 26;
      }
    }
    const legZ = 1 + leapLift;
    const bodyBaseZ = Math.max(0.5, 1 + leapLift + crouch + bob);

    const ang = quantOverride
      ? quantOverride.qAng
      : typeof z.facingAngle === 'number'
      ? z.facingAngle
      : Math.PI * 0.75;
    const fx = Math.cos(ang);
    const fy = Math.sin(ang);
    const px = -fy;
    const py = fx;

    let headFwd = 0.05 * sc;
    let headZ = bodyBaseZ + 13.0 * sc;
    let headW = 0.31 * sc;
    let headH = 10.6 * sc;
    let topZ = bodyBaseZ + 26.8 * sc;

    if (type === 'runner') {
      headFwd = 0.25 * sc;
      headZ = bodyBaseZ + 11.2 * sc;
      headW = 0.32 * sc;
      headH = 10.8 * sc;
      topZ = bodyBaseZ + 25.4 * sc;
    } else if (type === 'brute') {
      headFwd = 0.06 * sc;
      headZ = bodyBaseZ + 11.8 * sc;
      headW = 0.28 * sc;
      headH = 8.4 * sc;
      topZ = bodyBaseZ + 23.2 * sc;
    } else if (type === 'spitter') {
      headFwd = 0.22 * sc;
      headZ = bodyBaseZ + 8.8 * sc;
      headW = 0.24 * sc;
      headH = 6.0 * sc;
      topZ = bodyBaseZ + 18.2 * sc;
    } else if (type === 'leaper') {
      headFwd = 0.30 * sc;
      headZ = bodyBaseZ + 7.2 * sc;
      headW = 0.22 * sc;
      headH = 5.4 * sc;
      topZ = bodyBaseZ + 16.5 * sc;
    } else if (type === 'shocker') {
      headFwd = 0.03 * sc;
      headZ = bodyBaseZ + 13.6 * sc;
      headW = 0.25 * sc;
      headH = 6.2 * sc;
      topZ = bodyBaseZ + 28.0 * sc;
    } else if (zDef.isBoss) {
      headFwd = 0.05 * sc;
      headZ = bodyBaseZ + 12.2 * sc;
      headW = 0.28 * sc;
      headH = 8.8 * sc;
      topZ = bodyBaseZ + 28.5 * sc;
    }

    return { sc, type, stride, bob, legZ, bodyBaseZ, leapLift, crouch, ang, fx, fy, px, py, headFwd, headZ, headW, headH, topZ };
  }

  function getQuantizedZombiePoseMetrics(z, zDef, timeSec, zScale) {
    const canQuant =
      z &&
      !((z.hitFlash || 0) > 0.001) &&
      !z.leapState &&
      !(zDef && zDef.isBoss && z.chargeState);
    const quant = canQuant ? getQuantizedZombieParams(z, zDef, timeSec) : null;
    const pose = getZombiePoseMetrics(z, zDef, timeSec, quant);
    if (quant) pose._quant = quant;
    return pose;
  }

  const _eyeC = { x: 0, y: 0 };
  const _eyeL = { x: 0, y: 0 };
  const _eyeR = { x: 0, y: 0 };
  const _occTop = { x: 0, y: 0 };
  const _occBot = { x: 0, y: 0 };
  const _zBasePos = { x: 0, y: 0 };

  function getZombieEyePositions(z, zDef, timeSec, zScale, prePose) {
    const Iso = ZS.Iso;
    const m = prePose || getZombiePoseMetrics(z, zDef, timeSec);
    const eyeWorldX = z.x + m.fx * (m.headFwd + m.headW * 0.44);
    const eyeWorldY = z.y + m.fy * (m.headFwd + m.headW * 0.44);
    const eyeWorldZ = m.headZ + m.headH * 0.46;

    const sepWorld = m.headW * 0.24;
    const cPos = Iso.projectTo(eyeWorldX, eyeWorldY, eyeWorldZ, _eyeC);
    const lPos = Iso.projectTo(eyeWorldX - m.px * sepWorld, eyeWorldY - m.py * sepWorld, eyeWorldZ, _eyeL);
    const rPos = Iso.projectTo(eyeWorldX + m.px * sepWorld, eyeWorldY + m.py * sepWorld, eyeWorldZ, _eyeR);

    return {
      cx: cPos.x,
      cy: cPos.y,
      lx: lPos.x,
      ly: lPos.y,
      rx: rPos.x,
      ry: rPos.y,
      sc: m.sc
    };
  }

  function drawZombieEyePinpoints(ctx, eyes, zDef, zScale, P) {
    const eyeSz = Math.max(2.0, 2.3 * eyes.sc * zScale);
    ctx.fillStyle = P.outlineDark || '#1B2430';
    ctx.fillRect(eyes.lx - eyeSz * 0.5 - 0.8, eyes.ly - eyeSz * 0.5 - 0.8, eyeSz + 1.6, eyeSz + 1.6);
    ctx.fillRect(eyes.rx - eyeSz * 0.5 - 0.8, eyes.ry - eyeSz * 0.5 - 0.8, eyeSz + 1.6, eyeSz + 1.6);

    ctx.fillStyle = zDef.eyeColor || P.danger;
    ctx.fillRect(eyes.lx - eyeSz * 0.5, eyes.ly - eyeSz * 0.5, eyeSz, eyeSz);
    ctx.fillRect(eyes.rx - eyeSz * 0.5, eyes.ry - eyeSz * 0.5, eyeSz, eyeSz);
  }

  function isZombieEyesOccluded(state, z, eyes, zScale) {
    const DATA = ZS.DATA;
    const Iso = ZS.Iso;
    const N = DATA.GRID_SIZE;
    const tx = Math.floor(z.x);
    const ty = Math.floor(z.y);
    const prevElev = Iso.getElevationOffset ? Iso.getElevationOffset() : 0;
    const getElev = (gx, gy) => (ZS.Game && ZS.Game.getTerrainElevationAt ? ZS.Game.getTerrainElevationAt(gx, gy) : 0);
    const offsets = [
      [1, 0],
      [0, 1],
      [1, 1]
    ];
    try {
      for (let k = 0; k < offsets.length; k++) {
        const sx = tx + offsets[k][0];
        const sy = ty + offsets[k][1];
        if (sx < 0 || sy < 0 || sx >= N || sy >= N) continue;
        if (sx + sy + 1.0 <= z.x + z.y + 0.05) continue;

        const tCell = state.terrainGrid && state.terrainGrid[sy] && state.terrainGrid[sy][sx];
        const sElev = getElev(sx + 0.5, sy + 0.5);
        if (Iso.setElevationOffset) Iso.setElevationOffset(sElev);

        const st = state.structGrid[sy] && state.structGrid[sy][sx];
        if (st) {
          const def = st.id === 'command_hq' ? DATA.HQ_STATS : DATA.ITEMS[st.id];
          if (!(def && def.passable)) {
            const hqLv = state.hqLevel || 1;
            const hqOccH = hqLv === 1 ? 18 : hqLv === 2 ? 26 : hqLv === 3 ? 36 : hqLv === 4 ? 46 : 54;
            const structH = st.id === 'command_hq' ? hqOccH : R.getStructVisualTopZ(st.id, st.level || 1);
            const topPos = Iso.projectTo(sx + 0.5, sy + 0.5, structH, _occTop);
            const botPos = Iso.projectTo(sx + 1, sy + 1, 0, _occBot);
            const halfW = 26 * zScale;
            if (
              eyes.cx >= topPos.x - halfW &&
              eyes.cx <= topPos.x + halfW &&
              eyes.cy >= topPos.y &&
              eyes.cy <= botPos.y
            ) {
              return true;
            }
          }
        }

        if (tCell && tCell.kind === 'rock') {
          if (Iso.setElevationOffset) Iso.setElevationOffset(0);
          const rockH = DATA.ROCK_TOP_Z != null ? DATA.ROCK_TOP_Z : 17;
          const topPos = Iso.projectTo(sx + 0.5, sy + 0.5, rockH, _occTop);
          const botPos = Iso.projectTo(sx + 1, sy + 1, 0, _occBot);
          const halfW = 24 * zScale;
          if (
            eyes.cx >= topPos.x - halfW &&
            eyes.cx <= topPos.x + halfW &&
            eyes.cy >= topPos.y &&
            eyes.cy <= botPos.y
          ) {
            return true;
          }
        }
      }
      return false;
    } finally {
      if (Iso.setElevationOffset) Iso.setElevationOffset(prevElev);
    }
  }

  function drawZombie(ctx, z, timeSec, zScale, state, opts) {
    const Iso = ZS.Iso;
    const P = ZS.DATA.PALETTE;
    const zDef = ZS.DATA.ZOMBIES[z.type] || ZS.DATA.ZOMBIES.walker;
    const isGhost = !!(opts && opts.isGhost);
    const isSil = !!window.ZS_SILHOUETTE_MODE;

    const m = !isGhost && z._framePose
      ? z._framePose
      : getZombiePoseMetrics(z, zDef, timeSec);
    const { sc } = m;

    const basePos = Iso.projectTo(z.x, z.y, 1, _zBasePos);

    // Boss Siege Charge trailing afterimages (3 echoes: alpha 0.18 / 0.30 / 0.42)
    if (zDef.isBoss && !isGhost && !isSil && z.chargeState && z.chargeState.phase === 'dash') {
      const cs = z.chargeState;
      const trailFracs = [0.28, 0.52, 0.76];
      const alphas = [0.18, 0.30, 0.42];
      for (let tIdx = 0; tIdx < trailFracs.length; tIdx++) {
        const f = trailFracs[tIdx];
        const ghost = {
          ...z,
          x: cs.startX + (z.x - cs.startX) * f,
          y: cs.startY + (z.y - cs.startY) * f,
          hitFlash: 0,
          _framePose: null,
          _frameEyes: null,
          _frameEyesOccluded: false
        };
        ctx.save();
        ctx.globalAlpha = alphas[tIdx];
        const prevGhostEm = R.emissiveList;
        R.emissiveList = null;
        drawZombie(ctx, ghost, timeSec, zScale, state, { isGhost: true });
        R.emissiveList = prevGhostEm;
        ctx.restore();
      }
    }

    // Boss: dark abyssal ground shadow ring + pulsing danger threat ring + windup lane / glow (hidden in silhouette mode)
    if (zDef.isBoss && !isGhost && !isSil) {
      if (z.chargeState && z.chargeState.phase === 'windup') {
        const cs = z.chargeState;
        const cDx = cs.targetX - z.x;
        const cDy = cs.targetY - z.y;
        const cLen = Math.max(0.01, Math.hypot(cDx, cDy));
        const perpX = (-cDy / cLen) * 0.3;
        const perpY = (cDx / cLen) * 0.3;
        const p1 = Iso.gridToScreen(z.x + perpX, z.y + perpY, 0.6);
        const p2 = Iso.gridToScreen(cs.targetX + perpX, cs.targetY + perpY, 0.6);
        const p3 = Iso.gridToScreen(cs.targetX - perpX, cs.targetY - perpY, 0.6);
        const p4 = Iso.gridToScreen(z.x - perpX, z.y - perpY, 0.6);
        ctx.save();
        ctx.fillStyle = 'rgba(255, 77, 109, 0.14)';
        ctx.beginPath();
        ctx.moveTo(p1.x, p1.y);
        ctx.lineTo(p2.x, p2.y);
        ctx.lineTo(p3.x, p3.y);
        ctx.lineTo(p4.x, p4.y);
        ctx.closePath();
        ctx.fill();
        ctx.setLineDash([5, 4]);
        ctx.strokeStyle = P.danger;
        ctx.lineWidth = 1.8 * zScale;
        ctx.stroke();
        ctx.setLineDash([]);

        const glowP = Iso.gridToScreen(z.x, z.y, 14);
        ctx.fillStyle = 'rgba(255, 77, 109, 0.32)';
        ctx.beginPath();
        ctx.ellipse(glowP.x, glowP.y, 30 * zScale, 30 * zScale, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }

      const pulse = 0.94 + 0.09 * Math.sin(timeSec * 5);
      ctx.fillStyle = 'rgba(18, 6, 26, 0.52)';
      ctx.strokeStyle = 'rgba(224, 64, 251, 0.45)';
      ctx.lineWidth = 2.2 * zScale;
      ctx.beginPath();
      ctx.ellipse(basePos.x, basePos.y, 18.5 * sc * zScale * pulse, 9.5 * sc * zScale * pulse, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = P.dangerFill;
      ctx.strokeStyle = P.danger;
      ctx.lineWidth = 1.9 * zScale;
      ctx.beginPath();
      ctx.ellipse(basePos.x, basePos.y, 14.5 * sc * zScale * pulse, 7.4 * sc * zScale * pulse, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    }

    // Leaper landing shadow preview on target tile (grows as leaper approaches landing)
    if (!isGhost && !isSil && z.leapState) {
      const ls = z.leapState;
      const u = ls.phase === 'crouch'
        ? 0.35 + 0.25 * (ls.timer / (ls.crouchDur || 0.12))
        : 0.6 + 0.4 * Math.min(1, ls.timer / (ls.airDur || 0.42));
      const lSh = Iso.gridToScreen(ls.targetX, ls.targetY + 0.05, 0.5);
      ctx.fillStyle = 'rgba(0, 0, 0, 0.45)';
      ctx.beginPath();
      ctx.ellipse(lSh.x, lSh.y, 14 * u * zScale, 7 * u * zScale, 0, 0, Math.PI * 2);
      ctx.fill();
    }

    // War Cry frenzy ring (dashed #E040FB r=0.30 around buffed zombie)
    if (!isGhost && !isSil && z.frenzyTimer > 0) {
      R.drawIsoCircle(ctx, z.x, z.y, 0.30 * sc, P.zombieBossCrack || '#E040FB', null, [3, 2], 1.5 * zScale);
    }

    if (!isSil && ZS.MiniatureBg && ZS.MiniatureBg.tryDrawZombie &&
        ZS.MiniatureBg.tryDrawZombie(ctx, z, zDef, timeSec, zScale, state, opts)) {
      // Drawn via pre-rendered Blender miniature sprite sheet
    } else {
      ctx.fillStyle = isSil ? 'rgba(15, 23, 42, 0.28)' : 'rgba(8, 12, 18, 0.42)';
      ctx.beginPath();
      ctx.ellipse(basePos.x, basePos.y, 9 * sc * zScale, 4.8 * sc * zScale, 0, 0, Math.PI * 2);
      ctx.fill();
    }

    if (!isGhost) {
      // Slowed EMP cyan tint ring
      if (z.slowTimer > 0) {
        ctx.strokeStyle = P.power;
        ctx.lineWidth = 1.4 * zScale;
        ctx.beginPath();
        ctx.ellipse(basePos.x, basePos.y, 10.2 * sc * zScale, 5.4 * sc * zScale, 0, 0, Math.PI * 2);
        ctx.stroke();
      }

      // Gate slow aura ring (#C9D3DE, distinct from EMP cyan #5EF2FF)
      if (z.inGateAura && !isSil) {
        ctx.strokeStyle = P.gateSlowRing || '#C9D3DE';
        ctx.lineWidth = 1.5 * zScale;
        ctx.beginPath();
        ctx.ellipse(basePos.x, basePos.y, 11.4 * sc * zScale, 6.0 * sc * zScale, 0, 0, Math.PI * 2);
        ctx.stroke();
      }

      // Lv.3 Razor Pad Vulnerability ring (+15% incoming projectile damage)
      if (z.vulnOnPad && !isSil) {
        ctx.fillStyle = P.dangerFill;
        ctx.strokeStyle = P.danger;
        ctx.lineWidth = 1.4 * zScale;
        ctx.beginPath();
        ctx.ellipse(basePos.x, basePos.y, 11.6 * sc * zScale, 6.0 * sc * zScale, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
      }
    }
  }

  const _rkCur = { x: 0, y: 0 };
  const _rkPrev = { x: 0, y: 0 };
  const _rkGnd = { x: 0, y: 0 };
  const _rkTmp = { x: 0, y: 0 };

  function drawProjectiles(ctx, projectiles, zScale, viewW, viewH) {
    if (!projectiles || projectiles.length === 0) return;
    const Iso = ZS.Iso;
    const P = ZS.DATA.PALETTE;
    const isSil = !!window.ZS_SILHOUETTE_MODE;
    const vp = viewW != null ? { w: viewW, h: viewH } : Iso.getViewport();
    const pad = Math.max(60, 80 * zScale);
    const getElev = (gx, gy) => (ZS.Game && ZS.Game.getTerrainElevationAt ? ZS.Game.getTerrainElevationAt(gx, gy) : 0);
    const prevElev = Iso.getElevationOffset ? Iso.getElevationOffset() : 0;
    try {
      for (let i = 0; i < projectiles.length; i++) {
        const p = projectiles[i];
        if (Iso.setElevationOffset) Iso.setElevationOffset(0);
        if (p.kind === 'rocket') {
          if (isSil) continue;
          const sZ = p.startZ != null ? p.startZ : 18;
          const tZ = p.targetZ != null ? p.targetZ : 0;
          const lift = Math.max(24, (p.peakZ || 62) - Math.max(sZ, tZ));
          const arcProj = (u, outPt) => {
            const gx = p.startX + (p.targetX - p.startX) * u;
            const gy = p.startY + (p.targetY - p.startY) * u;
            const linZ = sZ + (tZ - sZ) * u;
            const gz = linZ + 4 * lift * u * (1 - u);
            return Iso.projectTo(gx, gy, gz, outPt);
          };
          const maxL = p.maxLife || 0.6;
          const uNow = Math.max(0, Math.min(1, 1 - Math.max(0, p.life) / maxL));
          const curP = arcProj(uNow, _rkCur);
          if (curP.x < -pad || curP.x > vp.w + pad || curP.y < -pad || curP.y > vp.h + pad) continue;
          const prevP = arcProj(Math.max(0, uNow - 0.045), _rkPrev);
          const angScreen = Math.atan2(curP.y - prevP.y, curP.x - prevP.x);

          // Ground shadow directly below rocket height for clear altitude reading
          const gPos = Iso.projectTo(p.x, p.y, getElev(p.x, p.y) + 0.5, _rkGnd);
          ctx.save();
          ctx.fillStyle = 'rgba(8, 12, 18, 0.30)';
          ctx.beginPath();
          ctx.ellipse(gPos.x, gPos.y, 4.5 * zScale, 2.2 * zScale, 0, 0, Math.PI * 2);
          ctx.fill();

          // Subtle parabolic vapor smoke ribbon behind the rocket
          ctx.strokeStyle = 'rgba(226, 232, 240, 0.42)';
          ctx.lineWidth = 2.0 * zScale;
          ctx.lineCap = 'round';
          ctx.beginPath();
          const uTail = Math.max(0, uNow - 0.20);
          for (let s = 0; s <= 4; s++) {
            const su = uTail + ((uNow - uTail) * s) / 4;
            const sp = arcProj(su, _rkTmp);
            if (s === 0) ctx.moveTo(sp.x, sp.y);
            else ctx.lineTo(sp.x, sp.y);
          }
          ctx.stroke();

          // Oriented rocket projectile (exhaust plume -> tail fins -> steel body -> warhead cone)
          ctx.translate(curP.x, curP.y);
          ctx.rotate(angScreen);

          // Flame exhaust cone
          ctx.fillStyle = '#FF8A3D';
          ctx.beginPath();
          ctx.moveTo(-4.0 * zScale, -2.0 * zScale);
          ctx.lineTo(-10.5 * zScale, 0);
          ctx.lineTo(-4.0 * zScale, 2.0 * zScale);
          ctx.closePath();
          ctx.fill();
          ctx.fillStyle = '#FFFBEB';
          ctx.beginPath();
          ctx.arc(-4.5 * zScale, 0, 1.5 * zScale, 0, Math.PI * 2);
          ctx.fill();

          // Stabilizer tail fins
          ctx.fillStyle = '#475569';
          ctx.fillRect(-4.2 * zScale, -2.6 * zScale, 2.0 * zScale, 5.2 * zScale);

          // Cylindrical fuselage
          ctx.fillStyle = '#CBD5E1';
          ctx.fillRect(-3.6 * zScale, -1.4 * zScale, 6.2 * zScale, 2.8 * zScale);

          // Armored warhead nose cone
          ctx.fillStyle = p.isLv3 ? '#FF5A36' : '#E0603A';
          ctx.beginPath();
          ctx.moveTo(2.4 * zScale, -1.5 * zScale);
          ctx.lineTo(6.0 * zScale, 0);
          ctx.lineTo(2.4 * zScale, 1.5 * zScale);
          ctx.closePath();
          ctx.fill();
          ctx.restore();
          continue;
        }
        if (p.kind === 'acid_glob') {
          if (isSil) continue;
          const elevS = getElev(p.startX, p.startY);
          const elevT = getElev(p.targetX, p.targetY);
          const pStart = Iso.gridToScreen(p.startX, p.startY, 20 + elevS);
          const pEnd = Iso.gridToScreen(p.targetX, p.targetY, 20 + elevT);
          if ((pStart.x < -pad && pEnd.x < -pad) || (pStart.x > vp.w + pad && pEnd.x > vp.w + pad) ||
              (pStart.y < -pad && pEnd.y < -pad) || (pStart.y > vp.h + pad && pEnd.y > vp.h + pad)) {
            continue;
          }
          const prog = Math.max(0, Math.min(1, 1 - p.life / (p.maxLife || 0.4)));
          const arcPt = (u) => {
            const gx = p.startX + (p.targetX - p.startX) * u;
            const gy = p.startY + (p.targetY - p.startY) * u;
            const gz = 11 + elevS + (elevT - elevS) * u + Math.sin(Math.PI * u) * 18;
            return Iso.gridToScreen(gx, gy, gz);
          };
          ctx.save();
          ctx.setLineDash([2, 4]);
          ctx.strokeStyle = 'rgba(200, 245, 66, 0.45)';
          ctx.lineWidth = 1.4 * zScale;
          ctx.beginPath();
          for (let k = 0; k <= 10; k++) {
            const u = (prog * k) / 10;
            const pt = arcPt(u);
            if (k === 0) ctx.moveTo(pt.x, pt.y);
            else ctx.lineTo(pt.x, pt.y);
          }
          ctx.stroke();
          ctx.setLineDash([]);

          const trailOffsets = [0.16, 0.10, 0.05];
          for (let k = 0; k < trailOffsets.length; k++) {
            const tu = Math.max(0, prog - trailOffsets[k]);
            const tp = arcPt(tu);
            ctx.fillStyle = `rgba(200, 245, 66, ${(0.20 + k * 0.20).toFixed(2)})`;
            ctx.beginPath();
            ctx.arc(tp.x, tp.y, (2.0 + k * 0.6) * zScale, 0, Math.PI * 2);
            ctx.fill();
          }
          const cur = arcPt(prog);
          ctx.fillStyle = P.mutantAcid || '#C8F542';
          ctx.beginPath();
          ctx.arc(cur.x, cur.y, 4.0 * zScale, 0, Math.PI * 2);
          ctx.fill();
          ctx.restore();
          continue;
        }
        if (p.kind === 'acid_mount_ring') {
          if (isSil) continue;
          const c = Iso.gridToScreen(p.x, p.y, (p.z || 22) + getElev(p.x, p.y));
          if (c.x < -pad || c.x > vp.w + pad || c.y < -pad || c.y > vp.h + pad) continue;
          const alpha = Math.max(0, p.life / (p.maxLife || 0.30));
          ctx.save();
          ctx.globalAlpha = alpha * 0.9;
          ctx.strokeStyle = p.color || P.mutantAcid || '#C8F542';
          ctx.lineWidth = 1.6 * zScale;
          ctx.setLineDash([3, 2]);
          ctx.beginPath();
          ctx.ellipse(c.x, c.y, (p.radius || 0.18) * 32 * zScale, (p.radius || 0.18) * 16 * zScale, 0, 0, Math.PI * 2);
          ctx.stroke();
          ctx.setLineDash([]);
          ctx.restore();
          continue;
        }
        if (p.kind === 'emp_ring') {
          if (isSil) continue;
          if (Iso.setElevationOffset) Iso.setElevationOffset(getElev(p.x, p.y));
          const c = Iso.gridToScreen(p.x, p.y, 2);
          const rMax = (p.radius || 2.1) * 38 * zScale;
          if (c.x + rMax < 0 || c.x - rMax > vp.w || c.y + rMax < 0 || c.y - rMax > vp.h) continue;
          const t = Math.max(0, Math.min(1, 1 - p.life / (p.maxLife || 0.35)));
          const r = Math.max(0.15, (p.radius || 2.1) * t);
          const alpha = Math.max(0, p.life / (p.maxLife || 0.35));
          ctx.save();
          ctx.globalAlpha = Math.min(1, alpha * 1.1);
          R.drawIsoCircle(ctx, p.x, p.y, r, p.color || P.mutantEmp || '#B26BFF', 'rgba(178, 107, 255, 0.10)', [], 2.0 * zScale);
          if (r > 0.65) {
            R.drawIsoCircle(ctx, p.x, p.y, r * 0.66, 'rgba(178, 107, 255, 0.5)', null, [3, 3], 1.4 * zScale);
          }
          ctx.restore();
          continue;
        }
        if (p.kind === 'warcry_ring') {
          if (isSil) continue;
          if (Iso.setElevationOffset) Iso.setElevationOffset(getElev(p.x, p.y));
          const c = Iso.gridToScreen(p.x, p.y, 2);
          const rMax = (p.radius || 3.8) * 38 * zScale;
          if (c.x + rMax < 0 || c.x - rMax > vp.w || c.y + rMax < 0 || c.y - rMax > vp.h) continue;
          const t = Math.max(0, Math.min(1, 1 - p.life / (p.maxLife || 0.50)));
          const r = Math.max(0.25, (p.radius || 3.8) * t);
          const alpha = Math.max(0, p.life / (p.maxLife || 0.50));
          ctx.save();
          ctx.globalAlpha = alpha * 0.9;
          R.drawIsoCircle(ctx, p.x, p.y, r, p.color || '#E040FB', 'rgba(224, 64, 251, 0.06)', [], 2.2 * zScale);
          R.drawIsoCircle(ctx, p.x, p.y, r * 0.68, 'rgba(224, 64, 251, 0.55)', null, [], 1.8 * zScale);
          ctx.restore();
          continue;
        }
        if (p.kind === 'bleed_burst') {
          if (isSil) continue;
          const b = Iso.gridToScreen(p.x, p.y, (p.z || 3) + getElev(p.x, p.y));
          if (b.x < -pad || b.x > vp.w + pad || b.y < -pad || b.y > vp.h + pad) continue;
          const alpha = Math.max(0, p.life / (p.maxLife || 0.32));
          ctx.save();
          ctx.globalAlpha = alpha;
          ctx.strokeStyle = P.danger;
          ctx.lineWidth = 2.0 * zScale;
          for (let k = 0; k < 8; k++) {
            const a = (k / 8) * Math.PI * 2;
            ctx.beginPath();
            ctx.moveTo(b.x + Math.cos(a) * 8 * zScale, b.y + Math.sin(a) * 5 * zScale);
            ctx.lineTo(b.x + Math.cos(a) * 16 * zScale, b.y + Math.sin(a) * 9.5 * zScale);
            ctx.stroke();
          }
          ctx.restore();
          continue;
        }
        if (p.kind === 'ring') {
          if (Iso.setElevationOffset) Iso.setElevationOffset(getElev(p.x, p.y));
          const c = Iso.gridToScreen(p.x, p.y, 2);
          const rMax = (p.radius || 0.8) * 38 * zScale;
          if (c.x + rMax < 0 || c.x - rMax > vp.w || c.y + rMax < 0 || c.y - rMax > vp.h) continue;
          const alpha = Math.max(0, p.life / (p.maxLife || 0.2));
          ctx.save();
          ctx.globalAlpha = alpha * 0.85;
          R.drawIsoCircle(ctx, p.x, p.y, p.radius || 0.8, p.color || '#FF9F43', p.fillColor || 'rgba(255, 159, 67, 0.22)');
          ctx.restore();
          continue;
        }
        if (p.kind === 'promo_ring') {
          const c = Iso.gridToScreen(p.x, p.y, (p.z || 18) + getElev(p.x, p.y));
          if (c.x < -pad || c.x > vp.w + pad || c.y < -pad || c.y > vp.h + pad) continue;
          const t = 1 - Math.max(0, p.life / (p.maxLife || 0.8));
          ctx.save();
          ctx.globalAlpha = (1 - t) * 0.92;
          ctx.strokeStyle = p.color || '#FFD34D';
          ctx.lineWidth = 2.4 * zScale;
          ctx.beginPath();
          ctx.ellipse(c.x, c.y, (10 + t * 24) * zScale, (5.5 + t * 13) * zScale, 0, 0, Math.PI * 2);
          ctx.stroke();
          ctx.restore();
          continue;
        }
        if (p.kind === 'spark') {
          const p1 = Iso.gridToScreen(p.x1, p.y1, (p.z || 10) + getElev(p.x1, p.y1));
          const p2 = Iso.gridToScreen(p.x2, p.y2, (p.z || 10) + getElev(p.x2, p.y2));
          ctx.save();
          ctx.globalAlpha = Math.max(0, p.life / (p.maxLife || 0.12));
          ctx.strokeStyle = p.color || '#FF8A3D';
          ctx.lineWidth = 2.4 * zScale;
          ctx.beginPath();
          ctx.moveTo(p1.x, p1.y);
          ctx.lineTo((p1.x + p2.x) * 0.5 + 3 * zScale, (p1.y + p2.y) * 0.5 - 4 * zScale);
          ctx.lineTo(p2.x, p2.y);
          ctx.stroke();
          ctx.restore();
          continue;
        }
        if (p.kind === 'sniper_trail') {
          const p1 = Iso.gridToScreen(p.x1, p.y1, p.z || 24);
          const p2 = Iso.gridToScreen(p.x2, p.y2, p.z || 24);
          ctx.save();
          ctx.globalAlpha = Math.max(0, p.life / (p.maxLife || 0.15)) * 0.9;
          ctx.strokeStyle = '#FFFFFF';
          ctx.lineWidth = 3.2 * zScale;
          ctx.lineCap = 'round';
          ctx.beginPath();
          ctx.moveTo(p1.x, p1.y);
          ctx.lineTo(p2.x, p2.y);
          ctx.stroke();
          ctx.restore();
          continue;
        }
        if (p.kind === 'chain') {
          ctx.strokeStyle = ZS.DATA.PALETTE.power;
          ctx.lineWidth = 2.2 * (p.widthMult || 1.0) * zScale;
          ctx.beginPath();
          for (let k = 0; k < p.points.length; k++) {
            const ptG = p.points[k];
            const pt = Iso.gridToScreen(ptG.x, ptG.y, 14 + getElev(ptG.x, ptG.y));
            if (k === 0) ctx.moveTo(pt.x, pt.y);
            else ctx.lineTo(pt.x + (Math.random() - 0.5) * 6, pt.y + (Math.random() - 0.5) * 6);
          }
          ctx.stroke();
          continue;
        }

        const cur = Iso.gridToScreen(p.x, p.y, p.z || 12);
        if (cur.x < -pad || cur.x > vp.w + pad || cur.y < -pad || cur.y > vp.h + pad) continue;
        if (p.isHqOmega || p.projType === 'hq_omega') {
          const tail = Iso.gridToScreen(p.x - p.vx * 0.06, p.y - p.vy * 0.06, p.z || 44);
          ctx.save();
          ctx.lineCap = 'round';
          ctx.strokeStyle = 'rgba(94, 242, 255, 0.38)';
          ctx.lineWidth = 7.2 * zScale;
          ctx.beginPath();
          ctx.moveTo(tail.x, tail.y);
          ctx.lineTo(cur.x, cur.y);
          ctx.stroke();
          ctx.strokeStyle = '#5EF2FF';
          ctx.lineWidth = (p.width || 3.4) * zScale;
          ctx.beginPath();
          ctx.moveTo(tail.x, tail.y);
          ctx.lineTo(cur.x, cur.y);
          ctx.stroke();
          ctx.strokeStyle = '#FFFFFF';
          ctx.lineWidth = 1.45 * zScale;
          ctx.beginPath();
          ctx.moveTo(tail.x * 0.35 + cur.x * 0.65, tail.y * 0.35 + cur.y * 0.65);
          ctx.lineTo(cur.x, cur.y);
          ctx.stroke();
          ctx.fillStyle = '#FFFFFF';
          ctx.beginPath();
          ctx.arc(cur.x, cur.y, 2.3 * zScale, 0, Math.PI * 2);
          ctx.fill();
          ctx.restore();
          continue;
        }
        const prev = Iso.gridToScreen(p.x - p.vx * 0.035, p.y - p.vy * 0.035, p.z || 12);
        ctx.strokeStyle = p.color || '#ffe484';
        ctx.lineWidth = (p.width || 2.2) * zScale;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(prev.x, prev.y);
        ctx.lineTo(cur.x, cur.y);
        ctx.stroke();
      }
    } finally {
      if (Iso.setElevationOffset) Iso.setElevationOffset(prevElev);
    }
  }

  function drawGroundStains(ctx, stains, zScale, viewW, viewH) {
    if (!stains || stains.length === 0) return;
    const Iso = ZS.Iso;
    const vp = viewW != null ? { w: viewW, h: viewH } : Iso.getViewport();
    const pad = Math.max(40, 56 * zScale);
    const getElev = (gx, gy) => (ZS.Game && ZS.Game.getTerrainElevationAt ? ZS.Game.getTerrainElevationAt(gx, gy) : 0);
    ctx.save();
    for (let i = 0; i < stains.length; i++) {
      const stn = stains[i];
      const elev = getElev(stn.x, stn.y);
      const spChk = Iso.gridToScreen(stn.x, stn.y, 1 + elev);
      if (spChk.x < -pad || spChk.x > vp.w + pad || spChk.y < -pad || spChk.y > vp.h + pad) continue;
      if (stn.kind === 'acid_puddle') {
        const fade = Math.min(1, stn.life / Math.min(1.0, stn.maxLife || 2.5));
        const p = Iso.gridToScreen(stn.x, stn.y, 0.65 + elev);
        const rx = (stn.radius || 0.32) * 30 * zScale;
        const ry = (stn.radius || 0.32) * 15 * zScale;
        ctx.globalAlpha = fade;
        ctx.fillStyle = 'rgba(200, 245, 66, 0.55)';
        ctx.strokeStyle = stn.subColor || '#6E8A1E';
        ctx.lineWidth = 1.5 * zScale;
        ctx.beginPath();
        ctx.ellipse(p.x, p.y, rx, ry, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();

        const drops = [[-6, -4], [5, -7], [9, 2], [-9, 3], [1, -10]];
        ctx.fillStyle = stn.color || '#C8F542';
        for (let k = 0; k < drops.length; k++) {
          ctx.beginPath();
          ctx.arc(p.x + drops[k][0] * zScale, p.y + drops[k][1] * zScale, 1.6 * zScale, 0, Math.PI * 2);
          ctx.fill();
        }
        continue;
      }
      if (stn.kind === 'crater_crack') {
        const fade = Math.min(1, stn.life / Math.min(1.6, stn.maxLife || 5.5));
        const p = Iso.gridToScreen(stn.x, stn.y, 0.7 + elev);
        ctx.globalAlpha = fade * 0.78;
        ctx.strokeStyle = '#1B2430';
        ctx.lineWidth = 2.0 * zScale;
        const baseA = (stn.seed || 0) * 0.5;
        for (let k = 0; k < 6; k++) {
          const a = baseA + (k / 6) * Math.PI * 2;
          const len = (10 + (k % 2) * 5) * zScale;
          ctx.beginPath();
          ctx.moveTo(p.x, p.y);
          ctx.lineTo(p.x + Math.cos(a) * len, p.y + Math.sin(a) * len * 0.55);
          ctx.stroke();
        }
        continue;
      }
      const fade = Math.min(1, stn.life / Math.min(2.2, stn.maxLife || 7.5));
      const p = Iso.gridToScreen(stn.x, stn.y, 1.05 + elev);
      const rx = stn.radius * 30 * zScale;
      const ry = stn.radius * 15 * zScale;

      ctx.globalAlpha = fade * 0.56;
      ctx.fillStyle = stn.color || '#4E1224';
      ctx.beginPath();
      ctx.ellipse(p.x, p.y, rx, ry, (stn.seed || 0) * 0.4, 0, Math.PI * 2);
      ctx.fill();

      // Two small irregular satellite splatter droplets
      const a1 = (stn.seed || 1) * 1.9;
      const a2 = a1 + 2.3;
      ctx.globalAlpha = fade * 0.46;
      ctx.fillStyle = stn.subColor || '#7A1A32';
      ctx.beginPath();
      ctx.ellipse(p.x + Math.cos(a1) * rx * 0.85, p.y + Math.sin(a1) * ry * 0.85, rx * 0.36, ry * 0.36, 0, 0, Math.PI * 2);
      ctx.ellipse(p.x + Math.cos(a2) * rx * 0.72, p.y + Math.sin(a2) * ry * 0.72, rx * 0.28, ry * 0.28, 0, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  function drawDyingZombie(ctx, dz, zScale) {
    if (!window.ZS_SILHOUETTE_MODE && ZS.MiniatureBg && ZS.MiniatureBg.tryDrawDyingZombie &&
        ZS.MiniatureBg.tryDrawDyingZombie(ctx, dz, zScale)) {
      return;
    }
    const Iso = ZS.Iso;
    const t = Math.max(0, Math.min(1, dz.timer / (dz.duration || 0.32)));
    const ease = t * t;
    const sc = dz.scale || 1.0;
    const alpha = Math.max(0, 1 - Math.max(0, (t - 0.58) / 0.42));
    const shadowP = Iso.gridToScreen(dz.x, dz.y, 1);
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.fillStyle = 'rgba(8, 10, 16, 0.38)';
    ctx.beginPath();
    ctx.ellipse(shadowP.x, shadowP.y, (9 + ease * 5) * sc * zScale, (4.8 + ease * 2.2) * sc * zScale, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawMuzzleFlashes(ctx, flashes, zScale, viewW, viewH) {
    if (!flashes || flashes.length === 0) return;
    const Iso = ZS.Iso;
    const vp = viewW != null ? { w: viewW, h: viewH } : Iso.getViewport();
    const pad = Math.max(40, 56 * zScale);
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    for (let i = 0; i < flashes.length; i++) {
      const mf = flashes[i];
      const origin = Iso.gridToScreen(mf.x, mf.y, mf.z);
      if (origin.x < -pad || origin.x > vp.w + pad || origin.y < -pad || origin.y > vp.h + pad) continue;
      const alpha = Math.max(0, Math.min(1, mf.life / (mf.maxLife || 0.055)));
      const sc = (mf.scale || 1.0) * zScale;

      if (mf.kind === 'emp') {
        ctx.globalAlpha = alpha * 0.9;
        ctx.fillStyle = mf.color || '#5EF2FF';
        ctx.beginPath();
        ctx.arc(origin.x, origin.y, 9.5 * sc, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = '#FFFFFF';
        ctx.beginPath();
        ctx.arc(origin.x, origin.y, 4.5 * sc, 0, Math.PI * 2);
        ctx.fill();
        continue;
      }

      const tip = Iso.gridToScreen(
        mf.x + Math.cos(mf.angle) * 0.34 * (mf.scale || 1.0),
        mf.y + Math.sin(mf.angle) * 0.34 * (mf.scale || 1.0),
        mf.z
      );
      const dx = tip.x - origin.x;
      const dy = tip.y - origin.y;
      const len = Math.hypot(dx, dy) || 1;
      const nx = -dy / len;
      const ny = dx / len;
      const wing = 4.6 * sc;

      // Outer warm muzzle flame cone
      ctx.globalAlpha = alpha * 0.92;
      ctx.fillStyle = mf.color || '#FFE484';
      ctx.beginPath();
      ctx.moveTo(origin.x + nx * wing, origin.y + ny * wing);
      ctx.lineTo(tip.x, tip.y);
      ctx.lineTo(origin.x - nx * wing, origin.y - ny * wing);
      ctx.closePath();
      ctx.fill();

      // Hot white core spark at barrel tip
      ctx.globalAlpha = alpha;
      ctx.fillStyle = '#FFFFFF';
      ctx.beginPath();
      ctx.arc(origin.x + dx * 0.22, origin.y + dy * 0.22, 3.4 * sc, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  function drawParticles(ctx, particles, zScale, viewW, viewH) {
    if (!particles || particles.length === 0) return;
    const Iso = ZS.Iso;
    const vp = viewW != null ? { w: viewW, h: viewH } : Iso.getViewport();
    const pad = Math.max(36, 48 * zScale);
    const getElev = (gx, gy) => (ZS.Game && ZS.Game.getTerrainElevationAt ? ZS.Game.getTerrainElevationAt(gx, gy) : 0);
    const prevElev = Iso.getElevationOffset ? Iso.getElevationOffset() : 0;
    ctx.save();
    try {
      for (let i = 0; i < particles.length; i++) {
        const pt = particles[i];
        const elev = getElev(pt.x, pt.y);
        if (Iso.setElevationOffset) Iso.setElevationOffset(elev);
        const sc = Iso.projectTo(pt.x, pt.y, pt.z, _rkTmp);
        if (sc.x < -pad || sc.x > vp.w + pad || sc.y < -pad || sc.y > vp.h + pad) continue;
        const alpha = Math.max(0, pt.life / (pt.maxLife || 0.5));
        if (pt.kind === 'cube') {
          ctx.globalAlpha = Math.min(1, alpha * 1.25);
          const w = pt.w || 0.10;
          Iso.drawVoxelBox(ctx, pt.x - w * 0.5, pt.y - w * 0.5, pt.z, w, w, pt.h || 3.0, {
            base: pt.color || '#94A3B8',
            stroke: 'rgba(27, 36, 48, 0.38)'
          });
          continue;
        }
        if (pt.kind === 'dust') {
          const grow = 1 + (1 - alpha) * 0.65;
          ctx.globalAlpha = alpha * 0.52;
          ctx.fillStyle = pt.color || '#DDD2BE';
          ctx.beginPath();
          ctx.arc(sc.x, sc.y, pt.size * grow * zScale, 0, Math.PI * 2);
          ctx.fill();
        } else {
          ctx.globalAlpha = alpha;
          ctx.fillStyle = pt.color;
          ctx.beginPath();
          ctx.arc(sc.x, sc.y, pt.size * zScale, 0, Math.PI * 2);
          ctx.fill();
        }
      }
    } finally {
      ctx.restore();
      if (Iso.setElevationOffset) Iso.setElevationOffset(prevElev);
    }
  }

  Object.assign(R, {
    getQuantizedZombieParams,
    getQuantizedZombiePoseMetrics,
    getZombiePoseMetrics,
    getZombieEyePositions,
    drawZombieEyePinpoints,
    isZombieEyesOccluded,
    drawZombie,
    drawProjectiles,
    drawGroundStains,
    drawDyingZombie,
    drawMuzzleFlashes,
    drawParticles
  });
})();
