window.ZS = window.ZS || {};

(function () {
  const G = ZS._Game;
  const { DATA, N, PROD_SAVE_KEY, DEV_SAVE_KEY, SETTINGS_KEY, state } = G;

  // ================= 5-BRANCH RP TECH TREE =================
  function getTechLevel(id) {
    return (state.researchedTechs && state.researchedTechs[id]) || 0;
  }

  function getTechCost(id) {
    const def = DATA.TECH_TREE && DATA.TECH_TREE[id];
    if (!def) return null;
    const curLv = getTechLevel(id);
    const maxLv = def.maxLv || 1;
    if (curLv >= maxLv) return null;
    return (def.costRp || 0) + curLv * (def.costStep || 0);
  }

  function getHqUnlockWave(hqLevel) {
    const lv = Math.max(1, Math.round(Number(hqLevel) || 1));
    const levels = DATA.HQ_LEVELS || [];
    for (let i = 0; i < levels.length; i++) {
      if (levels[i] && levels[i].level === lv) {
        return levels[i].reqWave || ([1, 10, 20, 35, 50][lv - 1] || 50);
      }
    }
    return [1, 10, 20, 35, 50][lv - 1] || 50;
  }

  function getTechGateInfo(reqTechId) {
    const tDef = reqTechId && DATA.TECH_TREE ? DATA.TECH_TREE[reqTechId] : null;
    const reqTechName = tDef ? tDef.name : reqTechId;
    const reqHqLevel = Math.max(1, Number((tDef && tDef.reqHqLevel) || (tDef && tDef.branch === 'bunker_eng' ? 2 : 1)) || 1);
    const reqWave = getHqUnlockWave(reqHqLevel);
    const lockedByHq = (state.hqLevel || 1) < reqHqLevel;
    return {
      reqTechId,
      reqTechName,
      reqHqLevel,
      reqWave,
      lockedByHq
    };
  }

  function canResearchTech(id) {
    if (state.phase === 'gameover') {
      return { ok: false, reason: '작전 실패 상태에서는 연구를 진행할 수 없습니다.' };
    }
    const def = DATA.TECH_TREE && DATA.TECH_TREE[id];
    if (!def) {
      return { ok: false, reason: '존재하지 않는 연구 항목입니다.' };
    }
    const curLv = getTechLevel(id);
    const maxLv = def.maxLv || 1;
    if (curLv >= maxLv) {
      return { ok: false, isMax: true, reason: '이미 최고 연구 단계에 도달했습니다.' };
    }
    const gate = getTechGateInfo(id);
    if (gate.lockedByHq) {
      const extraHint = gate.reqHqLevel === 2 && def.branch === 'bunker_eng' ? ' · 지하 B1 개방' : '';
      return {
        ok: false,
        lockedByHq: true,
        reqHqLevel: gate.reqHqLevel,
        reqWave: gate.reqWave,
        reason: `지휘 본부 Lv.${gate.reqHqLevel} (Wave ${gate.reqWave}+${extraHint}) 증축 후 연구할 수 있습니다.`
      };
    }
    const reqs = Array.isArray(def.req) ? def.req : [];
    const missing = [];
    for (let i = 0; i < reqs.length; i++) {
      if (getTechLevel(reqs[i]) <= 0) {
        missing.push(reqs[i]);
      }
    }
    if (missing.length > 0) {
      const missingNames = missing.map((rid) => (DATA.TECH_TREE[rid] ? DATA.TECH_TREE[rid].name : rid));
      return {
        ok: false,
        missingReq: true,
        missingReqIds: missing,
        reason: `선행 연구 완료 필요: ${missingNames.join(', ')}`
      };
    }
    const costRp = getTechCost(id);
    if ((state.rp || 0) < costRp) {
      return {
        ok: false,
        shortRp: true,
        costRp,
        reason: `연구포인트(RP)가 부족합니다. (필요: ${costRp} RP)`
      };
    }
    return { ok: true, costRp, nextLv: curLv + 1 };
  }

  function researchTech(id) {
    const check = canResearchTech(id);
    if (!check.ok) {
      ZS.Audio.playError();
      G.banner('연구 진행 불가', check.reason, 'warn');
      return false;
    }
    const def = DATA.TECH_TREE[id];
    state.rp -= check.costRp;
    if (!state.researchedTechs) state.researchedTechs = {};
    state.researchedTechs[id] = check.nextLv;

    if (G.invalidateStatsCache) G.invalidateStatsCache();
    recalculateBaseStats(true);

    if (ZS.Audio.playUpgrade) ZS.Audio.playUpgrade();
    else ZS.Audio.playBuild();

    const lvSuffix = (def.maxLv || 1) > 1 ? ` Lv.${check.nextLv}` : '';
    G.banner(`연구 완료: ${def.name}${lvSuffix}`, def.desc, 'good');
    G.saveGame();
    G.notifyUi();
    return true;
  }

  function getItemRequiredTech(itemId) {
    const id = itemId === 'shelter_pod' ? 'field_tent' : itemId;
    switch (id) {
      case 'sniper_tower': return 'inf_sniper';
      case 'vulcan_turret': return 'tur_vulcan';
      case 'missile_pod': return 'tur_missile';
      case 'supply_workshop': return 'inf_workshop';
      case 'led_floodlight': return 'inf_flood_1';
      case 'repair_bay': return 'inf_repair_1';
      case 'urban_planter':
      case 'lounge_set':
        return 'inf_amenities';
      case 'solar_array':
      case 'wind_turbine':
      case 'battery_bank':
        return 'pwr_set_1';
      default: {
        const def = DATA.ITEMS && DATA.ITEMS[id];
        return (def && def.reqTech) || null;
      }
    }
  }

  function getUpgradeRequiredTech(defOrId, targetLv) {
    const def = typeof defOrId === 'string' ? DATA.ITEMS[defOrId] : defOrId;
    if (!def || !targetLv || targetLv <= 1) return null;
    const tierMap = getTierMap(def);
    if (tierMap) {
      const tier = tierMap[targetLv];
      if (tier && tier.reqTech !== undefined) return tier.reqTech;
    }
    if (def.id === 'barricade_wall' || def.id === 'tactical_gate' || def.id === 'razor_pad') {
      if (targetLv === 2) return 'def_t1';
      if (targetLv >= 3) return 'def_t2';
    }
    if (def.id === 'rifle_bunker') {
      if (targetLv === 2) return 'inf_bunker_2';
      if (targetLv >= 3) return 'inf_bunker_3';
    }
    if (def.id === 'shotgun_post') {
      if (targetLv === 2) return 'inf_shotgun_2';
      if (targetLv >= 3) return 'inf_shotgun_3';
    }
    if (def.id === 'sniper_tower') {
      if (targetLv === 2) return 'inf_sniper_2';
      if (targetLv >= 3) return 'inf_sniper_3';
    }
    if (def.id === 'vulcan_turret') {
      if (targetLv === 2) return 'tur_vulcan_2';
      if (targetLv >= 3) return 'tur_vulcan_3';
    }
    if (def.id === 'missile_pod') {
      if (targetLv === 2) return 'tur_missile_2';
      if (targetLv >= 3) return 'tur_missile_3';
    }
    return null;
  }

  function getTierMap(defOrId) {
    const id = typeof defOrId === 'string' ? defOrId : defOrId && defOrId.id;
    if (!id || !DATA.TIER_MAPS) return null;
    return DATA.TIER_MAPS[id] || null;
  }

  function isTierEvolutionDef(defOrId) {
    return !!getTierMap(defOrId);
  }

  function getStructMaxTier(defOrId) {
    const map = getTierMap(defOrId);
    if (!map) return 3;
    const keys = Object.keys(map);
    return keys.length > 0 ? keys.length : 3;
  }

  function isUpgradeableDef(def) {
    if (!def || def.layer !== 'struct') return false;
    if (isTierEvolutionDef(def)) return true;
    return def.category === 'attack' || def.category === 'defense' || def.category === 'power' || def.category === 'infra';
  }

  const TIER_UPCOST_OVERRIDES = {
    barricade_wall: {
      2: { wood: 4, scrap: 10 },
      3: { wood: 4, scrap: 24, coin: 10 }
    },
    tactical_gate: {
      2: { wood: 4, scrap: 18, coin: 8 },
      3: { wood: 6, scrap: 36, coin: 24 }
    }
  };

  function normalizeCozyGroup(grp) {
    if (!grp) return grp;
    if (/^repair_t\d+$/.test(grp)) return 'decor_repair';
    if (/^solar_t\d+$/.test(grp)) return 'infra_solar';
    if (/^wind_t\d+$/.test(grp)) return 'infra_wind';
    if (/^battery_t\d+$/.test(grp)) return 'infra_battery';
    if (/^housing_t\d+$/.test(grp)) return 'infra_housing';
    return grp;
  }

  function getUpgradeCost(def, fromLevel) {
    if (!isUpgradeableDef(def)) return null;
    const nextLv = (fromLevel || 1) + 1;
    const overrideMap = TIER_UPCOST_OVERRIDES[def.id];
    if (overrideMap && overrideMap[nextLv]) {
      return { ...overrideMap[nextLv] };
    }
    const tierMap = getTierMap(def);
    if (tierMap) {
      const nextTier = tierMap[nextLv];
      return nextTier && nextTier.upCost ? { ...nextTier.upCost } : null;
    }
    const base = def.cost || {};
    if (fromLevel === 1) {
      return {
        wood: Math.max(4, Math.round((base.wood || 8) * 0.45)),
        scrap: Math.max(16, Math.round((base.scrap || 12) * 1.35)),
        coin: (base.coin || 0) + 14
      };
    }
    if (fromLevel === 2) {
      return {
        wood: Math.max(6, Math.round((base.wood || 10) * 0.55)),
        scrap: Math.max(30, Math.round((base.scrap || 14) * 2.25)),
        coin: Math.round((base.coin || 0) * 1.6) + 34
      };
    }
    return null;
  }

  function scaleCostObj(cost, mult) {
    if (!cost) return null;
    const out = {};
    const m = mult != null ? mult : 1.0;
    if (cost.wood) out.wood = m === 1.0 ? cost.wood : Math.max(1, Math.round(cost.wood * m));
    if (cost.scrap) out.scrap = m === 1.0 ? cost.scrap : Math.max(1, Math.round(cost.scrap * m));
    if (cost.coin) out.coin = m === 1.0 ? cost.coin : Math.max(1, Math.round(cost.coin * m));
    return out;
  }

  function getEffectiveHqUpgradeCost(targetLevel) {
    const lv = targetLevel || ((state.hqLevel || 1) + 1);
    const info = G.getHqLevelInfo(lv);
    if (!info || !info.cost) return null;
    const div = G.getDivisionDef ? G.getDivisionDef() : null;
    const mult = (div && div.hqCostMult) || 1.0;
    return scaleCostObj(info.cost, mult);
  }

  function getEffectiveBuildCost(rawItemId) {
    const itemId = rawItemId === 'shelter_pod' ? 'field_tent' : rawItemId;
    const def = DATA.ITEMS[itemId];
    if (!def || !def.cost) return {};
    const div = G.getDivisionDef ? G.getDivisionDef() : null;
    const mult = (def.subType === 'turret' && div && div.turretCostMult) ? div.turretCostMult : 1.0;
    return scaleCostObj(def.cost, mult) || {};
  }

  function getEffectiveUpgradeCost(defOrId, fromLevel) {
    const def = typeof defOrId === 'string' ? DATA.ITEMS[defOrId] : defOrId;
    const baseCost = getUpgradeCost(def, fromLevel);
    if (!baseCost) return null;
    const div = G.getDivisionDef ? G.getDivisionDef() : null;
    const mult = (def && def.subType === 'turret' && div && div.turretCostMult) ? div.turretCostMult : 1.0;
    return scaleCostObj(baseCost, mult);
  }

  function getStructureDisplayName(st) {
    if (!st) return '';
    if (st.id === 'command_hq') return DATA.HQ_STATS.name;
    const def = DATA.ITEMS[st.id];
    const tierMap = getTierMap(st.id);
    if (tierMap) {
      const maxLv = getStructMaxTier(st.id);
      const tier = tierMap[Math.max(1, Math.min(maxLv, st.level || 1))];
      if (tier && tier.name) return tier.name;
    }
    if (def && def.levelNames) {
      const lv = Math.max(1, Math.min(3, st.level || 1));
      if (def.levelNames[lv]) return def.levelNames[lv];
    }
    return def ? def.name : st.id;
  }

  function getStructLevelProfile(def, level) {
    const isTierEvo = isTierEvolutionDef(def);
    const maxTier = isTierEvo ? getStructMaxTier(def.id) : 3;
    const lv = Math.max(1, Math.min(maxTier, level || 1));
    let hpScale = 1.0;
    let exactMaxHp = null;
    let levelName = (def.levelNames && def.levelNames[lv]) || def.name;
    let dmgScale = 1.0;
    let rateScale = 1.0;
    let rangeAdd = 0;
    let minRange = def.minRange || 0;
    let critAdd = 0;
    let powerIdle = def.powerIdle || 0;
    let powerShot = def.powerShot || 0;
    let powerCap = def.powerCap || 0;
    let dayCharge = def.dayCharge || 0;
    let nightGen = def.nightGen || 0;
    let popCap = def.popCap || 0;
    let popUse = 0;
    let prodSlots = def.prodSlots || 0;
    let researchSlots = def.researchSlots || 0;
    let dawnFood = def.dawnFood || 0;
    let dawnAmmo = def.dawnAmmo || 0;
    let ammoCap = def.ammoCap || 0;
    let ammoShot = def.ammoShot || 0;
    let rocketShot = def.rocketShot || 0;
    let cozy = def.cozy || 0;
    let cozyGroup = normalizeCozyGroup(def.cozyGroup || null);
    let lightRadius = def.lightRadius || 0;
    let lightColor = def.lightColor || null;
    let beamHalfAngle = def.beamHalfAngle || 0;
    let auraRadius = def.aura ? def.aura.radius || 0 : 0;
    let regenPerSec = def.aura ? def.aura.regenPerSec || 0 : 0;
    let rangeMultAura = def.aura ? def.aura.rangeMult || 0 : 0;
    let critChanceAura = def.aura ? def.aura.critChance || 0 : 0;
    let trapDps = def.trapDps || 0;
    let trapWear = 3.2;
    let slowFactor = def.slowFactor || 1.0;
    let gateSlowRadius = def.gateSlowRadius || 0;
    let gateSlowFactor = def.gateSlowFactor || 1.0;
    let vulnMult = 1.0;
    let thornsRatio = def.thornsRatio || 0;
    let thornsMin = 4;
    let allowWallMount = false;
    let mountBaseZ = 0;
    let pellets = def.pellets || 1;
    let knockback = 0;
    let pierceCount = 1;
    let burstSecondMult = 0;
    let splashRadius = def.splashRadius || 0;
    let salvoCount = def.salvoCount || 1;
    let salvoScatter = def.salvoScatter || 0;
    let chainCount = def.chainCount || 3;
    let slowDuration = def.slowDuration || 1.5;

    const tierMap = getTierMap(def);
    if (tierMap && tierMap[lv]) {
      const tier = tierMap[lv];
      exactMaxHp = tier.maxHp;
      levelName = tier.name || def.name;
      if (tier.powerIdle !== undefined) powerIdle = tier.powerIdle;
      if (tier.powerCap !== undefined) powerCap = tier.powerCap;
      if (tier.dayCharge !== undefined) dayCharge = tier.dayCharge;
      if (tier.nightGen !== undefined) nightGen = tier.nightGen;
      if (tier.popCap !== undefined) popCap = tier.popCap;
      if (tier.prodSlots !== undefined) prodSlots = tier.prodSlots;
      if (tier.researchSlots !== undefined) researchSlots = tier.researchSlots;
      if (tier.dawnFood !== undefined) dawnFood = tier.dawnFood;
      if (tier.dawnAmmo !== undefined) dawnAmmo = tier.dawnAmmo;
      if (tier.ammoCap !== undefined) ammoCap = tier.ammoCap;
      if (tier.cozy !== undefined) cozy = tier.cozy;
      if (tier.cozyGroup !== undefined) cozyGroup = normalizeCozyGroup(tier.cozyGroup);
      if (tier.lightRadius !== undefined) lightRadius = tier.lightRadius;
      if (tier.lightColor !== undefined) lightColor = tier.lightColor;
      if (tier.beamHalfAngle !== undefined) beamHalfAngle = tier.beamHalfAngle;
      if (tier.auraRadius !== undefined) auraRadius = tier.auraRadius;
      if (tier.regenPerSec !== undefined) regenPerSec = tier.regenPerSec;
      if (tier.rangeMult !== undefined) rangeMultAura = tier.rangeMult;
      if (tier.critChance !== undefined) critChanceAura = tier.critChance;
      if (tier.trapDps !== undefined) trapDps = tier.trapDps;
      if (tier.trapWear !== undefined) trapWear = tier.trapWear;
      if (tier.slowFactor !== undefined) slowFactor = tier.slowFactor;
      if (tier.gateSlowRadius !== undefined) gateSlowRadius = tier.gateSlowRadius;
      if (tier.gateSlowFactor !== undefined) gateSlowFactor = tier.gateSlowFactor;
      if (tier.vulnMult !== undefined) vulnMult = tier.vulnMult;
      if (tier.thornsRatio !== undefined) thornsRatio = tier.thornsRatio;
      if (tier.thornsMin !== undefined) thornsMin = tier.thornsMin;
      if (tier.allowWallMount !== undefined) allowWallMount = !!tier.allowWallMount;
      if (tier.mountBaseZ !== undefined) mountBaseZ = tier.mountBaseZ;
    } else if (def.subType === 'wall') {
      if (lv === 2) hpScale = 1.45;
      else if (lv === 3) {
        hpScale = 2.00;
        thornsRatio = 0.35;
        thornsMin = 8;
      }
    } else if (def.subType === 'gate') {
      if (lv === 1) {
        gateSlowFactor = def.gateSlowFactor || 0.75;
      } else if (lv === 2) {
        hpScale = 1.45;
        gateSlowFactor = def.gateSlowFactor || 0.75;
      } else if (lv === 3) {
        hpScale = 2.05;
        gateSlowFactor = 0.60;
        thornsRatio = 0.35;
        thornsMin = 8;
      }
    } else if (def.id === 'razor_pad') {
      if (lv === 2) {
        hpScale = 1.40;
        trapDps = 17;
        trapWear = 2.4;
      } else if (lv === 3) {
        hpScale = 1.90;
        trapDps = 26;
        trapWear = 2.4;
        slowFactor = 0.40;
        vulnMult = 1.15;
      }
    } else if (def.subType === 'manned') {
      if (lv === 2) {
        dmgScale = 1.24;
        rateScale = 1.08;
        hpScale = 1.25;
      } else if (lv === 3) {
        dmgScale = 1.52;
        rateScale = 1.20;
        hpScale = 1.65;
        if (def.id === 'rifle_bunker') {
          burstSecondMult = 0.40;
        } else if (def.id === 'shotgun_post') {
          pellets = 6;
          knockback = 0.20;
        } else if (def.id === 'sniper_tower') {
          rangeAdd = 1.0;
          pierceCount = 2;
        }
      }
    } else if (def.id === 'missile_pod') {
      if (lv === 1) {
        salvoCount = 2;
        salvoScatter = 0.25;
        powerShot = 1.7;
        splashRadius = 1.20;
      } else if (lv === 2) {
        dmgScale = 34 / 30;
        rateScale = 1.0;
        hpScale = 1.25;
        powerIdle = +(powerIdle * 1.15).toFixed(2);
        powerShot = 2.2;
        salvoCount = 3;
        salvoScatter = 0.50;
        splashRadius = 1.20;
      } else if (lv === 3) {
        dmgScale = 38 / 30;
        rateScale = 1.0;
        hpScale = 1.55;
        powerIdle = +(powerIdle * 1.30).toFixed(2);
        powerShot = 2.8;
        salvoCount = 6;
        salvoScatter = 0.80;
        splashRadius = 1.20;
      }
    } else if (def.subType === 'turret') {
      if (lv === 2) {
        dmgScale = 1.38;
        rateScale = 1.15;
        hpScale = 1.25;
        powerIdle = +(powerIdle * 1.15).toFixed(2);
      } else if (lv === 3) {
        dmgScale = 1.90;
        rateScale = 1.32;
        hpScale = 1.55;
        powerIdle = +(powerIdle * 1.30).toFixed(2);
        if (def.id === 'vulcan_turret') {
          powerShot = 0.16;
          ammoShot = 0.09;
          critAdd = 0.15;
        }
      }
    } else if (def.id === 'solar_array' || def.id === 'wind_turbine') {
      if (lv === 2) {
        hpScale = 1.25;
        dayCharge = Math.round(dayCharge * 1.4);
        powerCap = Math.round(powerCap * 1.4);
      } else if (lv === 3) {
        hpScale = 1.55;
        dayCharge = Math.round(dayCharge * 1.9);
        powerCap = Math.round(powerCap * 1.9);
      }
    } else if (def.id === 'battery_bank') {
      if (lv === 2) {
        hpScale = 1.25;
        powerCap = 135;
        dayCharge = 10;
      } else if (lv === 3) {
        hpScale = 1.55;
        powerCap = 250;
        dayCharge = 18;
      }
    } else if (def.id === 'field_tent') {
      if (lv === 2) {
        hpScale = 1.25;
        popCap = 2;
        cozy = 8;
      } else if (lv === 3) {
        hpScale = 1.55;
        popCap = 3;
        cozy = 12;
      }
    } else if (def.id === 'shelter_pod') {
      if (lv === 2) {
        hpScale = 1.25;
        popCap = 3;
        cozy = 18;
      } else if (lv === 3) {
        hpScale = 1.55;
        popCap = 4;
        cozy = 26;
      }
    }

    const div = G.getDivisionDef ? G.getDivisionDef() : null;
    let rawBaseMaxHp = exactMaxHp !== null ? exactMaxHp : Math.round((def.maxHp || 100) * hpScale);
    if (
      div &&
      div.fortHpMult &&
      (def.id === 'barricade_wall' || def.id === 'tactical_gate' || def.id === 'razor_pad')
    ) {
      rawBaseMaxHp = Math.round(rawBaseMaxHp * div.fortHpMult);
    }
    if (div && div.trapDpsMult && def.id === 'razor_pad' && trapDps > 0) {
      trapDps = +(trapDps * div.trapDpsMult).toFixed(2);
    }
    if (div && div.fieldTentPopCapMult && def.id === 'field_tent' && popCap > 0) {
      popCap = Math.max(1, Math.round(popCap * div.fieldTentPopCapMult));
    }

    return {
      level: lv,
      levelName,
      baseMaxHp: rawBaseMaxHp,
      dmgScale,
      rateScale,
      rangeAdd,
      minRange,
      critAdd,
      powerIdle,
      powerShot,
      powerCap,
      dayCharge,
      nightGen,
      popCap,
      popUse,
      prodSlots,
      researchSlots,
      dawnFood,
      dawnAmmo,
      ammoCap,
      ammoShot,
      rocketShot,
      cozy,
      cozyGroup,
      lightRadius,
      lightColor,
      beamHalfAngle,
      auraRadius,
      regenPerSec,
      rangeMult: rangeMultAura,
      critChance: critChanceAura,
      trapDps,
      trapWear,
      slowFactor,
      gateSlowRadius,
      gateSlowFactor,
      vulnMult,
      thornsRatio,
      thornsMin,
      allowWallMount,
      mountBaseZ,
      pellets,
      knockback,
      pierceCount,
      burstSecondMult,
      splashRadius,
      salvoCount,
      salvoScatter,
      chainCount,
      slowDuration,
      perkLabel: !isTierEvo && lv >= 3 && DATA.LV3_PERK_LABELS ? DATA.LV3_PERK_LABELS[def.id] || null : null
    };
  }

  function getTerrainPowerStats(defId, prof, tx, ty) {
    let powerCap = (prof && prof.powerCap) || 0;
    let dayCharge = (prof && prof.dayCharge) || 0;
    let nightGen = (prof && prof.nightGen) || 0;
    const terrain = G.getTerrainAt ? G.getTerrainAt(tx, ty) : null;
    const onWind = !!(terrain && terrain.kind === 'wind');
    const windTier = onWind ? (terrain.tier || 1) : 0;
    const wzCfg = DATA.WIND_ZONE || {};
    const windMult = onWind
      ? (terrain.windMult || (windTier === 2 ? (wzCfg.coreMult || 1.70) : (wzCfg.outerMult || 1.40)))
      : 1.0;
    if (onWind && defId === 'wind_turbine') {
      dayCharge = +(dayCharge * windMult).toFixed(2);
      nightGen = +(nightGen * windMult).toFixed(3);
    }
    const div = G.getDivisionDef ? G.getDivisionDef() : null;
    if (div && div.solarBatteryMult && (defId === 'solar_array' || defId === 'battery_bank' || defId === 'b1_ess_rack')) {
      powerCap = Math.round(powerCap * div.solarBatteryMult);
      dayCharge = +(dayCharge * div.solarBatteryMult).toFixed(2);
    }
    return {
      powerCap,
      dayCharge,
      nightGen,
      onWind,
      windTier,
      windMult
    };
  }

  function recalculateBaseStats(silentTierUp) {
    state.undergroundUnlocked = (state.hqLevel || 1) >= 2;
    if (!state.undergroundUnlocked && state.activeLayer === 'underground') {
      if (G.exitUnderground) G.exitUnderground();
      else state.activeLayer = 'surface';
    }
    // Aggregate active Underground B1 gadgets first so Armory wall HP applies to surface walls/gates
    const ugEff = G.recomputeUndergroundEffects ? G.recomputeUndergroundEffects() : null;
    const armoryWallHpMult = 1 + ((ugEff && ugEff.armoryWallHpAdd) || 0);

    const hqInfo = G.getHqLevelInfo(state.hqLevel);
    const hqAura = hqInfo && hqInfo.globalAura ? hqInfo.globalAura : null;
    const hqStructHpMult = (hqAura && hqAura.structHpMult) || 1.0;
    const defRepeatLv = getTechLevel('def_repeat');
    const infraRepeatLv = getTechLevel('infra_repeat');
    const infraPowerMult = 1 + 0.10 * infraRepeatLv;
    const div = G.getDivisionDef ? G.getDivisionDef() : null;
    const prevTierLevel = state.cozyTier ? state.cozyTier.level : 1;
    let powerCap = hqInfo.basePowerCap;
    let dayCharge = hqInfo.baseDayCharge;
    let nightGen = 0;
    let nightIdleDrain = 0;
    let popCap = hqInfo.basePopCap + ((div && div.basePopCapBonus) || 0) + (state.debugBonusPopCap || 0);
    let popUsed = 0;
    let combatCap = hqInfo.combatSlots || 0;
    let researchCap = hqInfo.researchSlots || 2;
    let prodCap = hqInfo.prodSlots || 2;
    let workshopDawnFood = 0;
    let workshopDawnAmmo = 0;
    let workshopAmmoCap = 0;
    let floorRaw = 0;
    let synergyScore = 0;
    const structGroups = {};
    const groupCounts = {};
    const uniqueGroups = new Set();

    const hqStruct = state.structGrid[DATA.HQ_POS.y] && state.structGrid[DATA.HQ_POS.y][DATA.HQ_POS.x];
    if (hqStruct && hqStruct.id === 'command_hq') {
      hqStruct.level = state.hqLevel || 1;
      const hqMaxCrew = G.getStructMaxCrew ? G.getStructMaxCrew(hqStruct) : (hqInfo.combatSlots || 0);
      hqStruct.crew = Math.max(0, Math.min(hqMaxCrew, Math.floor(Number(hqStruct.crew) || 0)));
      popUsed += hqStruct.crew;
      if (hqStruct.maxHp !== hqInfo.maxHp) {
        const ratio = hqStruct.maxHp > 0 ? hqStruct.hp / hqStruct.maxHp : 1;
        hqStruct.maxHp = hqInfo.maxHp;
        hqStruct.hp = Math.min(hqInfo.maxHp, Math.max(1, Math.round(hqInfo.maxHp * ratio)));
      }
    }

    for (let y = 0; y < N; y++) {
      for (let x = 0; x < N; x++) {
        const fid = state.floorGrid[y][x];
        const fDef = fid ? DATA.ITEMS[fid] : null;
        if (fDef && fDef.cozy) {
          floorRaw += fDef.cozy;
          if (fDef.cozyGroup) uniqueGroups.add(fDef.cozyGroup);
        }

        const accumulateStructStats = (targetSt) => {
          if (!targetSt || targetSt.id === 'command_hq') return;
          const def = DATA.ITEMS[targetSt.id];
          if (!def) return;

          // Update maxHp & infra stats with upgrade level/tier + floor bonus + HQ aura + def_repeat + B1 armory
          const prof = getStructLevelProfile(def, targetSt.level || 1);
          const isFort = def.subType === 'wall' || def.subType === 'gate' || def.subType === 'trap';
          const isArmoryFort = def.subType === 'wall' || def.subType === 'gate';
          const defHpTechMult = isFort && defRepeatLv > 0 ? (1 + 0.15 * defRepeatLv) : 1.0;
          const hpMult = (1 + (fDef && fDef.hpMultBonus ? fDef.hpMultBonus : 0)) * hqStructHpMult * defHpTechMult * (isArmoryFort ? armoryWallHpMult : 1.0);
          const targetMax = Math.round(prof.baseMaxHp * hpMult);
          if (targetSt.maxHp !== targetMax) {
            const ratio = targetSt.maxHp > 0 ? targetSt.hp / targetSt.maxHp : 1;
            targetSt.maxHp = targetMax;
            targetSt.hp = Math.min(targetMax, Math.max(1, Math.round(targetMax * ratio)));
          }

          const pStats = getTerrainPowerStats(targetSt.id, prof, x, y);
          if (pStats.powerCap) powerCap += pStats.powerCap;
          if (pStats.dayCharge) dayCharge += pStats.dayCharge;
          if (pStats.nightGen) nightGen += pStats.nightGen;
          if (def.requiresPower && prof.powerIdle) nightIdleDrain += prof.powerIdle;
          if (prof.popCap) popCap += prof.popCap;
          if (prof.prodSlots) prodCap += prof.prodSlots;
          if (prof.researchSlots) researchCap += prof.researchSlots;
          if (prof.dawnFood) workshopDawnFood += prof.dawnFood;
          if (prof.dawnAmmo) workshopDawnAmmo += prof.dawnAmmo;
          if (prof.ammoCap) workshopAmmoCap += prof.ammoCap;
          if (def.subType === 'manned') {
            const maxC = G.getStructMaxCrew ? G.getStructMaxCrew(targetSt) : 1;
            targetSt.crew = Math.max(0, Math.min(maxC, Math.floor(Number(targetSt.crew) || 0)));
            combatCap += maxC;
            popUsed += targetSt.crew;
          }

          if (prof.cozy) {
            const grp = normalizeCozyGroup(prof.cozyGroup || def.cozyGroup || def.id);
            if (!structGroups[grp]) structGroups[grp] = [];
            structGroups[grp].push(prof.cozy);
            groupCounts[grp] = (groupCounts[grp] || 0) + 1;

            // Lounge tile +3 decor synergy is separate from the 60-point floor cap
            if (fDef && fDef.cozyTileBonus && def.category === 'decor') {
              synergyScore += fDef.cozyTileBonus;
            }
            if (grp) uniqueGroups.add(grp);
          }
        };

        const st = state.structGrid[y][x];
        if (!st || st.id === 'command_hq') continue;
        accumulateStructStats(st);
        if (st.mounted) {
          accumulateStructStats(st.mounted);
        }
      }
    }

    // Apply B1 Underground aggregate already computed before the surface loop
    if (ugEff) {
      powerCap += ugEff.powerCap || 0;
      dayCharge += ugEff.dayCharge || 0;
      nightGen += ugEff.nightGen || 0;
      nightIdleDrain += ugEff.nightIdleDrain || 0;
      popCap += ugEff.popCap || 0;
      researchCap += ugEff.researchSlots || 0;
      prodCap += ugEff.prodSlots || 0;
      synergyScore += ugEff.cozySynergy || 0;
      const entries = ugEff.cozyEntries || [];
      for (let i = 0; i < entries.length; i++) {
        const ce = entries[i];
        const grp = normalizeCozyGroup(ce.grp);
        if (!structGroups[grp]) structGroups[grp] = [];
        structGroups[grp].push(ce.score);
        groupCounts[grp] = (groupCounts[grp] || 0) + 1;
        if (grp) uniqueGroups.add(grp);
      }
    }

    const baseCaps = DATA.BASE_SUPPLY_CAPS || { food: 160, ammo: 140, rocket: 40 };
    state.foodCap = (baseCaps.food || 160) + (hqInfo.foodCapAdd || 0) + ((ugEff && ugEff.foodCap) || 0);
    state.ammoCap = (baseCaps.ammo || 140) + (hqInfo.ammoCapAdd || 0) + workshopAmmoCap + ((ugEff && ugEff.ammoCap) || 0);
    state.rocketCap = (baseCaps.rocket || 40) + (hqInfo.rocketCapAdd || 0) + ((ugEff && ugEff.rocketCap) || 0);
    state.food = Math.min(state.foodCap, Math.max(0, Number(state.food) || 0));
    state.ammo = Math.min(state.ammoCap, Math.max(0, Number(state.ammo) || 0));
    state.rocket = Math.min(state.rocketCap, Math.max(0, Number(state.rocket) || 0));
    state.surfaceDawnFood = workshopDawnFood;
    state.surfaceDawnAmmo = workshopDawnAmmo;

    const floorCap = DATA.COZY_FLOOR_CAP || 60;
    const floorScore = Math.min(floorCap, floorRaw);

    // Same cozyGroup structures: first 3 at 100%, 4th+ at Math.round(score * 0.5) (sorted descending)
    let structScore = 0;
    const grpKeys = Object.keys(structGroups);
    for (let i = 0; i < grpKeys.length; i++) {
      const scores = structGroups[grpKeys[i]].sort((a, b) => b - a);
      for (let k = 0; k < scores.length; k++) {
        structScore += k < 3 ? scores[k] : Math.round(scores[k] * 0.5);
      }
    }

    const diversityBonus = uniqueGroups.size * 5;
    const totalCozy = floorScore + structScore + synergyScore + diversityBonus;

    let rawTierIdx = 0;
    for (let i = 0; i < DATA.COZY_TIERS.length; i++) {
      if (totalCozy >= DATA.COZY_TIERS[i].min) {
        rawTierIdx = i;
      }
    }
    const rules = DATA.SUPPLY_RULES || {};
    state.rawCozyTier = DATA.COZY_TIERS[rawTierIdx];
    const effTierIdx = state.starving
      ? Math.max(0, rawTierIdx - (rules.starveCozyTierPenalty || 2))
      : rawTierIdx;
    const tier = DATA.COZY_TIERS[effTierIdx];

    state.powerCap = Math.round(powerCap * infraPowerMult);
    state.dayCharge = +(dayCharge * infraPowerMult).toFixed(2);
    state.nightGen = +nightGen.toFixed(3);
    state.nightIdleDrain = nightIdleDrain;
    state.popCap = popCap;
    state.popUsed = popUsed;
    state.jobCaps = { combat: combatCap, research: researchCap, prod: prodCap };
    if (!state.jobs || typeof state.jobs !== 'object') {
      state.jobs = { combat: popUsed, research: 0, prod: 0 };
    } else {
      state.jobs.combat = popUsed;
    }
    if (G.normalizeJobs) G.normalizeJobs();

    const prodWorkers = Math.max(0, Math.floor((state.jobs && state.jobs.prod) || 0));
    const starveOutMult = state.starving ? (1 - (rules.starveOutputPenalty || 0.35)) : 1.0;
    const pRates = DATA.PROD_RATES || { foodPerWorker: 1.5, ammoPerWorker: 2.0, rocketPerWorker: 0 };
    state.supplyDaily = {
      foodIn: +((hqInfo.baseFoodRation || 0) + workshopDawnFood + prodWorkers * ((pRates.foodPerWorker || 1.5) + ((ugEff && ugEff.prodFoodAdd) || 0)) + ((ugEff && ugEff.dawnFood) || 0)).toFixed(1),
      foodOut: Math.max(0, (state.agents || 0) * (rules.foodPerAgent || 1)),
      ammoIn: +(((hqInfo.baseAmmoSupply || 0) + workshopDawnAmmo + prodWorkers * ((pRates.ammoPerWorker || 2.0) + ((ugEff && ugEff.prodAmmoAdd) || 0)) + ((ugEff && ugEff.dawnAmmo) || 0)) * starveOutMult).toFixed(1),
      rocketIn: +(((hqInfo.baseRocketSupply || 0) + prodWorkers * ((pRates.rocketPerWorker || 0) + ((ugEff && ugEff.prodRocketAdd) || 0)) + ((ugEff && ugEff.dawnRocket) || 0)) * starveOutMult).toFixed(1)
    };
    state.cozyFloorRaw = floorRaw;
    state.cozyFloorScore = floorScore;
    state.cozyStructScore = structScore;
    state.cozySynergyScore = synergyScore;
    state.cozyGroupCounts = groupCounts;
    state.cozyScore = totalCozy;
    state.cozyDiversityBonus = diversityBonus;
    state.cozyTier = tier;
    if (G.invalidateStatsCache) G.invalidateStatsCache();

    if (!silentTierUp && tier.level > prevTierLevel) {
      state.cozyTierUpTimer = 0.8;
      state.cozyPulseSeq = (state.cozyPulseSeq || 0) + 1;
      state.flares.push({
        x: DATA.HQ_POS.x + 0.5,
        y: DATA.HQ_POS.y + 0.5,
        radius: 3.0,
        life: 0.8
      });
      G.banner(`안락함 Lv.${tier.level} — ${tier.title}`, `요원 화력 +${Math.round(tier.agentDmg * 100)}% · 숙련도 +${Math.round((tier.xpBonus || 0) * 100)}% · 무료수리 ${Math.round(tier.freeRepair * 100)}%`, 'good');
    }
  }

  function getPlacementCozyPreview(itemId, tx, ty) {
    const resolvedId = itemId === 'shelter_pod' ? 'field_tent' : itemId;
    const def = DATA.ITEMS[resolvedId];
    if (!def) return null;

    let spawnLv = 1;
    if (itemId === 'shelter_pod' || (resolvedId === 'field_tent' && (state.freeVouchers.shelter_pod || 0) > 0)) {
      spawnLv = 3;
    }
    const prof = def.layer === 'floor' ? null : getStructLevelProfile(def, spawnLv);
    const cozyVal = def.layer === 'floor' ? (def.cozy || 0) : (prof ? prof.cozy : (def.cozy || 0));
    if (!cozyVal) return null;

    if (def.layer === 'floor') {
      const cap = DATA.COZY_FLOOR_CAP || 60;
      const curRaw = state.cozyFloorRaw || 0;
      let prevFloorCozy = 0;
      if (tx !== undefined && ty !== undefined && tx >= 0 && ty >= 0 && tx < N && ty < N) {
        const oldFid = state.floorGrid[ty] && state.floorGrid[ty][tx];
        const oldDef = oldFid ? DATA.ITEMS[oldFid] : null;
        if (oldDef && oldDef.cozy) prevFloorCozy = oldDef.cozy;
      }
      const nextRaw = curRaw - prevFloorCozy + cozyVal;
      const effectiveGain = Math.max(0, Math.min(cap, nextRaw) - Math.min(cap, curRaw));
      return {
        base: cozyVal,
        gain: effectiveGain,
        isDiminished: false,
        isFloorCapped: curRaw >= cap || effectiveGain === 0
      };
    }

    const grp = normalizeCozyGroup((prof && prof.cozyGroup) || def.cozyGroup || def.id);
    const existingCount = (state.cozyGroupCounts && state.cozyGroupCounts[grp]) || 0;
    const isDiminished = existingCount >= 3;
    let gain = isDiminished ? Math.round(cozyVal * 0.5) : cozyVal;
    if (def.domain === 'underground') {
      if (resolvedId === 'b1_locker' && def.adjacentBedSynergy && tx !== undefined && ty !== undefined && state.underground) {
        const ug = state.underground;
        const b1N = DATA.B1_SIZE || 23;
        const dirs = [[1, 0], [-1, 0], [0, 1], [0, -1]];
        for (let k = 0; k < dirs.length; k++) {
          const nx = tx + dirs[k][0];
          const ny = ty + dirs[k][1];
          if (nx < 1 || ny < 1 || nx >= b1N - 1 || ny >= b1N - 1) continue;
          const ng = ug.b1StructGrid && ug.b1StructGrid[ny] && ug.b1StructGrid[ny][nx];
          const nc = ug.grid && ug.grid[ny] && ug.grid[ny][nx];
          if (ng && ng.id === 'b1_bunk_bed' && nc && nc.roomId != null && ug.rooms[nc.roomId] && ug.rooms[nc.roomId].connected) {
            gain += Math.round(def.adjacentBedSynergy * (isDiminished ? 0.5 : 1.0));
            break;
          }
        }
      }
    } else if (tx !== undefined && ty !== undefined && tx >= 0 && ty >= 0 && tx < N && ty < N) {
      const fid = state.floorGrid[ty] && state.floorGrid[ty][tx];
      const fDef = fid ? DATA.ITEMS[fid] : null;
      if (fDef && fDef.cozyTileBonus && def.category === 'decor') {
        gain += fDef.cozyTileBonus;
      }
    }
    return {
      base: cozyVal,
      gain,
      isDiminished,
      isFloorCapped: false
    };
  }

  function computeStructureEffectiveStatsUncached(st, tx, ty, overrideLevel, isMounted) {
    if (!st) return { damage: 0, fireRate: 0, range: 0, critChance: 0, lightRadius: 0, auraStacks: {} };
    const def = DATA.ITEMS[st.id];
    if (!def) return { damage: 0, fireRate: 0, range: 0, critChance: 0, lightRadius: 0, auraStacks: {} };

    const onWall = isMounted !== undefined
      ? !!isMounted
      : !!(state.structGrid[ty] && state.structGrid[ty][tx] && state.structGrid[ty][tx].mounted === st);
    const lv = overrideLevel !== undefined ? overrideLevel : (st.level || 1);
    const prof = getStructLevelProfile(def, lv);
    const rank = G.isCombatVeterancyDef(def) ? (st.rank || G.computeRankFromXp(st.xp || 0)) : 0;
    const rankInfo = G.getVeterancyRankInfo(rank);

    let dmgMult = 1.0 + rankInfo.dmgBonus;
    let rateMult = 1.0 + state.cozyTier.fireRate + rankInfo.rateBonus;
    let rangeMult = 1.0;
    let critChance = 0.04 + prof.critAdd + rankInfo.critAdd;

    let crew = 0;
    let maxCrew = 0;
    let crewRateMult = 1.0;
    let isInactive = false;
    if (def.subType === 'manned') {
      maxCrew = G.getStructMaxCrew ? G.getStructMaxCrew(st) : 1;
      crew = Math.max(0, Math.min(maxCrew, Math.floor(Number(st.crew) || 0)));
      crewRateMult = G.getStructCrewRateMult ? G.getStructCrewRateMult(st) : 1.0;
      isInactive = crew <= 0;
      dmgMult += state.cozyTier.agentDmg + (state.b1ArmoryDmgAdd || 0);
      if (state.starving) {
        const starvePenalty = (DATA.SUPPLY_RULES && DATA.SUPPLY_RULES.starveMannedDmgPenalty) || 0.25;
        dmgMult *= Math.max(0.2, 1 - starvePenalty);
      }
      rateMult += (state.b1MannedFireRateMult || 0);
      if (crew > 0) rateMult *= crewRateMult;
    } else if ((def.id === 'vulcan_turret' || def.id === 'missile_pod') && state.b1ArmoryDmgAdd) {
      dmgMult += state.b1ArmoryDmgAdd;
    }

    if (state.phase === 'night' && state.nightConsumables && state.nightConsumables.overpressureAmmo) {
      if (def.subType === 'manned' || def.subType === 'turret') {
        dmgMult += 0.20;
      }
    }

    const fid = state.floorGrid[ty] && state.floorGrid[ty][tx];
    const fDef = fid ? DATA.ITEMS[fid] : null;
    if (fDef && fDef.rateTileBonus) {
      rateMult += fDef.rateTileBonus;
    }

    const powered = !state.isNight || !state.blackoutActive;
    const div = G.getDivisionDef ? G.getDivisionDef() : null;
    const arcOverdrive = G.isArcOverdriveActive ? G.isArcOverdriveActive() : false;
    const auraCounts = {};
    const terrain = G.getTerrainAt ? G.getTerrainAt(tx, ty) : null;
    const onPlateau = !!(terrain && terrain.kind === 'plateau');
    const pBonus = DATA.PLATEAU_BONUS || {};

    // Scan aura providers (ground structures and wall-mounted units) with same-ID stacking cap: 1st 100%, 2nd 50%, 3rd+ 0%
    const applyAuraFrom = (provider, providerMounted, px, py, dist) => {
      if (!provider || provider.id === 'command_hq') return;
      const oDef = DATA.ITEMS[provider.id];
      if (!oDef || !oDef.aura) return;
      if (oDef.requiresPower && (!powered || (provider.empStunTimer || 0) > 0)) return;

      const oProf = getStructLevelProfile(oDef, provider.level || 1);
      const baseAuraR = oProf.auraRadius || oDef.aura.radius || 0;
      const pTerrain = G.getTerrainAt ? G.getTerrainAt(px, py) : null;
      const pOnPlateau = !!(pTerrain && pTerrain.kind === 'plateau');
      let auraRadius =
        baseAuraR +
        (providerMounted && oDef.id === 'led_floodlight' ? 0.4 : 0) +
        (pOnPlateau && baseAuraR > 0 ? (pBonus.auraAdd != null ? pBonus.auraAdd : 0.5) : 0);
      if (arcOverdrive && oDef.id === 'led_floodlight' && auraRadius > 0) {
        auraRadius *= (div && div.overdriveFloodlightMult) || 1.25;
      }
      if (dist <= auraRadius + 0.05) {
        const auraRangeMult = oProf.rangeMult !== undefined ? oProf.rangeMult : oDef.aura.rangeMult;
        const auraCrit = oProf.critChance !== undefined ? oProf.critChance : oDef.aura.critChance;
        const hasCombatAura = !!(oDef.aura.mannedDmg || oDef.aura.fireRate || auraRangeMult || auraCrit);
        if (!hasCombatAura) return;
        const nextCount = (auraCounts[oDef.id] || 0) + 1;
        auraCounts[oDef.id] = nextCount;
        const stackWeight = nextCount === 1 ? 1.0 : nextCount === 2 ? 0.5 : 0.0;
        if (stackWeight <= 0) return;

        if (oDef.aura.mannedDmg && def.subType === 'manned') {
          dmgMult += oDef.aura.mannedDmg * stackWeight;
        }
        if (oDef.aura.fireRate) {
          rateMult += oDef.aura.fireRate * stackWeight;
        }
        if (auraRangeMult) {
          rangeMult += auraRangeMult * stackWeight;
        }
        if (auraCrit) {
          critChance += auraCrit * stackWeight;
        }
      }
    };

    for (let y = 0; y < N; y++) {
      for (let x = 0; x < N; x++) {
        const other = state.structGrid[y][x];
        if (!other) continue;
        const dist = Math.hypot(tx - x, ty - y);
        applyAuraFrom(other, false, x, y, dist);
        if (other.mounted) {
          applyAuraFrom(other.mounted, true, x, y, dist);
        }
      }
    }

    const isCombatUnit = def.subType === 'manned' || def.subType === 'turret';
    if (isCombatUnit && state.b1HoloCritAdd) {
      critChance += state.b1HoloCritAdd;
    }
    if (onPlateau && isCombatUnit) {
      critChance += pBonus.critAdd != null ? pBonus.critAdd : 0.08;
    }
    if (isCombatUnit && div && div.rangeMult && !(onWall && div.wallMountExemptRangePenalty)) {
      rangeMult *= div.rangeMult;
    }
    if (div && div.id === 'nightwatch' && state.blackoutActive && def.subType === 'manned') {
      rateMult *= (div.blackoutMannedFireRateMult || 1.40);
      critChance += (div.blackoutMannedCritAdd != null ? div.blackoutMannedCritAdd : 0.20);
    }
    if (arcOverdrive && def.subType === 'turret') {
      rateMult *= (div && div.overdriveTurretFireRateMult) || 1.25;
    }

    const hqInfo = G.getHqLevelInfo ? G.getHqLevelInfo(state.hqLevel) : null;
    const hqAura = hqInfo && hqInfo.globalAura ? hqInfo.globalAura : null;
    if (hqAura && isCombatUnit) {
      if (hqAura.dmgMult && hqAura.dmgMult !== 1) {
        dmgMult *= hqAura.dmgMult;
      }
      if (hqAura.fireRateMult && hqAura.fireRateMult !== 1) {
        rateMult *= hqAura.fireRateMult;
      }
    }

    const infRepeatLv = getTechLevel('inf_repeat');
    if (def.subType === 'manned' && infRepeatLv > 0) {
      dmgMult *= 1 + 0.12 * infRepeatLv;
      critChance += 0.03 * infRepeatLv;
    }

    const turRepeatLv = getTechLevel('tur_repeat');
    let effPowerShot = prof.powerShot;
    if (def.subType === 'turret') {
      if (turRepeatLv > 0) {
        dmgMult *= 1 + 0.12 * turRepeatLv;
        if (effPowerShot > 0) {
          effPowerShot = +(effPowerShot * Math.max(0.4, 1 - 0.06 * turRepeatLv)).toFixed(3);
        }
      }
      if (effPowerShot > 0 && div && div.turretPowerShotMult) {
        effPowerShot = +(effPowerShot * div.turretPowerShotMult).toFixed(3);
      }
    }

    const baseDmg = (def.damage || 0) * prof.dmgScale;
    const baseRate = (def.fireRate || 0) * prof.rateScale;
    const mountRangeBonus = onWall && def.range ? 0.5 : 0;
    const plateauRangeBonus = onPlateau && isCombatUnit && def.range ? (pBonus.rangeAdd != null ? pBonus.rangeAdd : 1.0) : 0;
    const elevRangeCap = pBonus.mountCap != null ? pBonus.mountCap : 1.25;
    const combinedElevRangeBonus =
      mountRangeBonus > 0 && plateauRangeBonus > 0
        ? Math.min(elevRangeCap, mountRangeBonus + plateauRangeBonus)
        : mountRangeBonus + plateauRangeBonus;
    const baseRange = (def.range || 0) + prof.rangeAdd + rankInfo.rangeAdd + combinedElevRangeBonus;

    const baseLightR = prof.lightRadius !== undefined ? prof.lightRadius : (def.lightRadius || 0);
    let lightRadius =
      baseLightR > 0
        ? baseLightR +
          (onWall && def.id === 'led_floodlight' ? 0.8 : 0) +
          (onPlateau ? (def.id === 'led_floodlight' ? 1.2 : (pBonus.lightAdd != null ? pBonus.lightAdd : 1.0)) : 0)
        : 0;
    const lightColor = prof.lightColor || def.lightColor || null;
    const beamHalfAngle = prof.beamHalfAngle || def.beamHalfAngle || 0;
    const baseSelfAuraR = def.aura ? (prof.auraRadius || def.aura.radius || 0) : 0;
    let auraRadius =
      baseSelfAuraR > 0
        ? baseSelfAuraR +
          (onWall && def.id === 'led_floodlight' ? 0.4 : 0) +
          (onPlateau ? (pBonus.auraAdd != null ? pBonus.auraAdd : 0.5) : 0)
        : 0;
    if (arcOverdrive && def.id === 'led_floodlight') {
      const flMult = (div && div.overdriveFloodlightMult) || 1.25;
      if (lightRadius > 0) lightRadius = +(lightRadius * flMult).toFixed(3);
      if (auraRadius > 0) auraRadius = +(auraRadius * flMult).toFixed(3);
    }

    const supplyMult = (div && div.supplyCostMult) || 1.0;
    const rawAmmoShot = prof.ammoShot !== undefined ? prof.ammoShot : (def.ammoShot || 0);
    const rawRocketShot = prof.rocketShot !== undefined ? prof.rocketShot : (def.rocketShot || 0);

    return {
      level: lv,
      rank,
      rankInfo,
      isMounted: onWall,
      onPlateau,
      elevRangeBonus: combinedElevRangeBonus,
      damage: baseDmg * dmgMult,
      fireRate: baseRate * rateMult,
      range: baseRange * rangeMult,
      minRange: prof.minRange || def.minRange || 0,
      lightRadius,
      lightColor,
      beamHalfAngle,
      auraRadius,
      gateSlowRadius: prof.gateSlowRadius,
      critChance: Math.min(0.85, critChance),
      powerIdle: prof.powerIdle,
      powerShot: effPowerShot,
      ammoShot: rawAmmoShot > 0 ? +(rawAmmoShot * supplyMult).toFixed(4) : 0,
      rocketShot: rawRocketShot > 0 ? +(rawRocketShot * supplyMult).toFixed(4) : 0,
      pellets: prof.pellets,
      knockback: prof.knockback,
      pierceCount: prof.pierceCount,
      burstSecondMult: prof.burstSecondMult,
      splashRadius: prof.splashRadius,
      salvoCount: prof.salvoCount || def.salvoCount || 1,
      salvoScatter: prof.salvoScatter != null ? prof.salvoScatter : (def.salvoScatter || 0),
      chainCount: prof.chainCount,
      slowDuration: prof.slowDuration,
      perkLabel: prof.perkLabel,
      crew,
      maxCrew,
      crewRateMult,
      isInactive,
      prof,
      auraStacks: auraCounts
    };
  }

  function getStructureEffectiveStats(st, tx, ty, overrideLevel, isMounted) {
    if (!st) return { damage: 0, fireRate: 0, range: 0, critChance: 0, lightRadius: 0, auraStacks: {} };
    const def = DATA.ITEMS[st.id];
    if (!def) return { damage: 0, fireRate: 0, range: 0, critChance: 0, lightRadius: 0, auraStacks: {} };

    const canCache = overrideLevel === undefined && tx >= 0 && ty >= 0 && tx < N && ty < N;
    if (!canCache) {
      return computeStructureEffectiveStatsUncached(st, tx, ty, overrideLevel, isMounted);
    }

    const onWall = isMounted !== undefined
      ? !!isMounted
      : !!(state.structGrid[ty] && state.structGrid[ty][tx] && state.structGrid[ty][tx].mounted === st);
    const lv = st.level || 1;
    const rank = G.isCombatVeterancyDef(def) ? (st.rank || G.computeRankFromXp(st.xp || 0)) : 0;
    const curCrew = def.subType === 'manned' ? Math.max(0, Math.floor(Number(st.crew) || 0)) : 0;
    const curEpoch = state.statsEpoch || 0;
    const cacheKey = onWall ? '_effCacheMounted' : '_effCache';
    const cached = st[cacheKey];

    if (
      cached &&
      cached.epoch === curEpoch &&
      cached.tx === tx &&
      cached.ty === ty &&
      cached.lv === lv &&
      cached.rank === rank &&
      cached.crew === curCrew &&
      cached.id === st.id
    ) {
      return cached.val;
    }

    const val = computeStructureEffectiveStatsUncached(st, tx, ty, undefined, onWall);
    const entry = { epoch: curEpoch, tx, ty, lv, rank, crew: curCrew, id: st.id, val };
    if (Object.prototype.hasOwnProperty.call(st, cacheKey)) {
      st[cacheKey] = entry;
    } else {
      Object.defineProperty(st, cacheKey, {
        value: entry,
        writable: true,
        enumerable: false,
        configurable: true
      });
    }
    return val;
  }

  function canAffordCost(cost) {
    if (!cost) return true;
    if (cost.wood && state.wood < cost.wood) return false;
    if (cost.scrap && state.scrap < cost.scrap) return false;
    if (cost.coin && state.coin < cost.coin) return false;
    return true;
  }

  function payCost(cost) {
    if (!cost) return;
    if (cost.wood) state.wood -= cost.wood;
    if (cost.scrap) state.scrap -= cost.scrap;
    if (cost.coin) state.coin -= cost.coin;
  }

  function canUpgradeHq() {
    if (state.phase !== 'day') {
      return { ok: false, reason: '정비 페이즈(낮)에만 지휘 본부를 증축할 수 있습니다.' };
    }
    const maxLv = (DATA.HQ_LEVELS && DATA.HQ_LEVELS.length) || 5;
    if (state.hqLevel >= maxLv) {
      return { ok: false, isMax: true, reason: `이미 최고 지휘 본부 등급(Lv.${maxLv})에 도달했습니다.` };
    }
    const nextInfo = G.getHqLevelInfo(state.hqLevel + 1);
    const effCost = getEffectiveHqUpgradeCost(nextInfo.level);
    const reqWave = nextInfo.reqWave || 1;
    if ((state.wave || 1) < reqWave) {
      return {
        ok: false,
        lockedByWave: true,
        reqWave,
        reason: `WAVE ${reqWave} 도달 시 증축할 수 있습니다. (현재 WAVE ${state.wave})`,
        nextInfo,
        cost: effCost
      };
    }
    if (!canAffordCost(effCost)) {
      const c = effCost || {};
      return {
        ok: false,
        reason: `증축 자원이 부족합니다. (필요: 목재 ${c.wood || 0} · 고철 ${c.scrap || 0} · 코인 ${c.coin || 0})`,
        nextInfo,
        cost: effCost
      };
    }
    return { ok: true, nextInfo, cost: effCost };
  }

  function upgradeHq() {
    const check = canUpgradeHq();
    if (!check.ok) {
      ZS.Audio.playError();
      G.banner('지휘 본부 증축 불가', check.reason, 'warn');
      return false;
    }

    const prevInfo = G.getHqLevelInfo(state.hqLevel);
    const nextInfo = check.nextInfo;
    payCost(check.cost || getEffectiveHqUpgradeCost(nextInfo.level));

    state.hqLevel = nextInfo.level;
    const hq = state.structGrid[DATA.HQ_POS.y] && state.structGrid[DATA.HQ_POS.y][DATA.HQ_POS.x];
    const hpGain = Math.max(0, nextInfo.maxHp - prevInfo.maxHp);
    if (hq && hq.id === 'command_hq') {
      hq.level = nextInfo.level;
      hq.maxHp = nextInfo.maxHp;
      hq.hp = Math.min(nextInfo.maxHp, hq.hp + hpGain);
      hq.upgradeAnimTimer = 1.2;
    }

    if (nextInfo.level >= 2 || nextInfo.unlocksUnderground) {
      state.undergroundUnlocked = true;
    }
    if (nextInfo.level === 2 && nextInfo.bonusDigAp) {
      const apCap = Math.max(24, state.digApCap || 0);
      state.digApCap = apCap;
      state.digAp = Math.min(apCap, (state.digAp || 0) + nextInfo.bonusDigAp);
    }

    const prevCap = state.powerCap;
    recalculateBaseStats();
    if (G.autoAssignIdleAgents) G.autoAssignIdleAgents();

    // Immediately grant the new HQ generator/battery delta
    const capDelta = Math.max(0, state.powerCap - prevCap);
    if (capDelta > 0) {
      state.power = Math.min(state.powerCap, state.power + capDelta);
    }

    const hx = DATA.HQ_POS.x + 0.5;
    const hy = DATA.HQ_POS.y + 0.5;
    G.spawnBurstParticles(hx, hy, 6, '#C8B898', 16);
    G.spawnBurstParticles(hx, hy, 18, DATA.PALETTE.baseLight, 10);
    G.addFloatingText(hx, hy, nextInfo.maxZ + 6, `Lv.${nextInfo.level}`, DATA.PALETTE.levelPip, 14, DATA.PALETTE.outlineDark);

    if (ZS.Audio.playUpgrade) ZS.Audio.playUpgrade();
    else ZS.Audio.playBuild();

    const wpnLabel = nextInfo.weapon ? `무장 [${nextInfo.weapon.name}] 개방` : '';
    const auraParts = [];
    if (nextInfo.globalAura) {
      if (nextInfo.globalAura.structHpMult && nextInfo.globalAura.structHpMult > 1) {
        auraParts.push(`시설 HP +${Math.round((nextInfo.globalAura.structHpMult - 1) * 100)}%`);
      }
      if (nextInfo.globalAura.dmgMult && nextInfo.globalAura.dmgMult > 1) {
        auraParts.push(`화력 +${Math.round((nextInfo.globalAura.dmgMult - 1) * 100)}%`);
      }
      if (nextInfo.globalAura.fireRateMult && nextInfo.globalAura.fireRateMult > 1) {
        auraParts.push(`연사 +${Math.round((nextInfo.globalAura.fireRateMult - 1) * 100)}%`);
      }
    }
    const auraLabel = auraParts.length > 0 ? `전역 오라(${auraParts.join(' · ')})` : '';
    const b1Label = nextInfo.unlocksUnderground ? '지하 쉘터(B1) 개방 및 초기 굴착력 +16 AP 지급!' : '';
    const crewTipLabel = nextInfo.level === 2 ? '옥상 포대 가동을 위해 [인구 배치 P] 또는 본부 정보창에서 전투요원을 배치하세요!' : '';
    const subParts = [wpnLabel, auraLabel, b1Label, crewTipLabel].filter(Boolean).join(' · ');

    G.banner(`지휘 본부 Lv.${nextInfo.level} — ${nextInfo.name}`, subParts || `최대 내구도 ${nextInfo.maxHp} 확장 완료`, 'good');
    G.saveGame();
    G.notifyUi();
    return true;
  }

  function isRampAllowedItem(itemId) {
    return itemId === 'barricade_wall' || itemId === 'tactical_gate';
  }

  function canPlaceItem(rawItemId, tx, ty) {
    if (state.phase !== 'day') {
      return { ok: false, reason: '정비 페이즈(낮)에만 건설할 수 있습니다.' };
    }
    const itemId = rawItemId === 'shelter_pod' ? 'field_tent' : rawItemId;
    const def = DATA.ITEMS[itemId];
    if (!def) return { ok: false, reason: '잘못된 시설입니다.' };
    if (def.domain === 'underground') {
      return { ok: false, reason: '이 설비는 지하 B1 쉘터 전용 설비입니다.' };
    }

    if (tx < 0 || ty < 0 || tx >= N || ty >= N) {
      return { ok: false, reason: '맵 범위를 벗어났습니다.' };
    }

    const isBorder = tx === 0 || ty === 0 || tx === N - 1 || ty === N - 1;
    if (def.layer === 'struct' && isBorder) {
      return { ok: false, reason: '외곽 좀비 진입 구역에는 건물을 지을 수 없습니다.' };
    }

    const terrain = G.getTerrainAt ? G.getTerrainAt(tx, ty) : null;
    if (terrain && terrain.kind === 'rock') {
      return { ok: false, reason: '자연 암석(바위) 지형에는 설치할 수 없습니다.' };
    }
    if (terrain && terrain.kind === 'ramp') {
      if (def.layer === 'floor') {
        return { ok: false, reason: '경사 언덕 지형에는 바닥재를 시공할 수 없습니다.' };
      }
      if (!isRampAllowedItem(itemId)) {
        return { ok: false, reason: '경사 언덕에는 1단계 철조망·간이 게이트만 설치할 수 있습니다.' };
      }
      if (state.structGrid[ty] && state.structGrid[ty][tx]) {
        return { ok: false, reason: '경사로 위 시설에는 추가 설치나 거치를 할 수 없습니다.' };
      }
    }

    if (def.unlockedByBoss && !state.bossDefeated) {
      return { ok: false, reason: '웨이브 5 보스 변이체를 처치하면 해금됩니다!' };
    }

    const hasPodVoucher = itemId === 'field_tent' && (state.freeVouchers.shelter_pod || 0) > 0;
    const hasVoucher = hasPodVoucher || (state.freeVouchers[itemId] || 0) > 0;
    const reqTechId = getItemRequiredTech(itemId);
    if (!hasVoucher && reqTechId && getTechLevel(reqTechId) <= 0) {
      const gate = getTechGateInfo(reqTechId);
      const reason = gate.lockedByHq
        ? `본부 Lv.${gate.reqHqLevel} (W${gate.reqWave}) 증축 및 [${gate.reqTechName}] 연구 완료 시 해금됩니다.`
        : `연구 [${gate.reqTechName}] 완료 시 해금됩니다.`;
      return {
        ok: false,
        reason,
        techLocked: true,
        lockedByHq: gate.lockedByHq,
        reqHqLevel: gate.reqHqLevel,
        reqWave: gate.reqWave,
        reqTechId,
        reqTechName: gate.reqTechName
      };
    }

    const existing = state.structGrid[ty][tx];
    let mountOnWall = false;
    let autoUnderlay = false;
    let underlayCost = null;

    if (def.layer === 'floor') {
      if (state.floorGrid[ty][tx] === itemId) {
        return { ok: false, reason: '이미 같은 바닥재가 시공되어 있습니다.' };
      }
    } else if (existing) {
      if (def.canMountOnWall) {
        if (existing.id === 'barricade_wall') {
          if ((existing.level || 1) < 2) {
            return { ok: false, reason: '먼저 철조망을 Lv.2 헤스코 방벽으로 강화하세요!' };
          }
          if (existing.mounted) {
            return { ok: false, reason: '이미 상부에 시설이 거치된 성벽입니다.' };
          }
          mountOnWall = true;
        } else if (existing.id === 'tactical_gate') {
          return { ok: false, reason: '게이트 위에는 거치할 수 없습니다' };
        } else {
          return { ok: false, reason: '이미 다른 시설이 설치된 타일입니다.' };
        }
      } else if (itemId === 'barricade_wall' && DATA.ITEMS[existing.id] && DATA.ITEMS[existing.id].canMountOnWall) {
        const wallLv2Tech = getUpgradeRequiredTech(def, 2) || 'def_t1';
        if (getTechLevel(wallLv2Tech) <= 0) {
          const gate = getTechGateInfo(wallLv2Tech);
          const reason = gate.lockedByHq
            ? `Lv.2 헤스코 방벽 하부 보강은 본부 Lv.${gate.reqHqLevel} (W${gate.reqWave}) 및 [${gate.reqTechName}] 연구 완료 후 가능합니다.`
            : `Lv.2 헤스코 방벽 하부 보강은 연구 [${gate.reqTechName}] 완료 후 가능합니다.`;
          return {
            ok: false,
            techLocked: true,
            lockedByHq: gate.lockedByHq,
            reqHqLevel: gate.reqHqLevel,
            reqWave: gate.reqWave,
            reqTechId: wallLv2Tech,
            reqTechName: gate.reqTechName,
            reason
          };
        }
        autoUnderlay = true;
        const wallBaseCost = getEffectiveBuildCost(itemId);
        const wallLv2Up = getEffectiveUpgradeCost(def, 1) || { wood: 4, scrap: 10, coin: 0 };
        underlayCost = {
          wood: (hasVoucher ? 0 : (wallBaseCost.wood || 6)) + (wallLv2Up.wood || 0),
          scrap: (hasVoucher ? 0 : (wallBaseCost.scrap || 2)) + (wallLv2Up.scrap || 0),
          coin: wallLv2Up.coin || 0
        };
      } else if (existing.id === 'barricade_wall' || existing.id === 'tactical_gate') {
        return { ok: false, reason: '성벽 위에는 초소·발칸·투광기만 거치 가능합니다.' };
      } else {
        return { ok: false, reason: '이미 다른 시설이 설치된 타일입니다.' };
      }
    }

    if (autoUnderlay) {
      if (!canAffordCost(underlayCost)) {
        return {
          ok: false,
          reason: `하부 보강 자원이 부족합니다. (필요: 목재 ${underlayCost.wood} · 고철 ${underlayCost.scrap})`,
          underlayCost
        };
      }
    } else if (!hasVoucher && !canAffordCost(getEffectiveBuildCost(itemId))) {
      return { ok: false, reason: '건설 자원이 부족합니다.' };
    }

    return { ok: true, mountOnWall, autoUnderlay, underlayCost };
  }

  function getCumulativeRefundCost(st, def) {
    if (!def) return null;
    if (st.invested) {
      return {
        wood: st.invested.wood || 0,
        scrap: st.invested.scrap || 0,
        coin: st.invested.coin || 0
      };
    }
    // Fallback reconstruction for legacy saves without st.invested
    const total = { wood: 0, scrap: 0, coin: 0 };
    if (!st.usedVoucher && def.cost) {
      const effBase = getEffectiveBuildCost(def.id);
      total.wood += effBase.wood || 0;
      total.scrap += effBase.scrap || 0;
      total.coin += effBase.coin || 0;
    }
    const lv = st.level || 1;
    for (let k = 1; k < lv; k++) {
      const up = getEffectiveUpgradeCost(def, k);
      if (up) {
        total.wood += up.wood || 0;
        total.scrap += up.scrap || 0;
        total.coin += up.coin || 0;
      }
    }
    return total;
  }

  function canUpgradeSpecificStruct(st) {
    if (!st) return { ok: false, reason: '시설이 없습니다.' };
    if (st.id === 'command_hq') {
      return canUpgradeHq();
    }
    const def = DATA.ITEMS[st.id];
    if (!isUpgradeableDef(def)) {
      return { ok: false, reason: '이 시설은 강화 대상이 아닙니다.', notUpgradeable: true };
    }
    const isTierEvo = isTierEvolutionDef(def);
    const maxLv = isTierEvo ? getStructMaxTier(def) : 3;
    const curLv = st.level || 1;
    if (curLv >= maxLv) {
      return {
        ok: false,
        reason: isTierEvo ? '이미 최종 진화 단계에 도달했습니다.' : '이미 최고 강화 단계(Lv.3)입니다.',
        isMax: true
      };
    }
    const nextLv = curLv + 1;
    const cost = getEffectiveUpgradeCost(def, curLv);
    const curProf = getStructLevelProfile(def, curLv);
    const nextProf = getStructLevelProfile(def, nextLv);
    const reqTechId = getUpgradeRequiredTech(def, nextLv);
    if (reqTechId && getTechLevel(reqTechId) <= 0) {
      const gate = getTechGateInfo(reqTechId);
      const baseReason = isTierEvo
        ? `연구 [${gate.reqTechName}] 완료 시 ${nextProf.levelName || '상위 티어'}로 업그레이드됩니다.`
        : `연구 [${gate.reqTechName}] 완료 시 Lv.${nextLv} 강화가 해금됩니다.`;
      return {
        ok: false,
        reason: gate.lockedByHq
          ? `본부 Lv.${gate.reqHqLevel} (W${gate.reqWave}) 달성 및 ${baseReason}`
          : baseReason,
        techLocked: true,
        lockedByHq: gate.lockedByHq,
        reqHqLevel: gate.reqHqLevel,
        reqWave: gate.reqWave,
        reqTechId,
        reqTechName: gate.reqTechName,
        cost
      };
    }
    if (!canAffordCost(cost)) {
      return {
        ok: false,
        reason: `강화 자원이 부족합니다. (필요: 목재 ${cost.wood || 0} · 고철 ${cost.scrap || 0} · 코인 ${cost.coin || 0})`,
        cost
      };
    }
    return { ok: true, nextLv, cost };
  }

  function applyUpgradeToStruct(st, tx, ty, check, isMounted) {
    const def = DATA.ITEMS[st.id];
    const isTierEvo = isTierEvolutionDef(def);
    const cost = check.cost;
    payCost(cost);

    const prevMax = st.maxHp;
    const prevCap = state.powerCap;
    const prevMaxCrew = G.getStructMaxCrew ? G.getStructMaxCrew(st) : 0;

    st.level = check.nextLv;
    if (!st.invested) {
      const base = st.usedVoucher ? {} : (getEffectiveBuildCost(def.id) || {});
      st.invested = {
        wood: base.wood || 0,
        scrap: base.scrap || 0,
        coin: base.coin || 0
      };
      for (let k = 1; k < check.nextLv - 1; k++) {
        const prevUp = getEffectiveUpgradeCost(def, k);
        if (prevUp) {
          st.invested.wood += prevUp.wood || 0;
          st.invested.scrap += prevUp.scrap || 0;
          st.invested.coin += prevUp.coin || 0;
        }
      }
    }
    st.invested.wood = (st.invested.wood || 0) + (cost.wood || 0);
    st.invested.scrap = (st.invested.scrap || 0) + (cost.scrap || 0);
    st.invested.coin = (st.invested.coin || 0) + (cost.coin || 0);
    st.upgradeAnimTimer = 0.6;

    recalculateBaseStats();
    const hpDelta = Math.max(0, st.maxHp - prevMax);
    st.hp = Math.min(st.maxHp, st.hp + hpDelta);

    const nextProf = getStructLevelProfile(def, st.level);
    const nextMaxCrew = G.getStructMaxCrew ? G.getStructMaxCrew(st) : 0;
    const popDelta = Math.max(0, nextMaxCrew - prevMaxCrew);
    const upgRole = popDelta > 0
      ? 'combat'
      : (nextProf && nextProf.researchSlots)
      ? 'research'
      : (nextProf && nextProf.prodSlots)
      ? 'prod'
      : null;
    if (G.autoAssignIdleAgents) G.autoAssignIdleAgents(upgRole);

    if (popDelta > 0) {
      let need = Math.min(popDelta, Math.max(0, nextMaxCrew - (st.crew || 0)));
      let drafted = false;
      while (need > 0 && state.jobs && ((state.jobs.prod || 0) + (state.jobs.research || 0)) > 0) {
        const draftRole = (state.jobs.prod || 0) >= (state.jobs.research || 0) ? 'prod' : 'research';
        state.jobs[draftRole] = Math.max(0, (state.jobs[draftRole] || 0) - 1);
        st.crew = (st.crew || 0) + 1;
        need -= 1;
        drafted = true;
      }
      if (need > 0 && st.id !== 'command_hq' && G.reconcileCombatCrew) {
        G.reconcileCombatCrew(state.popUsed || 0);
        drafted = true;
      }
      if (drafted) recalculateBaseStats(true);
    }

    if (state.powerCap > prevCap && def.subType === 'power') {
      state.power = Math.min(state.powerCap, state.power + Math.round((state.powerCap - prevCap) * 0.5));
    }

    if (ZS.Audio.playUpgrade) ZS.Audio.playUpgrade();
    else ZS.Audio.playBuild();

    const cx = tx + 0.5;
    const cy = ty + 0.5;
    let extraZ = 0;
    if (isMounted) {
      const host = state.structGrid[ty] && state.structGrid[ty][tx];
      extraZ = host && host.id === 'barricade_wall' && (host.level || 2) >= 3 ? 25 : 15;
    }
    const pipCol = isTierEvo ? (def.subType === 'power' ? DATA.PALETTE.power : DATA.PALETTE.levelPip) : st.level >= 3 ? DATA.PALETTE.levelMax : DATA.PALETTE.levelPip;
    const strokeCol = st.level >= 3 ? DATA.PALETTE.levelMaxStroke : DATA.PALETTE.outlineDark;
    G.spawnBurstParticles(cx, cy, 12, pipCol, 12);
    if (!isTierEvo) {
      G.addFloatingText(cx, cy, 28 + extraZ, `Lv.${st.level}`, DATA.PALETTE.levelPip, 14, strokeCol);
    }

    if (def.subType === 'wall' || def.subType === 'gate') {
      G.recomputeFlow(true);
    }

    const dispName = getStructureDisplayName(st);
    if (isTierEvo) {
      let tierSub = `최대 내구도 ${st.maxHp}로 강화되었습니다.`;
      if (def.id === 'barricade_wall' && st.level === 2) {
        tierSub = '상부 거치(Wall-Top Mount)가 해금되었습니다.';
      } else if (def.id === 'barricade_wall' && st.level >= 3) {
        tierSub = '근접 피격 35% 반사 및 상부 거치 유지가 활성화되었습니다.';
      } else if (def.subType === 'power') {
        const pProf = getStructLevelProfile(def, st.level);
        const pStats = getTerrainPowerStats(def.id, pProf, tx, ty);
        tierSub = `주간 +${Math.round(pStats.dayCharge)} · 야간 +${(pStats.nightGen || 0).toFixed(2)}/s · 용량 +${pStats.powerCap}`;
      } else if (def.subType === 'housing') {
        const hProf = getStructLevelProfile(def, st.level);
        tierSub = `요원 수용 +${hProf.popCap}명 · 안락함 +${hProf.cozy}`;
      } else if (def.id === 'supply_workshop') {
        const jProf = getStructLevelProfile(def, st.level);
        tierSub = `생산 직무 슬롯 +${jProf.prodSlots}자리 · 안락함 +${jProf.cozy}`;
      } else if (def.id === 'research_lab') {
        const jProf = getStructLevelProfile(def, st.level);
        tierSub = `연구 직무 슬롯 +${jProf.researchSlots}자리 · 안락함 +${jProf.cozy}`;
      } else if (def.id === 'led_floodlight') {
        const fProf = getStructLevelProfile(def, st.level);
        const lRad = ((fProf.lightRadius || 5.5) + (isMounted ? 0.8 : 0)).toFixed(1).replace(/\.0$/, '');
        tierSub = `전방 가시거리 ${lRad}칸 · 반경 사거리 +${Math.round((fProf.rangeMult || 0.12) * 100)}% · 치명 +${Math.round((fProf.critChance || 0.10) * 100)}%`;
      }
      G.banner(`${dispName}로 업그레이드 완료`, tierSub, 'good');
    } else if (st.level === 3 && DATA.LV3_PERK_LABELS && DATA.LV3_PERK_LABELS[def.id]) {
      G.banner(`[${dispName}] Lv.3 개조 완료`, `특수 효과 개방: ${DATA.LV3_PERK_LABELS[def.id]}`, 'good');
    }

    G.saveGame();
    G.notifyUi();
    return true;
  }

  function canUpgradeStructure(tx, ty) {
    if (state.phase !== 'day') {
      return { ok: false, reason: '정비 페이즈(낮)에만 시설을 강화할 수 있습니다.' };
    }
    if (tx < 0 || ty < 0 || tx >= N || ty >= N) {
      return { ok: false, reason: '잘못된 타일입니다.' };
    }
    const st = state.structGrid[ty] && state.structGrid[ty][tx];
    if (!st) return { ok: false, reason: '시설이 없습니다.' };
    const terrain = G.getTerrainAt ? G.getTerrainAt(tx, ty) : null;
    if (terrain && terrain.kind === 'ramp') {
      return { ok: false, rampLocked: true, reason: '경사로에는 1단계 철조망·간이 게이트만 유지할 수 있습니다.' };
    }
    const target = st.mounted || st;
    const res = canUpgradeSpecificStruct(target);
    res.isMounted = !!st.mounted;
    res.target = target;
    return res;
  }

  function canUpgradeWallBase(tx, ty) {
    if (state.phase !== 'day') {
      return { ok: false, reason: '정비 페이즈(낮)에만 성벽을 강화할 수 있습니다.' };
    }
    if (tx < 0 || ty < 0 || tx >= N || ty >= N) {
      return { ok: false, reason: '잘못된 타일입니다.' };
    }
    const st = state.structGrid[ty] && state.structGrid[ty][tx];
    if (!st || st.id !== 'barricade_wall') {
      return { ok: false, reason: '하부 성벽이 없는 타일입니다.', notWall: true };
    }
    const terrain = G.getTerrainAt ? G.getTerrainAt(tx, ty) : null;
    if (terrain && terrain.kind === 'ramp') {
      return { ok: false, rampLocked: true, reason: '경사로에는 1단계 철조망만 유지할 수 있습니다.' };
    }
    const res = canUpgradeSpecificStruct(st);
    res.isMounted = false;
    res.target = st;
    return res;
  }

  function upgradeStructure(tx, ty) {
    const st = state.structGrid[ty] && state.structGrid[ty][tx];
    if (st && !st.mounted && st.id === 'command_hq') {
      return upgradeHq();
    }
    const check = canUpgradeStructure(tx, ty);
    if (!check.ok) {
      ZS.Audio.playError();
      G.banner('시설 강화 불가', check.reason, 'warn');
      return false;
    }
    return applyUpgradeToStruct(check.target, tx, ty, check, check.isMounted);
  }

  function upgradeWallBase(tx, ty) {
    const check = canUpgradeWallBase(tx, ty);
    if (!check.ok) {
      ZS.Audio.playError();
      G.banner('성벽 하부 강화 불가', check.reason, 'warn');
      return false;
    }
    return applyUpgradeToStruct(check.target, tx, ty, check, false);
  }

  function placeItem(rawItemId, tx, ty, dirOpt) {
    const itemId = rawItemId === 'shelter_pod' ? 'field_tent' : rawItemId;
    const check = canPlaceItem(itemId, tx, ty);
    if (!check.ok) {
      ZS.Audio.playError();
      G.banner('건설 불가', check.reason, 'warn');
      return false;
    }

    const def = DATA.ITEMS[itemId];
    const uiDir = (ZS._UI && ZS._UI.uiState && ZS._UI.uiState.surfaceBuildDir) || 0;
    const initialDir = itemId === 'led_floodlight' ? ((((dirOpt != null ? dirOpt : uiDir) % 4) + 4) % 4) : 0;
    const initialAim = itemId === 'led_floodlight' ? initialDir * (Math.PI * 0.5) : 0;
    let usedVoucher = false;
    let spawnLevel = 1;
    if (check.autoUnderlay) {
      if ((state.freeVouchers[itemId] || 0) > 0) {
        state.freeVouchers[itemId] -= 1;
        usedVoucher = true;
      }
      payCost(check.underlayCost);
    } else if (itemId === 'field_tent' && (state.freeVouchers.shelter_pod || 0) > 0) {
      state.freeVouchers.shelter_pod -= 1;
      usedVoucher = true;
      spawnLevel = 3;
    } else if ((state.freeVouchers[itemId] || 0) > 0) {
      state.freeVouchers[itemId] -= 1;
      usedVoucher = true;
    } else {
      payCost(getEffectiveBuildCost(itemId));
    }

    let spawnXp = 0;
    let spawnRank = 0;
    if (usedVoucher && state.divisionRank1Vouchers && (state.divisionRank1Vouchers[itemId] || 0) > 0) {
      state.divisionRank1Vouchers[itemId] -= 1;
      const rank1Info = DATA.VETERANCY_RANKS && DATA.VETERANCY_RANKS[1];
      spawnXp = (rank1Info && rank1Info.minXp) || 12;
      spawnRank = G.computeRankFromXp(spawnXp);
    }

    const spawnProf = def.layer === 'struct' ? getStructLevelProfile(def, spawnLevel) : null;
    let placedStruct = null;

    if (def.layer === 'floor') {
      state.floorGrid[ty][tx] = itemId;
    } else if (check.autoUnderlay) {
      const existing = state.structGrid[ty][tx];
      const fid = state.floorGrid[ty][tx];
      const fDef = fid ? DATA.ITEMS[fid] : null;
      const hpMult = 1 + (fDef && fDef.hpMultBonus ? fDef.hpMultBonus : 0);
      const profLv2 = getStructLevelProfile(def, 2);
      const wallMaxHp = Math.round(profLv2.baseMaxHp * hpMult);
      const wallBaseCost = getEffectiveBuildCost(itemId);
      const wallLv2Up = getEffectiveUpgradeCost(def, 1) || { wood: 4, scrap: 10, coin: 0 };
      const wallInvested = {
        wood: (usedVoucher ? 0 : (wallBaseCost.wood || 6)) + (wallLv2Up.wood || 0),
        scrap: (usedVoucher ? 0 : (wallBaseCost.scrap || 2)) + (wallLv2Up.scrap || 0),
        coin: wallLv2Up.coin || 0
      };
      existing.buildAnimTimer = 0.24;
      state.structGrid[ty][tx] = {
        uid: G.nextStructUid++,
        id: 'barricade_wall',
        level: 2,
        xp: 0,
        rank: 0,
        kills: 0,
        usedVoucher,
        invested: wallInvested,
        hp: wallMaxHp,
        maxHp: wallMaxHp,
        cooldown: 0,
        aimAngle: 0,
        buildAnimTimer: 0.34,
        upgradeAnimTimer: 0,
        promoAnimTimer: 0,
        fallAnimTimer: 0,
        mounted: existing
      };
      G.banner(
        `[하부 보강] ${getStructureDisplayName(existing)} 하단 헤스코 방벽 구축`,
        '상부 시설의 숙련도와 개조가 유지된 채 성벽 상부 거치로 전환되었습니다.',
        'good'
      );
    } else if (check.mountOnWall) {
      const existing = state.structGrid[ty][tx];
      const fid = state.floorGrid[ty][tx];
      const fDef = fid ? DATA.ITEMS[fid] : null;
      const hpMult = 1 + (fDef && fDef.hpMultBonus ? fDef.hpMultBonus : 0);
      const baseMaxHp = spawnProf ? spawnProf.baseMaxHp : def.maxHp;
      const maxHp = Math.round(baseMaxHp * hpMult);
      const baseCost = usedVoucher ? {} : (getEffectiveBuildCost(itemId) || {});
      existing.mounted = {
        uid: G.nextStructUid++,
        id: itemId,
        level: 1,
        crew: 0,
        xp: spawnXp,
        rank: spawnRank,
        kills: 0,
        usedVoucher,
        invested: {
          wood: baseCost.wood || 0,
          scrap: baseCost.scrap || 0,
          coin: baseCost.coin || 0
        },
        hp: maxHp,
        maxHp,
        cooldown: 0,
        dir: initialDir,
        aimAngle: initialAim,
        buildAnimTimer: 0.34,
        upgradeAnimTimer: 0,
        promoAnimTimer: 0
      };
      placedStruct = existing.mounted;
    } else {
      const fid = state.floorGrid[ty][tx];
      const fDef = fid ? DATA.ITEMS[fid] : null;
      const hpMult = 1 + (fDef && fDef.hpMultBonus ? fDef.hpMultBonus : 0);
      const baseMaxHp = spawnProf ? spawnProf.baseMaxHp : def.maxHp;
      const maxHp = Math.round(baseMaxHp * hpMult);
      const baseCost = usedVoucher ? {} : (getEffectiveBuildCost(itemId) || {});
      state.structGrid[ty][tx] = {
        uid: G.nextStructUid++,
        id: itemId,
        level: spawnLevel,
        crew: 0,
        xp: spawnXp,
        rank: spawnRank,
        kills: 0,
        usedVoucher,
        invested: {
          wood: baseCost.wood || 0,
          scrap: baseCost.scrap || 0,
          coin: baseCost.coin || 0
        },
        hp: maxHp,
        maxHp,
        cooldown: 0,
        dir: initialDir,
        aimAngle: initialAim,
        buildAnimTimer: 0.34,
        upgradeAnimTimer: 0,
        promoAnimTimer: 0,
        fallAnimTimer: 0
      };
      placedStruct = state.structGrid[ty][tx];
    }

    // Immediate battery cap increase feels nice if building battery/solar/wind on day 1
    const prevCap = state.powerCap;
    recalculateBaseStats();
    if (placedStruct) {
      const maxC = G.getStructMaxCrew ? G.getStructMaxCrew(placedStruct) : 0;
      const prefRole = maxC > 0
        ? 'combat'
        : ((spawnProf && spawnProf.researchSlots) || def.researchSlots)
        ? 'research'
        : ((spawnProf && spawnProf.prodSlots) || def.prodSlots)
        ? 'prod'
        : null;
      if (G.autoAssignIdleAgents) G.autoAssignIdleAgents(prefRole);
      if (maxC > 0 && placedStruct.id !== 'command_hq') {
        if (G.reconcileCombatCrew) {
          G.reconcileCombatCrew((state.jobs && state.jobs.combat) || state.popUsed || 0);
          recalculateBaseStats(true);
        }
        if ((placedStruct.crew || 0) <= 0 && state.jobs && ((state.jobs.prod || 0) + (state.jobs.research || 0)) > 0) {
          const draftRole = (state.jobs.prod || 0) >= (state.jobs.research || 0) ? 'prod' : 'research';
          state.jobs[draftRole] = Math.max(0, (state.jobs[draftRole] || 0) - 1);
          const nextCombat = (state.popUsed || 0) + 1;
          state.jobs.combat = nextCombat;
          placedStruct.crew = 1;
          if (G.reconcileCombatCrew) G.reconcileCombatCrew(nextCombat);
          recalculateBaseStats(true);
        }
      }
    }
    const placedPwr = spawnProf ? getTerrainPowerStats(itemId, spawnProf, tx, ty) : { dayCharge: def.dayCharge || 0 };
    const placedDayCharge = placedPwr.dayCharge || 0;
    if (placedDayCharge && state.wave === 1) {
      state.power = Math.min(state.powerCap, state.power + Math.round(placedDayCharge * 0.5));
    } else if (state.powerCap > prevCap && def.id === 'battery_bank') {
      state.power = Math.min(state.powerCap, state.power + 20);
    }

    G.recomputeFlow(true);
    ZS.Audio.playBuild();
    G.spawnBuildDustPuffs(tx + 0.5, ty + 0.5, def.layer === 'floor' ? 6 : 10);
    if ((itemId === 'vulcan_turret' || itemId === 'missile_pod') && G.triggerOnboardingHint) {
      G.triggerOnboardingHint(
        'firstAutoTurret',
        '자동 포탑 보급 안내',
        '발칸·다연장 로켓 포대는 전력 외에도 사격마다 탄환·로켓을 소모하며, 보급이 고갈되면 사격이 정지됩니다.',
        'info'
      );
    }
    G.saveGame();
    G.notifyUi();
    return true;
  }

  function moveStructure(fromX, fromY, toX, toY) {
    if (state.phase !== 'day') return false;
    if (fromX === toX && fromY === toY) return false;
    const src = state.structGrid[fromY] && state.structGrid[fromY][fromX];
    if (!src || src.id === 'command_hq') return false;
    if (toX <= 0 || toY <= 0 || toX >= N - 1 || toY >= N - 1) {
      ZS.Audio.playError();
      G.banner('이동 불가', '외곽 진입 구역으로는 시설을 옮길 수 없습니다.', 'warn');
      return false;
    }

    const moving = src.mounted ? src.mounted : src;
    const movingDef = DATA.ITEMS[moving.id];
    const destTerrain = G.getTerrainAt ? G.getTerrainAt(toX, toY) : null;
    if (destTerrain && destTerrain.kind === 'rock') {
      ZS.Audio.playError();
      G.banner('이동 불가', '자연 암석(바위) 지형에는 설치할 수 없습니다.', 'warn');
      return false;
    }
    if (destTerrain && destTerrain.kind === 'ramp') {
      if (!isRampAllowedItem(moving.id) || (moving.level || 1) > 1) {
        ZS.Audio.playError();
        G.banner('이동 불가', '경사 언덕에는 1단계 철조망·간이 게이트만 이동할 수 있습니다.', 'warn');
        return false;
      }
      if (state.structGrid[toY] && state.structGrid[toY][toX]) {
        ZS.Audio.playError();
        G.banner('이동 불가', '경사로 위 시설에는 추가 설치나 거치를 할 수 없습니다.', 'warn');
        return false;
      }
    }
    const dest = state.structGrid[toY][toX];
    if (moving.id === 'led_floodlight' && ZS._UI && ZS._UI.uiState && ZS._UI.uiState.surfaceBuildDir != null) {
      const nextDir = ((ZS._UI.uiState.surfaceBuildDir % 4) + 4) % 4;
      moving.dir = nextDir;
      moving.aimAngle = nextDir * (Math.PI * 0.5);
    }

    if (dest) {
      if (
        movingDef &&
        movingDef.canMountOnWall &&
        dest.id === 'barricade_wall' &&
        (dest.level || 1) >= 2 &&
        !dest.mounted
      ) {
        if (src.mounted) src.mounted = null;
        else state.structGrid[fromY][fromX] = null;
        moving.buildAnimTimer = 0.34;
        dest.mounted = moving;
      } else {
        ZS.Audio.playError();
        if (dest.id === 'tactical_gate') {
          G.banner('이동 불가', '게이트 위에는 거치할 수 없습니다', 'warn');
        } else if (dest.id === 'barricade_wall' && (dest.level || 1) < 2) {
          G.banner('이동 불가', '먼저 철조망을 Lv.2 헤스코 방벽으로 강화하세요!', 'warn');
        } else if (dest.mounted) {
          G.banner('이동 불가', '이미 상부에 시설이 거치된 성벽입니다.', 'warn');
        }
        return false;
      }
    } else {
      if (src.mounted) src.mounted = null;
      else state.structGrid[fromY][fromX] = null;
      moving.buildAnimTimer = 0.34;
      state.structGrid[toY][toX] = moving;
    }

    recalculateBaseStats();
    G.recomputeFlow(true);
    ZS.Audio.playBuild();
    G.spawnBuildDustPuffs(toX + 0.5, toY + 0.5, 9);
    G.saveGame();
    G.notifyUi();
    return true;
  }

  function rotateStructureAt(tx, ty, step = 1) {
    if (state.phase === 'gameover') return false;
    if (tx < 0 || ty < 0 || tx >= N || ty >= N) return false;
    const st = state.structGrid[ty] && state.structGrid[ty][tx];
    if (!st) return false;
    const target = (st.mounted && st.mounted.id === 'led_floodlight')
      ? st.mounted
      : (st.id === 'led_floodlight' ? st : null);
    if (!target) return false;
    const curDir = target.dir != null
      ? target.dir
      : Math.round((target.aimAngle || 0) / (Math.PI * 0.5));
    const nextDir = (((curDir + (step || 1)) % 4) + 4) % 4;
    target.dir = nextDir;
    target.aimAngle = nextDir * (Math.PI * 0.5);
    if (G.invalidateStatsCache) G.invalidateStatsCache();
    if (ZS.Audio && ZS.Audio.playClick) ZS.Audio.playClick();
    G.saveGame();
    G.notifyUi();
    return true;
  }

  function removeAt(tx, ty, forceConfirm) {
    if (state.phase !== 'day') return false;
    if (tx < 0 || ty < 0 || tx >= N || ty >= N) return false;

    const st = state.structGrid[ty][tx];
    if (st) {
      if (st.mounted) {
        const top = st.mounted;
        const topDef = DATA.ITEMS[top.id];
        const rank = top.rank || G.computeRankFromXp(top.xp || 0);
        const nowMs = typeof performance !== 'undefined' ? performance.now() : Date.now();

        if (!forceConfirm && rank >= 1) {
          const isConfirmedRepeat =
            G.pendingVeteranDemolish &&
            G.pendingVeteranDemolish.tx === tx &&
            G.pendingVeteranDemolish.ty === ty &&
            G.pendingVeteranDemolish.isMounted === true &&
            nowMs - G.pendingVeteranDemolish.atMs < 4000;

          if (!isConfirmedRepeat) {
            G.pendingVeteranDemolish = { tx, ty, isMounted: true, atMs: nowMs };
            const rInfo = G.getVeterancyRankInfo(rank);
            ZS.Audio.playError();
            G.banner(
              `[${rInfo.name}] ${topDef ? topDef.name : top.id} — 계급이 사라집니다`,
              `철거하면 누적 숙련도(${Math.floor(top.xp || 0)} XP)와 계급 배지가 영구 소멸합니다. 4초 내 한 번 더 클릭하면 상부 시설만 철거됩니다.`,
              'warn'
            );
            return false;
          }
        }

        G.pendingVeteranDemolish = null;
        const refundTotal = getCumulativeRefundCost(top, topDef);
        st.mounted = null;
        G.spawnStructureDebris(tx + 0.5, ty + 0.5, top.id, 9, top.level || 1);
        if (rank >= 1) {
          G.spawnBadgeShatterVfx(tx + 0.5, ty + 0.5, rank);
        }
        refundCost(refundTotal, tx, ty);
        recalculateBaseStats();
        if (G.autoAssignIdleAgents) G.autoAssignIdleAgents();
        state.power = Math.min(state.power, Math.max(state.powerCap, state.power));
        G.recomputeFlow(true);
        ZS.Audio.playRemove();
        G.saveGame();
        G.notifyUi();
        return true;
      }

      if (st.id === 'command_hq') {
        ZS.Audio.playError();
        G.banner('철거 불가', '지휘 본부는 철거할 수 없습니다!', 'warn');
        return false;
      }
      const def = DATA.ITEMS[st.id];
      const rank = st.rank || G.computeRankFromXp(st.xp || 0);
      const nowMs = typeof performance !== 'undefined' ? performance.now() : Date.now();

      // Veteran/Ace Rank 1+ daytime demolish confirmation guard (art spec §4)
      if (!forceConfirm && rank >= 1) {
        const isConfirmedRepeat =
          G.pendingVeteranDemolish &&
          G.pendingVeteranDemolish.tx === tx &&
          G.pendingVeteranDemolish.ty === ty &&
          !G.pendingVeteranDemolish.isMounted &&
          nowMs - G.pendingVeteranDemolish.atMs < 4000;

        if (!isConfirmedRepeat) {
          G.pendingVeteranDemolish = { tx, ty, isMounted: false, atMs: nowMs };
          const rInfo = G.getVeterancyRankInfo(rank);
          ZS.Audio.playError();
          G.banner(
            `[${rInfo.name}] ${def ? def.name : st.id} — 계급이 사라집니다`,
            `철거하면 누적 숙련도(${Math.floor(st.xp || 0)} XP)와 계급 배지가 영구 소멸합니다. 4초 내 한 번 더 클릭하면 철거됩니다.`,
            'warn'
          );
          return false;
        }
      }

      G.pendingVeteranDemolish = null;
      const refundTotal = getCumulativeRefundCost(st, def);
      state.structGrid[ty][tx] = null;
      G.spawnStructureDebris(tx + 0.5, ty + 0.5, st.id, 9, st.level || 1);
      if (rank >= 1) {
        G.spawnBadgeShatterVfx(tx + 0.5, ty + 0.5, rank);
      }
      refundCost(refundTotal, tx, ty);
      recalculateBaseStats();
      if (G.autoAssignIdleAgents) G.autoAssignIdleAgents();
      state.power = Math.min(state.power, Math.max(state.powerCap, state.power));
      G.recomputeFlow(true);
      ZS.Audio.playRemove();
      G.saveGame();
      G.notifyUi();
      return true;
    }

    const fid = state.floorGrid[ty][tx];
    if (fid) {
      const fDef = DATA.ITEMS[fid];
      state.floorGrid[ty][tx] = null;
      refundCost(fDef && fDef.cost, tx, ty);
      recalculateBaseStats();
      ZS.Audio.playRemove();
      G.saveGame();
      G.notifyUi();
      return true;
    }

    return false;
  }

  function refundCost(cost, tx, ty) {
    if (!cost) return;
    const entries = [];
    if (cost.wood) {
      const rw = Math.max(1, Math.round(cost.wood * 0.8));
      state.wood += rw;
      entries.push({ val: `+${rw}`, col: DATA.PALETTE.resWood || '#D49A5A' });
    }
    if (cost.scrap) {
      const rs = Math.max(1, Math.round(cost.scrap * 0.8));
      state.scrap += rs;
      entries.push({ val: `+${rs}`, col: DATA.PALETTE.resScrap || '#AEB8C4' });
    }
    if (cost.coin) {
      const rc = Math.max(1, Math.round(cost.coin * 0.8));
      state.coin += rc;
      entries.push({ val: `+${rc}`, col: DATA.PALETTE.coin || '#FFC94A' });
    }
    for (let i = 0; i < entries.length; i++) {
      const offsetX = (i - (entries.length - 1) * 0.5) * 0.22;
      G.addFloatingText(
        tx + 0.5 + offsetX,
        ty + 0.5,
        16 + i * 4,
        entries[i].val,
        entries[i].col,
        12,
        DATA.PALETTE.outlineDark
      );
    }
  }

  function getStructureRepairWeights(node) {
    if (!node) return { woodRatio: 0.5, scrapRatio: 0.5 };
    if (node.id === 'command_hq') {
      return (state.hqLevel || 1) >= 2
        ? { woodRatio: 0.15, scrapRatio: 0.85 }
        : { woodRatio: 0.50, scrapRatio: 0.50 };
    }
    const def = DATA.ITEMS[node.id];
    const lv = node.level || 1;
    const isMetalPrimary =
      lv >= 2 ||
      (def && (def.subType === 'turret' || def.subType === 'power' || def.id === 'vending_machine' || def.id === 'arcade_neon'));
    if (!isMetalPrimary) {
      return { woodRatio: 0.75, scrapRatio: 0.25 };
    }
    return lv >= 3
      ? { woodRatio: 0.10, scrapRatio: 0.90 }
      : { woodRatio: 0.15, scrapRatio: 0.85 };
  }

  function getRepairAllInfo() {
    let missingTotal = 0;
    let woodWeight = 0;
    let scrapWeight = 0;
    for (let y = 0; y < N; y++) {
      for (let x = 0; x < N; x++) {
        const st = state.structGrid[y][x];
        if (st && st.hp < st.maxHp) {
          const miss = st.maxHp - st.hp;
          const w = getStructureRepairWeights(st);
          missingTotal += miss;
          woodWeight += miss * w.woodRatio;
          scrapWeight += miss * w.scrapRatio;
        }
        if (st && st.mounted && st.mounted.hp < st.mounted.maxHp) {
          const miss = st.mounted.maxHp - st.mounted.hp;
          const w = getStructureRepairWeights(st.mounted);
          missingTotal += miss;
          woodWeight += miss * w.woodRatio;
          scrapWeight += miss * w.scrapRatio;
        }
      }
    }
    if (missingTotal <= 0) return { needed: false, woodCost: 0, scrapCost: 0, repairDisc: state.b1ArmoryRepairDisc || 0 };
    const repairDisc = Math.max(0, Math.min(0.45, state.b1ArmoryRepairDisc || 0));
    let woodCost = Math.round((woodWeight / 26) * (1 - repairDisc));
    let scrapCost = Math.round((scrapWeight / 20) * (1 - repairDisc));
    if (woodCost === 0 && scrapCost === 0) {
      if (scrapWeight >= woodWeight) scrapCost = 1;
      else woodCost = 1;
    }
    return {
      needed: true,
      woodCost,
      scrapCost,
      repairDisc
    };
  }

  function repairAllStructures() {
    if (state.phase !== 'day') return false;
    const info = getRepairAllInfo();
    if (!info.needed) return false;
    if (state.wood < info.woodCost || state.scrap < info.scrapCost) {
      ZS.Audio.playError();
      const parts = [];
      if (info.woodCost > 0) parts.push(`목재 ${info.woodCost}`);
      if (info.scrapCost > 0) parts.push(`고철 ${info.scrapCost}`);
      G.banner('수리 자재 부족', `전체 수리에 ${parts.join(', ')}이 필요합니다.`, 'warn');
      return false;
    }
    state.wood -= info.woodCost;
    state.scrap -= info.scrapCost;
    for (let y = 0; y < N; y++) {
      for (let x = 0; x < N; x++) {
        const st = state.structGrid[y][x];
        if (st && st.hp < st.maxHp) {
          st.hp = st.maxHp;
        }
        if (st && st.mounted && st.mounted.hp < st.mounted.maxHp) {
          st.mounted.hp = st.mounted.maxHp;
        }
      }
    }
    ZS.Audio.playBuild();
    G.banner('기지 전체 정비 완료', '모든 방벽과 방어 시설의 내구도가 100% 복구되었습니다.', 'good');
    G.saveGame();
    G.notifyUi();
    return true;
  }

  // ================= TRADER CONVOY SYSTEM =================
  function getEffectiveTraderOfferCost(offer) {
    if (!offer || !offer.coinCost) return 0;
    const disc = Math.max(0, Math.min(0.24, state.b1TraderDisc || 0));
    return Math.max(1, Math.round(offer.coinCost * (1 - disc)));
  }

  function getTraderRefreshLimit() {
    const limits = DATA.TRADER_LIMITS || {};
    const base = limits.baseRefreshLimit || 2;
    const bonus = (state.b1LogisticsCount || 0) > 0 ? (limits.logisticsRefreshBonus || 1) : 0;
    return base + bonus;
  }

  function getEffectiveTraderRefreshCost() {
    const limits = DATA.TRADER_LIMITS || {};
    const costs = Array.isArray(limits.refreshCosts) && limits.refreshCosts.length > 0 ? limits.refreshCosts : [20, 40, 65];
    const count = Math.max(0, state.traderRefreshCount || 0);
    const baseCost = count < costs.length ? costs[count] : (costs[costs.length - 1] + (count - costs.length + 1) * 25);
    const disc = Math.max(0, Math.min(0.24, state.b1TraderDisc || 0));
    return Math.max(1, Math.round(baseCost * (1 - disc)));
  }

  function getExchangeRouteLimit(routeId) {
    const routes = DATA.TRADER_EXCHANGE_ROUTES || [];
    let route = null;
    for (let i = 0; i < routes.length; i++) {
      if (routes[i].id === routeId) {
        route = routes[i];
        break;
      }
    }
    const base = (route && route.dailyLimit) || 4;
    const limits = DATA.TRADER_LIMITS || {};
    const bonus = Math.min(limits.logisticsExchangeBonusCap || 2, Math.max(0, state.b1LogisticsCount || 0));
    return base + bonus;
  }

  function getEmergencySupplyLimit(supplyId) {
    const list = DATA.TRADER_EMERGENCY_SUPPLIES || [];
    for (let i = 0; i < list.length; i++) {
      if (list[i].id === supplyId) {
        return list[i].dailyLimit || 3;
      }
    }
    return 3;
  }

  function refreshTraderOffers(paid) {
    if (paid) {
      if (state.phase !== 'day') {
        ZS.Audio.playError();
        return false;
      }
      const maxRefresh = getTraderRefreshLimit();
      const usedRefresh = Math.max(0, state.traderRefreshCount || 0);
      if (usedRefresh >= maxRefresh) {
        ZS.Audio.playError();
        G.banner('금일 목록 갱신 한도 도달', `오늘 보급 목록 갱신(${maxRefresh}/${maxRefresh}회)을 모두 사용했습니다. 내일 새벽 초기화됩니다.`, 'warn');
        return false;
      }
      const curCost = getEffectiveTraderRefreshCost();
      if (state.coin < curCost) {
        ZS.Audio.playError();
        G.banner('코인 부족', `보급 목록 갱신에 ${curCost} 코인이 필요합니다.`, 'warn');
        return false;
      }
      state.coin -= curCost;
      state.traderRefreshCount = usedRefresh + 1;
      const limits = DATA.TRADER_LIMITS || {};
      const costs = Array.isArray(limits.refreshCosts) && limits.refreshCosts.length > 0 ? limits.refreshCosts : [20, 40, 65];
      state.traderRefreshCost = costs[Math.min(costs.length - 1, state.traderRefreshCount)] || (curCost + 20);
      ZS.Audio.playTrade();
    }

    // Always include Wood, Scrap, Power Cell & Research Disk + 2 shuffled specialty deals (6 cards)
    const pool = DATA.TRADER_POOL.slice();
    const fixedIds = ['wood_pack', 'scrap_pack', 'power_cell', 'research_disk'];
    const fixed = [];
    const specialty = [];
    for (let i = 0; i < pool.length; i++) {
      if (fixedIds.indexOf(pool[i].id) !== -1) fixed.push(pool[i]);
      else specialty.push(pool[i]);
    }
    const rest = specialty.sort(() => Math.random() - 0.5).slice(0, Math.max(0, 6 - fixed.length));
    state.traderOffers = fixed.concat(rest).map((o) => ({
      ...o,
      sold: false
    }));

    if (paid) G.saveGame();
    G.notifyUi();
    return true;
  }

  function exchangeResource(routeId, mult) {
    if (state.phase !== 'day') {
      ZS.Audio.playError();
      return false;
    }
    const routes = DATA.TRADER_EXCHANGE_ROUTES || [];
    let route = null;
    for (let i = 0; i < routes.length; i++) {
      if (routes[i].id === routeId) {
        route = routes[i];
        break;
      }
    }
    const count = Math.floor(Number(mult));
    if (!route || !Number.isFinite(count) || count <= 0) {
      ZS.Audio.playError();
      return false;
    }
    if (!state.traderExchangeUsed || typeof state.traderExchangeUsed !== 'object') {
      state.traderExchangeUsed = {};
    }
    const used = Math.max(0, state.traderExchangeUsed[routeId] || 0);
    const limit = getExchangeRouteLimit(routeId);
    const remaining = Math.max(0, limit - used);
    if (count > remaining) {
      ZS.Audio.playError();
      G.banner(
        '일일 환전 한도 도달',
        remaining > 0 ? `${route.label} 오늘 남은 횟수는 ${remaining}회입니다.` : `${route.label} 금일 한도(${limit}회)를 모두 사용했습니다. 내일 새벽 초기화됩니다.`,
        'warn'
      );
      return false;
    }
    const totalCost = route.cost * count;
    const totalGive = route.give * count;
    const RES_NAMES = { wood: '목재', scrap: '고철', coin: '코인' };
    if ((state[route.from] || 0) < totalCost) {
      ZS.Audio.playError();
      G.banner('환전 자재 부족', `${route.label} ×${count} 환전에 ${RES_NAMES[route.from] || route.from} ${totalCost}이 필요합니다.`, 'warn');
      return false;
    }
    state[route.from] -= totalCost;
    state[route.to] = (state[route.to] || 0) + totalGive;
    state.traderExchangeUsed[routeId] = used + count;
    ZS.Audio.playTrade();
    G.saveGame();
    G.notifyUi();
    return true;
  }

  function getEmergencySupplyCost(supplyId) {
    const list = DATA.TRADER_EMERGENCY_SUPPLIES || [];
    let entry = null;
    for (let i = 0; i < list.length; i++) {
      if (list[i].id === supplyId) {
        entry = list[i];
        break;
      }
    }
    if (!entry) return 0;
    const disc = Math.max(0, Math.min(0.24, state.b1TraderDisc || 0));
    return Math.max(1, Math.round(entry.coin * (1 - disc)));
  }

  function buyEmergencySupply(supplyId, mult) {
    if (state.phase !== 'day') {
      ZS.Audio.playError();
      return false;
    }
    const list = DATA.TRADER_EMERGENCY_SUPPLIES || [];
    let entry = null;
    for (let i = 0; i < list.length; i++) {
      if (list[i].id === supplyId) {
        entry = list[i];
        break;
      }
    }
    const count = Math.floor(Number(mult));
    if (!entry || !Number.isFinite(count) || count <= 0) {
      ZS.Audio.playError();
      return false;
    }
    if (!state.traderEmergencyUsed || typeof state.traderEmergencyUsed !== 'object') {
      state.traderEmergencyUsed = {};
    }
    const used = Math.max(0, state.traderEmergencyUsed[supplyId] || 0);
    const limit = getEmergencySupplyLimit(supplyId);
    const remaining = Math.max(0, limit - used);
    if (count > remaining) {
      ZS.Audio.playError();
      G.banner(
        '일일 긴급 보급 한도 도달',
        remaining > 0 ? `${entry.name} 오늘 남은 횟수는 ${remaining}회입니다.` : `${entry.name} 금일 한도(${limit}회)를 모두 사용했습니다. 내일 새벽 초기화됩니다.`,
        'warn'
      );
      return false;
    }
    const unitCoin = getEmergencySupplyCost(supplyId);
    const totalCoin = unitCoin * count;
    const capMap = {
      food: state.foodCap || 160,
      ammo: state.ammoCap || 140,
      rocket: state.rocketCap || 40
    };
    const key = entry.supply;
    const cap = capMap[key] || 140;
    if ((state[key] || 0) >= cap - 1e-6) {
      ZS.Audio.playError();
      G.banner('보급 저장고 가득 참', `${entry.name} 저장고가 이미 최대 용량(${cap})입니다.`, 'info');
      return false;
    }
    if (state.coin < totalCoin) {
      ZS.Audio.playError();
      G.banner('코인 부족', `${entry.name} ×${count} 보급에 ${totalCoin} 코인이 필요합니다.`, 'warn');
      return false;
    }
    state.coin -= totalCoin;
    state.traderEmergencyUsed[supplyId] = used + count;
    const totalGive = entry.give * count;
    const prevVal = state[key] || 0;
    state[key] = Math.min(cap, +(prevVal + totalGive).toFixed(2));
    const gained = Math.round(state[key] - prevVal);
    if (key === 'food' && state.starving && state.food >= (state.agents || 0)) {
      state.starving = false;
      recalculateBaseStats(true);
      G.banner('긴급 식량 배급 완료 — 기아 디버프 해제!', `식량 +${gained} (${Math.floor(state.food)}/${cap}) · 전투·생산 효율 정상화`, 'good');
    } else {
      recalculateBaseStats(true);
      G.banner(`긴급 보급 완료: ${entry.name}`, `+${gained} 확보 (${Math.floor(state[key])}/${cap})`, 'good');
    }
    ZS.Audio.playTrade();
    G.saveGame();
    G.notifyUi();
    return true;
  }

  function findNightConsumable(consumableId) {
    const list = DATA.TRADER_NIGHT_CONSUMABLES || [];
    for (let i = 0; i < list.length; i++) {
      if (list[i].id === consumableId) return list[i];
    }
    return null;
  }

  function getNightConsumableCost(consumableId, waveNum) {
    const item = findNightConsumable(consumableId);
    if (!item) return null;
    const w = Math.max(1, waveNum || state.wave || 1);
    return {
      scrap: item.baseScrap + w * item.scrapPerWave,
      coin: item.baseCoin + w * item.coinPerWave
    };
  }

  function buyNightConsumable(consumableId) {
    if (state.phase !== 'day') {
      ZS.Audio.playError();
      return false;
    }
    const item = findNightConsumable(consumableId);
    if (!item) return false;
    if (!state.nightConsumables) {
      state.nightConsumables = { overpressureAmmo: false, reactiveArmor: false };
    }
    if (state.nightConsumables[item.stateKey]) {
      ZS.Audio.playError();
      return false;
    }
    const cost = getNightConsumableCost(consumableId, state.wave);
    if (!cost || state.scrap < cost.scrap || state.coin < cost.coin) {
      ZS.Audio.playError();
      G.banner('보급 자재 부족', `[${item.name}] 구매에 고철 ${cost ? cost.scrap : 0} · 코인 ${cost ? cost.coin : 0}이 필요합니다.`, 'warn');
      return false;
    }
    state.scrap -= cost.scrap;
    state.coin -= cost.coin;
    state.nightConsumables[item.stateKey] = true;
    if (G.invalidateStatsCache) G.invalidateStatsCache();
    ZS.Audio.playTrade();
    G.banner(`[야간 작전 보급] ${item.name} 장착`, '다음 1회 야간 웨이브 동안 기지 전역에 효과가 적용됩니다.', 'good');
    G.saveGame();
    G.notifyUi();
    return true;
  }

  function buyTraderOffer(index) {
    if (state.phase !== 'day') {
      ZS.Audio.playError();
      return false;
    }
    const offer = state.traderOffers[index];
    if (!offer || offer.sold) return false;
    const effCost = getEffectiveTraderOfferCost(offer);
    if (state.coin < effCost) {
      ZS.Audio.playError();
      return false;
    }

    if (offer.type === 'agent') {
      const freeBeds = Math.max(0, state.popCap - state.agents);
      if (freeBeds <= 0) {
        ZS.Audio.playError();
        G.banner('숙소 수용량 부족!', '먼저 [전력·숙소] 탭에서 막사나 컨테이너 숙소를 건설해 빈자리를 확보하세요.', 'warn');
        return false;
      }
      const joined = Math.min(offer.amount || 3, freeBeds);
      state.coin -= effCost;
      if (G.grantAgents) G.grantAgents(joined);
      else state.agents += joined;
      offer.sold = true;
      ZS.Audio.playTrade();
      G.banner('작전 요원 스카우트 완료!', `신규 요원 +${joined}명이 합류하여 가용 직무에 자동 배치되었습니다. (현재 요원 ${state.agents}/${state.popCap})`, 'good');
      G.saveGame();
      G.notifyUi();
      return true;
    }

    state.coin -= effCost;
    if (offer.type === 'resource') {
      if (offer.give.wood) state.wood += offer.give.wood;
      if (offer.give.scrap) state.scrap += offer.give.scrap;
    } else if (offer.type === 'power_boost') {
      state.power = Math.min(Math.round(state.powerCap * 1.35), state.power + offer.amount);
      if (G.invalidateStatsCache) G.invalidateStatsCache();
    } else if (offer.type === 'rp') {
      const rpAmt = offer.amount || 5;
      state.rp = (state.rp || 0) + rpAmt;
      G.banner('전술 연구 데이터 확보!', `연구포인트 +${rpAmt} RP 획득 (보유 ${state.rp} RP)`, 'good');
    } else if (offer.type === 'free_item') {
      const vKey = offer.voucherKey || (offer.id === 'crate_pod' ? 'shelter_pod' : offer.itemId);
      state.freeVouchers[vKey] = (state.freeVouchers[vKey] || 0) + 1;
    }

    offer.sold = true;
    ZS.Audio.playTrade();
    G.saveGame();
    G.notifyUi();
    return true;
  }

  Object.assign(G, {
    getTechLevel,
    getTechCost,
    getHqUnlockWave,
    getTechGateInfo,
    canResearchTech,
    researchTech,
    getItemRequiredTech,
    getUpgradeRequiredTech,
    getTierMap,
    isTierEvolutionDef,
    getStructMaxTier,
    isUpgradeableDef,
    getUpgradeCost,
    getEffectiveHqUpgradeCost,
    getEffectiveBuildCost,
    getEffectiveUpgradeCost,
    getStructureDisplayName,
    getStructLevelProfile,
    getTerrainPowerStats,
    recalculateBaseStats,
    getPlacementCozyPreview,
    computeStructureEffectiveStatsUncached,
    getStructureEffectiveStats,
    canAffordCost,
    payCost,
    canUpgradeHq,
    upgradeHq,
    canPlaceItem,
    getCumulativeRefundCost,
    canUpgradeSpecificStruct,
    applyUpgradeToStruct,
    canUpgradeStructure,
    canUpgradeWallBase,
    upgradeStructure,
    upgradeWallBase,
    placeItem,
    moveStructure,
    rotateStructureAt,
    removeAt,
    refundCost,
    getRepairAllInfo,
    repairAllStructures,
    getEffectiveTraderOfferCost,
    getEffectiveTraderRefreshCost,
    getTraderRefreshLimit,
    getExchangeRouteLimit,
    getEmergencySupplyLimit,
    refreshTraderOffers,
    exchangeResource,
    getEmergencySupplyCost,
    buyEmergencySupply,
    getNightConsumableCost,
    buyNightConsumable,
    buyTraderOffer
  });
})();
