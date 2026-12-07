window.ZS = window.ZS || {};

(function () {
  const R = ZS._Renderer;

  function isWallConnectableCell(structGrid, tx, ty) {
    const s = structGrid && structGrid[ty] && structGrid[ty][tx];
    if (!s || s.hp <= 0) return false;
    const def = ZS.DATA.ITEMS[s.id];
    return !!(def && (def.subType === 'wall' || def.subType === 'gate'));
  }

  function getTerrainStepElev(terrainGrid, tx, ty) {
    const t = terrainGrid && terrainGrid[ty] && terrainGrid[ty][tx];
    if (!t) return 0;
    if (t.kind === 'plateau') return 10;
    if (t.kind === 'ramp') return 5;
    return 0;
  }

  function shouldWallConnectNeighbor(structGrid, terrainGrid, tx, ty, nx, ny) {
    const tGrid = terrainGrid !== undefined ? terrainGrid : (ZS.Game && ZS.Game.state && ZS.Game.state.terrainGrid);
    const N = (ZS.DATA && ZS.DATA.GRID_SIZE) || (structGrid && structGrid.length) || 26;
    if (nx < 0 || ny < 0 || nx >= N || ny >= N) return false;
    const nbT = tGrid && tGrid[ny] && tGrid[ny][nx];
    if (nbT && nbT.kind === 'rock') return true;
    if (tGrid) {
      const myT = tGrid[ty] && tGrid[ty][tx];
      const myElev = getTerrainStepElev(tGrid, tx, ty);
      const nbElev = getTerrainStepElev(tGrid, nx, ny);
      if (myElev !== nbElev) {
        const dx = nx - tx;
        const dy = ny - ty;
        if (nbT && nbT.kind === 'ramp' && nbT.rampDir) {
          if ((dx === nbT.rampDir.dx && dy === nbT.rampDir.dy) || (dx === -nbT.rampDir.dx && dy === -nbT.rampDir.dy)) {
            return false;
          }
        }
        if (myT && myT.kind === 'ramp' && myT.rampDir) {
          if ((dx === myT.rampDir.dx && dy === myT.rampDir.dy) || (dx === -myT.rampDir.dx && dy === -myT.rampDir.dy)) {
            return false;
          }
        }
        return true;
      }
    }
    return isWallConnectableCell(structGrid, nx, ny);
  }

  function getWallConnectMask(structGrid, tx, ty, terrainGrid) {
    if (!structGrid) return 0;
    return (
      (shouldWallConnectNeighbor(structGrid, terrainGrid, tx, ty, tx, ty - 1) ? 1 : 0) |
      (shouldWallConnectNeighbor(structGrid, terrainGrid, tx, ty, tx + 1, ty) ? 2 : 0) |
      (shouldWallConnectNeighbor(structGrid, terrainGrid, tx, ty, tx, ty + 1) ? 4 : 0) |
      (shouldWallConnectNeighbor(structGrid, terrainGrid, tx, ty, tx - 1, ty) ? 8 : 0)
    );
  }

  function getMountedVisualTopZ(unitId) {
    switch (unitId) {
      case 'rifle_bunker': return 23.0;
      case 'shotgun_post': return 15.0;
      case 'vulcan_turret': return 14.0;
      case 'led_floodlight': return 17.0;
      default: return 15.0;
    }
  }

  function drawHitFlashOverlay(ctx, tx, ty, zCenter, rx, ry, flash, zScale) {
    if (!(flash > 0.05)) return;
    const p = ZS.Iso.gridToScreen(tx + 0.5, ty + 0.5, zCenter);
    ctx.save();
    ctx.fillStyle = `rgba(255, 255, 255, ${Math.min(0.65, flash * 0.7).toFixed(2)})`;
    ctx.beginPath();
    ctx.ellipse(p.x, p.y, rx * zScale, ry * zScale, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function applyDropSquashTransform(ctx, tx, ty, zPivot, dropPx, scaleX, scaleY) {
    const pivot = ZS.Iso.gridToScreen(tx + 0.5, ty + 0.5, zPivot);
    ctx.save();
    ctx.translate(pivot.x, pivot.y + dropPx);
    ctx.scale(scaleX, scaleY);
    ctx.translate(-pivot.x, -pivot.y);
  }

  function drawMountedUnit(ctx, unit, tx, ty, baseZ, state, powered, timeSec, zScale) {
    if (!unit) return;
    const Iso = ZS.Iso;
    const isSil = !!window.ZS_SILHOUETTE_MODE;

    let hasMountAnim = false;
    const prevEmissives = R.emissiveList;
    if (unit.buildAnimTimer && unit.buildAnimTimer > 0) {
      const progress = 1 - Math.max(0, Math.min(1, unit.buildAnimTimer / 0.34));
      let scaleX = 1;
      let scaleY = 1;
      let dropY = 0;
      if (progress < 0.28) {
        const u = progress / 0.28;
        dropY = -(1 - u * u) * 16 * zScale;
        scaleX = 0.92 + 0.08 * u;
        scaleY = 1.10 - 0.10 * u;
      } else {
        const u = (progress - 0.28) / 0.72;
        const squash = Math.sin(u * Math.PI * 2.1) * Math.exp(-u * 3.8);
        scaleX = 1 + squash * 0.18;
        scaleY = 1 - squash * 0.22;
      }
      applyDropSquashTransform(ctx, tx, ty, baseZ, dropY, scaleX, scaleY);
      hasMountAnim = true;
      R.emissiveList = null;
    }

    try {
      const drew =
        !isSil &&
        ZS.MiniatureBg &&
        ZS.MiniatureBg.tryDrawMountedUnit &&
        ZS.MiniatureBg.tryDrawMountedUnit(ctx, unit, tx, ty, baseZ, state, powered, zScale);
      if (!drew) {
        Iso.drawTilePoly(ctx, tx + 0.24, ty + 0.24, baseZ + 2, 'rgba(72, 82, 92, 0.6)', 'rgba(180, 194, 208, 0.4)', 1.0);
      }
      drawHitFlashOverlay(ctx, tx, ty, baseZ + 6, 11, 7.5, unit.hitFlash || 0, zScale);
    } finally {
      if (hasMountAnim) {
        ctx.restore();
        R.emissiveList = prevEmissives;
      }
    }

    if (unit.upgradeAnimTimer > 0) {
      const p = 1 - Math.max(0, Math.min(1, unit.upgradeAnimTimer / 0.6));
      const scanZ = baseZ + p * getMountedVisualTopZ(unit.id);
      ctx.save();
      ctx.globalAlpha *= (1 - p) * 0.85;
      Iso.drawTilePoly(ctx, tx + 0.20, ty + 0.20, scanZ, 'rgba(255,255,255,0.22)', '#FFFFFF', 1.8 * zScale);
      ctx.restore();
    }
  }

  function drawStructure(ctx, st, tx, ty, state, powered, timeSec, zScale) {
    if (!st) return;
    const Iso = ZS.Iso;
    const id = st.id;
    const lv = st.level || 1;
    const isSil = !!window.ZS_SILHOUETTE_MODE;

    let hasBuildTransform = false;
    const prevEmissives = R.emissiveList;
    if (st.buildAnimTimer && st.buildAnimTimer > 0) {
      const progress = 1 - Math.max(0, Math.min(1, st.buildAnimTimer / 0.34));
      let scaleX = 1;
      let scaleY = 1;
      let dropY = 0;
      if (progress < 0.28) {
        const u = progress / 0.28;
        dropY = -(1 - u * u) * 20 * zScale;
        scaleX = 0.91 + 0.09 * u;
        scaleY = 1.12 - 0.12 * u;
      } else {
        const u = (progress - 0.28) / 0.72;
        const squash = Math.sin(u * Math.PI * 2.1) * Math.exp(-u * 3.8);
        scaleX = 1 + squash * 0.22;
        scaleY = 1 - squash * 0.26;
      }
      applyDropSquashTransform(ctx, tx, ty, 1, dropY, scaleX, scaleY);
      hasBuildTransform = true;
      R.emissiveList = null;
    } else if (st.fallAnimTimer && st.fallAnimTimer > 0) {
      const dur = st.fallAnimDuration || 0.28;
      const p = 1 - Math.max(0, Math.min(1, st.fallAnimTimer / dur));
      let scaleX = 1;
      let scaleY = 1;
      let dropY = 0;
      if (p < 0.78) {
        const u = p / 0.78;
        dropY = -(1 - u * u) * (st.fallStartZ || 15.2) * zScale;
        scaleX = 0.96 + 0.04 * u;
        scaleY = 1.04 - 0.04 * u;
      } else {
        const u = (p - 0.78) / 0.22;
        const k = 1 - u;
        scaleX = 1 + 0.08 * k;
        scaleY = 1 - 0.06 * k;
      }
      applyDropSquashTransform(ctx, tx, ty, 1, dropY, scaleX, scaleY);
      hasBuildTransform = true;
      R.emissiveList = null;
    }

    try {
      const wallMask =
        id === 'barricade_wall' || id === 'tactical_gate'
          ? (st.previewMask != null ? st.previewMask : getWallConnectMask(state.structGrid, tx, ty))
          : 0;
      const drew =
        !isSil &&
        ZS.MiniatureBg &&
        ZS.MiniatureBg.tryDrawStructure &&
        ZS.MiniatureBg.tryDrawStructure(ctx, st, tx, ty, state, powered, zScale, wallMask, timeSec);
      if (!drew) {
        Iso.drawTilePoly(ctx, tx + 0.12, ty + 0.12, 2, 'rgba(72, 82, 92, 0.55)', 'rgba(180, 194, 208, 0.35)', 1.0);
      }
      const topZ = R.getStructVisualTopZ ? R.getStructVisualTopZ(id, lv) : 16;
      drawHitFlashOverlay(ctx, tx, ty, topZ * 0.45, 16, 11, st.hitFlash || 0, zScale);

      if (id === 'barricade_wall' && lv >= 2 && st.mounted) {
        const mBaseZ = lv >= 3 ? 25.4 : 15.2;
        drawMountedUnit(ctx, st.mounted, tx, ty, mBaseZ, state, powered, timeSec, zScale);
      }
    } finally {
      if (hasBuildTransform) {
        ctx.restore();
        R.emissiveList = prevEmissives;
      }
    }

    if (id !== 'command_hq' && st.upgradeAnimTimer > 0) {
      const p = 1 - Math.max(0, Math.min(1, st.upgradeAnimTimer / 0.6));
      const scanZ = 1 + p * (R.getStructVisualTopZ ? R.getStructVisualTopZ(id, lv) : 16);
      ctx.save();
      ctx.globalAlpha *= (1 - p) * 0.85;
      Iso.drawTilePoly(ctx, tx + 0.08, ty + 0.08, scanZ, 'rgba(255,255,255,0.22)', '#FFFFFF', 2.0 * zScale);
      ctx.restore();
    }
  }

  Object.assign(R, {
    isWallConnectableCell,
    getWallConnectMask,
    getMountedVisualTopZ,
    drawMountedUnit,
    drawStructure
  });
})();
