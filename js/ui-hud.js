window.ZS = window.ZS || {};

(function () {
  const uiState = {
    activeCategory: 'attack',
    activeB1Category: 'b1_ops',
    mode: 'inspect', // 'inspect' | 'build' | 'move' | 'remove' | 'b1_dig' | 'b1_door' | 'b1_zone' | 'b1_unzone'
    selectedItemId: null,
    selectedB1ToolId: null,
    selectedB1Role: null,
    hoverTile: null,
    inspectedTile: null,
    movingSource: null,
    activeSkill: null, // null | 'airstrike'
    b1DragStart: null,
    b1DragCurrent: null,
    hoverB1DoorEdge: null,
    b1BuildRot: 0,
    dockCollapsed: false,
    hudResCompact: true,
    reconOpen: false,
    mainMenuOpen: true,
    menuOptionsOpen: false,
    divisionModalOpen: false,
    selectedDivisionId: 'mobile_corps',
    lastPhase: null,
    pointerClient: { x: 0, y: 0, inside: false }
  };

  let bannerTimer = null;
  let invasionAlertTimer = null;
  let lastCozyPulseSeq = 0;
  let lastWaveNumStr = '';
  let lastPhaseIconKey = '';
  let lastPowerIconKey = '';
  let lastCozySig = '';
  let lastReconSig = '';
  let lastDivBadgeSig = '';

  const U = (ZS._UI = {
    uiState
  });

  function ozIcon(name, size, cls, inlineStyle) {
    const sz = size || 16;
    const clsAttr = cls ? `oz-icon ${cls}` : 'oz-icon';
    const styleAttr = inlineStyle ? ` style="${inlineStyle}"` : '';
    return `<svg class="${clsAttr}" width="${sz}" height="${sz}" viewBox="0 0 24 24" aria-hidden="true"${styleAttr}><use href="#oz-${name}"></use></svg>`;
  }

  function escapeHtml(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function formatInlineCostHtml(cost, iconSize) {
    const c = cost || {};
    const sz = iconSize || 14;
    const parts = [];
    if (c.wood) parts.push(`<span class="inline-icon-text">${ozIcon('res-wood', sz, 'icon-wood')}${c.wood}</span>`);
    if (c.scrap) parts.push(`<span class="inline-icon-text">${ozIcon('res-scrap', sz, 'icon-scrap')}${c.scrap}</span>`);
    if (c.coin) parts.push(`<span class="inline-icon-text">${ozIcon('res-coin', sz, 'icon-coin')}${c.coin}</span>`);
    return parts.join(' ');
  }

  function formatPowerSubText(st) {
    if (st.isNight && st.blackoutActive && (st.nightGen || 0) > 0) {
      const target = Math.min(Math.round(st.powerCap || 12), 12);
      return `블랙아웃 · 풍력 복구 중 (${Math.floor(st.power)}/${target})`;
    }
    if (st.isNight && st.blackoutActive) {
      return '배터리 방전 (자동포탑 정지)';
    }
    return `낮 +${Math.round(st.dayCharge || 0)} · 밤 +${(st.nightGen || 0).toFixed(1)}/s · 대기 -${(st.nightIdleDrain || 0).toFixed(1)}/s`;
  }

  function syncNightPhaseAndPowerHud(st) {
    const P = ZS.DATA.PALETTE;
    const isNightBlackout = !!(st.isNight && st.blackoutActive);
    if (st.phase === 'night') {
      const nextPhaseKey = isNightBlackout ? 'night-off' : 'night-on';
      const phaseIconEl = document.getElementById('hud-phase-icon');
      if (phaseIconEl && lastPhaseIconKey !== nextPhaseKey) {
        lastPhaseIconKey = nextPhaseKey;
        phaseIconEl.className = isNightBlackout ? 'icon-slot icon-danger' : 'icon-slot phase-night-icon';
        phaseIconEl.innerHTML = ozIcon(isNightBlackout ? 'state-power-off' : 'phase-night', 26);
      }
      const phaseTextEl = document.getElementById('hud-phase-text');
      if (phaseTextEl) {
        const nextTxt = isNightBlackout ? '블랙아웃!' : '야간 방어';
        const nextCls = isNightBlackout ? 'wave-sub phase-alert' : 'wave-sub phase-night';
        if (phaseTextEl.textContent !== nextTxt) phaseTextEl.textContent = nextTxt;
        if (phaseTextEl.className !== nextCls) phaseTextEl.className = nextCls;
      }
    }

    const pwrVal = Math.round(st.power);
    document.getElementById('res-power').textContent = isNightBlackout ? '정전' : `${pwrVal} / ${st.powerCap}`;
    const pwrPct = st.powerCap > 0 ? Math.min(100, (st.power / st.powerCap) * 100) : 0;
    const pwrBar = document.getElementById('res-power-bar');
    pwrBar.style.width = `${Math.max(0, pwrPct)}%`;
    pwrBar.style.background =
      pwrPct > 35
        ? 'linear-gradient(180deg, #8FF6FF 0%, #5EF2FF 50%, #24B9CB 100%)'
        : pwrPct > 5
        ? P.healthMid
        : P.danger;

    const nextPwrKey = isNightBlackout ? 'pwr-off' : 'pwr-on';
    const pwrIconEl = document.getElementById('res-power-icon');
    if (pwrIconEl && lastPowerIconKey !== nextPwrKey) {
      lastPowerIconKey = nextPwrKey;
      pwrIconEl.className = isNightBlackout ? 'res-icon icon-danger' : 'res-icon icon-power';
      pwrIconEl.innerHTML = ozIcon(isNightBlackout ? 'state-power-off' : 'res-power', 15);
    }

    document.querySelector('.power-pill').classList.toggle('blackout', isNightBlackout);
    const subEl = document.getElementById('res-power-sub');
    if (subEl) subEl.textContent = '';
  }

  function syncDivisionBadge(st) {
    const badgeEl = document.getElementById('hud-division-badge');
    if (!badgeEl) return;
    const divId = (st && st.divisionId) || 'mobile_corps';
    const def = ZS.Game.getDivisionDef ? ZS.Game.getDivisionDef(divId) : (ZS.DATA.DIVISIONS && ZS.DATA.DIVISIONS[divId]);
    if (!def) return;

    const isNight = !!(st && st.isNight);
    const blackout = !!(st && st.blackoutActive);
    const arcActive = ZS.Game.isArcOverdriveActive ? ZS.Game.isArcOverdriveActive() : false;
    const meta = ZS.Game.getCommanderMeta ? ZS.Game.getCommanderMeta() : null;
    const rec = meta && meta.divisions ? meta.divisions[divId] : null;
    const bestWave = rec ? (rec.bestWave || 0) : 0;
    const cleared = !!(rec && rec.cleared);
    const pwrPct = st && st.powerCap > 0 ? Math.round((st.power / st.powerCap) * 100) : 0;

    const sig = `${divId}|${isNight ? 1 : 0}|${blackout ? 1 : 0}|${arcActive ? 1 : 0}|${bestWave}|${cleared ? 1 : 0}|${pwrPct}`;
    if (sig === lastDivBadgeSig) return;
    lastDivBadgeSig = sig;

    let dotCls = 'on';
    let badgeVariantCls = 'div-mobile';
    if (divId === 'iron_engineers') {
      badgeVariantCls = 'div-iron';
      dotCls = 'on-heal';
    } else if (divId === 'nightwatch') {
      badgeVariantCls = 'div-nightwatch';
      dotCls = isNight && blackout ? 'on-heal' : 'on';
    } else if (divId === 'arc_tech') {
      badgeVariantCls = 'div-arc';
      dotCls = arcActive ? 'arc-on' : 'off';
    }

    badgeEl.className = `hud-division-badge ${badgeVariantCls}`;
    const iconEl = document.getElementById('hud-div-icon');
    const nameEl = document.getElementById('hud-div-name');
    const statusEl = document.getElementById('hud-div-status');
    if (iconEl) iconEl.innerHTML = ozIcon(def.iconId || 'div-mobile', 15);
    if (nameEl) nameEl.textContent = def.name || divId;
    if (statusEl) {
      statusEl.className = `div-status-dot ${dotCls}`;
      statusEl.textContent = '';
    }

    const prosList = Array.isArray(def.pros) ? def.pros : [];
    const consList = Array.isArray(def.cons) ? def.cons : [];
    badgeEl.removeAttribute('title');

    const tipEl = document.getElementById('hud-division-tooltip');
    if (tipEl) {
      const bestLabel = bestWave > 0 ? `BEST W${String(bestWave).padStart(2, '0')}` : '첫 출격';
      const clearPill = cleared ? `<span class="div-pill meta-clear">${ozIcon('state-rank', 12)}<span>CLEAR</span></span>` : '';
      const prosHtml = prosList
        .map((p) => `<div class="div-pop-item pro"><span>+</span><span>${escapeHtml(p)}</span></div>`)
        .join('');
      const consHtml = consList
        .map((c) => `<div class="div-pop-item ${def.hasPenalty === false ? 'neutral' : 'con'}"><span>${def.hasPenalty === false ? '·' : '-'}</span><span>${escapeHtml(c)}</span></div>`)
        .join('');
      tipEl.innerHTML = `
        <div class="div-pop-head">
          <span class="div-pop-title">${ozIcon(def.iconId || 'div-mobile', 16)}<span>${escapeHtml(def.name)}</span></span>
          <span style="display:inline-flex;align-items:center;gap:4px;">
            <span class="div-pill meta-best">${escapeHtml(bestLabel)}</span>
            ${clearPill}
          </span>
        </div>
        <div class="div-pop-sub">${escapeHtml(def.subtitle || '')}</div>
        <div class="div-pop-list">
          ${prosHtml}
          ${consHtml}
        </div>
      `;
    }
  }

  function setOzTitle(el, val) {
    if (!el) return;
    if (el.hasAttribute('title')) el.removeAttribute('title');
    if (el.dataset) el.dataset.ozTitle = val || '';
  }

  function syncWindLayerButton(st) {
    const btn = document.getElementById('btn-toggle-wind-layer');
    if (!btn || !st) return;
    const isUg = st.activeLayer === 'underground';
    const on = !isUg && !!st.showWindOverlay;
    btn.disabled = isUg;
    btn.classList.toggle('active', on);
    btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    setOzTitle(
      btn,
      isUg
        ? '지상 레이어에서만 강풍 오버레이를 사용할 수 있습니다.'
        : '강풍 지대(주변 +40% / 중심 +70%) 오버레이 레이어 표시/숨기기 (단축키 V)'
    );
  }

  function syncUndergroundToggleButton(st) {
    const btn = document.getElementById('btn-toggle-underground');
    if (!btn || !st) return;
    const unlocked = (st.hqLevel || 1) >= 2 && !!st.undergroundUnlocked;
    const isDay = st.phase === 'day';
    const isUg = st.activeLayer === 'underground';
    btn.disabled = !unlocked || !isDay;
    btn.classList.toggle('b1-locked-unlock', !unlocked);
    btn.classList.toggle('active', isUg);
    btn.setAttribute('aria-pressed', isUg ? 'true' : 'false');
    btn.setAttribute('aria-label', isUg ? '지상 본부 복귀 [B]' : '지하 B1 쉘터 전환 [B]');

    const lblEl = btn.querySelector('.tl-btn-label');
    if (lblEl) {
      const nextLbl = isUg ? '지상' : '지하';
      if (lblEl.textContent !== nextLbl) lblEl.textContent = nextLbl;
    }
    const badgeEl = document.getElementById('b1-btn-status-badge');
    if (badgeEl) {
      const nextBadge = !unlocked ? '본부 Lv.2' : isUg ? '복귀' : `${Math.floor(st.digAp || 0)}AP`;
      if (badgeEl.textContent !== nextBadge) badgeEl.textContent = nextBadge;
    }

    const lv2Wave = ZS.Game.getHqUnlockWave ? ZS.Game.getHqUnlockWave(2) : 10;
    setOzTitle(
      btn,
      !unlocked
        ? (st.wave || 1) >= lv2Wave
          ? '지하 쉘터 B1: 먼저 중앙 지휘 본부를 Lv.2로 증축하세요!'
          : `지하 쉘터 B1: WAVE ${lv2Wave} 도달 후 지휘 본부 Lv.2 증축 시 개방`
        : !isDay
        ? '야간 방어 중에는 지하로 이동할 수 없습니다 (주간 전용)'
        : isUg
        ? '지상 본부 레이어로 복귀 (단축키 B)'
        : `지하 B1 쉘터로 이동 (보유 ${Math.floor(st.digAp || 0)}/${st.digApCap || 24} AP · 단축키 B)`
    );
  }

  function getDailyResourceDeltaPreview(st) {
    if (!st) return { wood: 0, scrap: 0, coin: 0, rp: 0 };
    const wave = Math.max(1, st.wave || 1);
    const jobs = st.jobs || { combat: st.popUsed || 0, research: 0, prod: 0 };
    const hqInfo = ZS.Game.getHqLevelInfo ? ZS.Game.getHqLevelInfo(st.hqLevel) : { baseRpPerScientist: 0.8 };
    const prodRates = (ZS.DATA && ZS.DATA.PROD_RATES) || { woodPerWorker: 2.0, scrapPerWorker: 1.5 };
    const prodCount = jobs.prod || 0;
    const starveMult = st.starving ? (1 - ((ZS.DATA.SUPPLY_RULES && ZS.DATA.SUPPLY_RULES.starveOutputPenalty) || 0.35)) : 1.0;
    const prodWood = (prodCount * prodRates.woodPerWorker + (st.b1SupplyWood || 0) + (st.b1SupplyProdWood || 0)) * starveMult;
    const prodScrap = (prodCount * prodRates.scrapPerWorker + (st.b1SupplyScrap || 0) + (st.b1SupplyProdScrap || 0)) * starveMult;
    const supplyCoin = Math.round(st.b1SupplyCoin || 0);
    const wood = +(26 + wave * 9 + prodWood).toFixed(1);
    const scrap = +(16 + wave * 5 + prodScrap).toFixed(1);
    const baseCoin = 16 + wave * 4;
    const coinBonus = st.cozyTier ? (st.cozyTier.coinBonus || 0) : 0;
    const coin = baseCoin + Math.round(baseCoin * coinBonus) + supplyCoin;
    const rawRp = (jobs.research || 0) * (hqInfo.baseRpPerScientist || 0.8) + (st.b1LabFlatRp || 0) + (st.b1LabFlatPerWaveRp || 0);
    const drill2 = ZS.Game.getTechLevel ? ZS.Game.getTechLevel('b1_drill_2') : 0;
    const rpMult = 1 + (st.b1LabMult || 0) + (drill2 > 0 ? 0.15 : 0);
    const rp = +(rawRp * rpMult * starveMult).toFixed(1);
    return { wood, scrap, coin, rp };
  }

  function setCapValHtml(el, cur, max) {
    if (!el) return;
    const sig = `${cur}/${max}`;
    if (el.dataset && el.dataset.capSig === sig) return;
    if (el.dataset) el.dataset.capSig = sig;
    el.innerHTML = `${cur}<span class="res-cap-max">/${max}</span>`;
  }

  function syncSupplyPillHud(st) {
    if (!st) return;
    const foodVal = Math.floor(st.food || 0);
    const ammoVal = Math.floor(st.ammo || 0);
    const rocketVal = Math.floor(st.rocket || 0);
    const foodCap = Math.max(1, Math.floor(st.foodCap || 160));
    const ammoCap = Math.max(1, Math.floor(st.ammoCap || 140));
    const rocketCap = Math.max(1, Math.floor(st.rocketCap || 40));
    const foodEl = document.getElementById('res-food');
    const ammoEl = document.getElementById('res-ammo');
    const rocketEl = document.getElementById('res-rocket');
    setCapValHtml(foodEl, foodVal, foodCap);
    setCapValHtml(ammoEl, ammoVal, ammoCap);
    setCapValHtml(rocketEl, rocketVal, rocketCap);

    const agents = Math.max(0, st.agents || 0);
    const foodPill = document.getElementById('food-pill');
    const ammoChip = document.getElementById('sup-chip-ammo');
    const rocketChip = document.getElementById('sup-chip-rocket');

    if (foodPill) {
      const critFood = !!st.starving || foodVal < agents;
      const lowFood = !critFood && foodVal < agents * 2;
      foodPill.classList.toggle('is-critical', critFood);
      foodPill.classList.toggle('is-low', lowFood);
      foodPill.classList.toggle('is-starving', !!st.starving);
    }
    if (ammoChip) {
      const critAmmo = (st.ammo || 0) < 1;
      const lowAmmo = !critAmmo && (st.ammo || 0) < 30;
      ammoChip.classList.toggle('is-critical', critAmmo);
      ammoChip.classList.toggle('is-low', lowAmmo);
    }
    if (rocketChip) {
      const rocketActive = (st.hqLevel || 1) >= 3 || (st.rocketCap || 40) > 40;
      const critRocket = rocketActive && (st.rocket || 0) < 1;
      const lowRocket = rocketActive && !critRocket && (st.rocket || 0) < 10;
      rocketChip.classList.toggle('is-critical', critRocket);
      rocketChip.classList.toggle('is-low', lowRocket);
    }

    const isUg = st.activeLayer === 'underground';
    const secHud = document.getElementById('hud-secondary');
    const digPill = document.getElementById('dig-ap-pill');
    const digEl = document.getElementById('res-dig-ap');
    if (secHud) {
      secHud.classList.toggle('is-underground', isUg);
    }
    if (digPill) {
      const digAp = Math.floor(st.digAp || 0);
      const digCap = Math.max(1, Math.floor(st.digApCap || 24));
      digPill.classList.toggle('hidden', !isUg);
      digPill.classList.toggle('is-empty', isUg && digAp <= 0);
      digPill.classList.toggle('is-low', isUg && digAp > 0 && digAp <= 2);
      setCapValHtml(digEl, digAp, digCap);
    }
  }

  function formatDeltaVal(v) {
    const n = +Number(v || 0).toFixed(1);
    return Number.isInteger(n) ? String(n) : n.toFixed(1);
  }

  function updateDailyResourceDeltas(st) {
    const d = getDailyResourceDeltaPreview(st);
    const items = [
      ['res-wood-delta', d.wood],
      ['res-scrap-delta', d.scrap],
      ['res-coin-delta', d.coin],
      ['res-rp-delta', d.rp]
    ];
    items.forEach(([id, val]) => {
      const el = document.getElementById(id);
      if (!el) return;
      const txt = formatDeltaVal(val);
      el.textContent = `+${txt}`;
      el.classList.toggle('is-zero', val <= 0);
      setOzTitle(el, `웨이브 ${st.wave || 1} 완료 시 예상 획득량 (+${txt})`);
    });
  }

  function formatReconPatternTitle(intel) {
    if (!intel) return '침공 경보';
    const SIDE_NAMES = ['북동', '남동', '남서', '북서'];
    const kinds = intel.sideKinds || ['none', 'none', 'none', 'none'];
    const mainSides = [];
    const subSides = [];
    for (let sd = 0; sd < 4; sd++) {
      if (kinds[sd] === 'main' || kinds[sd] === 'boss') mainSides.push(SIDE_NAMES[sd]);
      else if (kinds[sd] === 'sub') subSides.push(SIDE_NAMES[sd]);
    }
    if (intel.pattern === 'single') return `${mainSides[0] || '북동'} 정면 침공`;
    if (intel.pattern === 'flank') return `${mainSides[0] || ''}·${subSides[0] || ''} 측면`;
    if (intel.pattern === 'dual') return `${mainSides.join('·')} 협공`;
    return '전방위 포위';
  }

  function showInvasionAlert(intel, isBossWave) {
    if (uiState.mainMenuOpen || !intel) return;
    const el = document.getElementById('invasion-alert');
    const iconEl = document.getElementById('invasion-alert-icon');
    const titleEl = document.getElementById('invasion-alert-title');
    const subEl = document.getElementById('invasion-alert-sub');
    if (!el || !titleEl || !subEl) return;

    const waveBadge = String(intel.wave || 1).padStart(2, '0');
    const patTitle = formatReconPatternTitle(intel);
    if (iconEl) {
      iconEl.innerHTML = ozIcon(isBossWave ? 'en-boss' : 'state-alert', 22, isBossWave ? 'icon-boss' : 'icon-danger');
    }
    titleEl.textContent = `WAVE ${waveBadge} · ${patTitle}`;
    subEl.textContent = isBossWave
      ? `알파 변이체 포함 ${intel.totalCount || 0}기 침공 개시`
      : `적 감염체 ${intel.totalCount || 0}기 방어선 접근 중`;

    el.classList.toggle('boss', !!isBossWave);
    el.classList.remove('hidden', 'converging');
    if (el.offsetWidth !== undefined) {
      // Trigger CSS animation restart cleanly
    }
    el.classList.add('converging');

    if (invasionAlertTimer) clearTimeout(invasionAlertTimer);
    invasionAlertTimer = setTimeout(() => {
      el.classList.remove('converging');
      el.classList.add('hidden');
    }, 2550);
  }

  function updateHud() {
    const st = ZS.Game.state;
    syncDivisionBadge(st);
    syncWindLayerButton(st);
    syncUndergroundToggleButton(st);
    const P = ZS.DATA.PALETTE;
    const hq = st.structGrid[ZS.DATA.HQ_POS.y] && st.structGrid[ZS.DATA.HQ_POS.y][ZS.DATA.HQ_POS.x];
    const phaseIconEl = document.getElementById('hud-phase-icon');
    const phaseTextEl = document.getElementById('hud-phase-text');

    const waveStr = String(st.wave).padStart(2, '0');
    if (waveStr !== lastWaveNumStr) {
      lastWaveNumStr = waveStr;
      document.getElementById('hud-wave-num').innerHTML = `WAVE <span class="wave-title-num">${waveStr}</span>`;
    }

    if (st.phase === 'day') {
      if (lastPhaseIconKey !== 'day') {
        lastPhaseIconKey = 'day';
        phaseIconEl.className = 'icon-slot icon-coin';
        phaseIconEl.innerHTML = ozIcon('phase-day', 26);
      }
      if (phaseTextEl) {
        phaseTextEl.textContent = '주간 정비';
        phaseTextEl.className = 'wave-sub phase-day';
      }
    } else if (st.phase === 'night') {
      syncNightPhaseAndPowerHud(st);
    } else {
      if (lastPhaseIconKey !== 'gameover') {
        lastPhaseIconKey = 'gameover';
        phaseIconEl.className = 'icon-slot icon-danger';
        phaseIconEl.innerHTML = ozIcon('state-alert', 26);
      }
      if (phaseTextEl) {
        phaseTextEl.textContent = '작전 실패';
        phaseTextEl.className = 'wave-sub phase-alert';
      }
    }

    const hqInfo = ZS.Game.getHqLevelInfo(st.hqLevel);
    const hqTitleEl = document.getElementById('hud-hq-title');
    if (hqTitleEl) {
      hqTitleEl.innerHTML = `${ozIcon('hud-hq', 14)}<span>본부 Lv.${st.hqLevel}</span>`;
    }
    const hqHp = hq ? Math.ceil(hq.hp) : 0;
    const hqMax = hq ? hq.maxHp : hqInfo.maxHp;
    document.getElementById('hud-hq-hp').textContent = `${hqHp} / ${hqMax}`;
    document.getElementById('hud-hq-bar').style.width = `${Math.max(0, (hqHp / hqMax) * 100)}%`;

    document.getElementById('res-wood').textContent = Math.floor(st.wood);
    document.getElementById('res-scrap').textContent = Math.floor(st.scrap);
    document.getElementById('res-coin').textContent = Math.floor(st.coin);
    updateDailyResourceDeltas(st);
    syncSupplyPillHud(st);

    if (st.phase !== 'night') {
      syncNightPhaseAndPowerHud(st);
    }

    // Population (3-job) & Research Points (RP) display
    const jobs = st.jobs || { combat: st.agents, research: 0, prod: 0 };
    const assignedCount = (jobs.combat || 0) + (jobs.research || 0) + (jobs.prod || 0);
    const unassignedCount = Math.max(0, (st.agents || 0) - assignedCount);
    const popEl = document.getElementById('res-pop');
    setCapValHtml(popEl, st.agents, st.popCap);
    const popPillEl = document.getElementById('pop-pill');
    if (popPillEl) {
      setOzTitle(popPillEl, `작전 요원 ${st.agents}/${st.popCap}명 (미배정 ${unassignedCount}명)`);
    }
    const unassignedChipEl = document.getElementById('hud-unassigned-chip');
    if (unassignedChipEl) {
      unassignedChipEl.textContent = `+${unassignedCount}`;
      unassignedChipEl.classList.toggle('hidden', unassignedCount <= 0);
    }
    const rpEl = document.getElementById('res-rp');
    if (rpEl) {
      rpEl.textContent = `${Math.floor(st.rp || 0)} RP`;
    }
    const rpPillEl = document.getElementById('rp-pill');
    if (rpPillEl) {
      setOzTitle(rpPillEl, '연구포인트(RP)');
    }

    // Cozy Morale Lv.1~8 display, 8-segment bar, heart stroke scaling & table tooltip (dirty-memoized)
    const tier = st.cozyTier;
    const tiers = ZS.DATA.COZY_TIERS || [];
    document.getElementById('res-cozy').textContent = `Lv.${tier.level}`;

    const cozyPillEl = document.getElementById('cozy-pill');
    if (cozyPillEl) {
      cozyPillEl.classList.toggle('is-starving', !!st.starving);
    }
    if (cozyPillEl && st.cozyPulseSeq && st.cozyPulseSeq !== lastCozyPulseSeq) {
      lastCozyPulseSeq = st.cozyPulseSeq;
      cozyPillEl.classList.remove('tier-up-pulse');
      if (cozyPillEl.offsetWidth !== undefined) {
        // Trigger reflow only when a cozy tier-up pulse occurs
      }
      cozyPillEl.classList.add('tier-up-pulse');
    }

    const cozySig = `${st.cozyScore}|${st.cozyFloorRaw || 0}|${st.cozyStructScore || 0}|${st.cozySynergyScore || 0}|${st.cozyDiversityBonus || 0}|${tier.level}|${st.starving ? 1 : 0}`;
    if (cozySig !== lastCozySig) {
      lastCozySig = cozySig;
      const heartPath = document.getElementById('res-cozy-heart-path');
      if (heartPath) {
        const strokeW = (1.5 + ((tier.level - 1) / 7) * 1.0).toFixed(2);
        heartPath.setAttribute('stroke-width', strokeW);
      }

      const nextTier = tiers.find((t) => t.level === tier.level + 1);
      const segWrap = document.getElementById('res-cozy-segments');
      if (segWrap) {
        const curProgress = nextTier
          ? Math.max(0, Math.min(1, (st.cozyScore - tier.min) / Math.max(1, nextTier.min - tier.min)))
          : 1;
        let segHtml = '';
        for (let idx = 1; idx <= 8; idx++) {
          let fillPct = 0;
          if (idx < tier.level) {
            fillPct = 100;
          } else if (idx === tier.level) {
            fillPct = nextTier ? Math.max(18, Math.round(curProgress * 100)) : 100;
          }
          segHtml += `<span class="cozy-seg"><span class="cozy-seg-fill" style="width:${fillPct}%"></span></span>`;
        }
        segWrap.innerHTML = segHtml;
      }

      const buffParts = [];
      if (tier.agentDmg > 0) buffParts.push(`화력 +${Math.round(tier.agentDmg * 100)}%`);
      if (tier.fireRate > 0) buffParts.push(`연사 +${Math.round(tier.fireRate * 100)}%`);
      if (tier.coinBonus > 0) buffParts.push(`코인 +${Math.round(tier.coinBonus * 100)}%`);
      if ((tier.xpBonus || 0) > 0) buffParts.push(`숙련 +${Math.round(tier.xpBonus * 100)}%`);
      const buffLine = buffParts.length > 0 ? buffParts.join(' · ') : '모던 꾸미기로 등급 상승';
      const starveNote = st.starving
        ? `<div class="cozy-popover-foot" style="color:${P.danger};font-weight:700;">기아 디버프 적용 중 (-2티어)</div>`
        : '';

      document.getElementById('cozy-tooltip').innerHTML = `
        <div class="cozy-popover-head">
          <span class="inline-icon-text" style="font-weight:800;color:${P.gold};">${ozIcon('res-cozy', 15, 'icon-coin')}<span>안락함 (Lv.${tier.level} ${escapeHtml(tier.title)})</span></span>
          <span style="font-size:12px;color:#ECEFE9;"><b>${st.cozyScore}점</b></span>
        </div>
        <div class="cozy-buff-line">${escapeHtml(buffLine)}</div>
        ${starveNote}
        ${
          nextTier
            ? `<div class="cozy-popover-foot">다음 등급(Lv.${nextTier.level})까지 <b>${nextTier.min - st.cozyScore}점</b></div>`
            : `<div class="cozy-popover-foot" style="color:${P.gold};">★ 최고 안락함 등급(Lv.8) 달성</div>`
        }
      `;
    }

    // Auto-collapse build dock at Night start; auto-expand at Dawn (#10); Resource Bar stays compact
    uiState.hudResCompact = true;
    const prevPhase = uiState.lastPhase;
    if (st.phase !== prevPhase) {
      if (st.phase === 'night') {
        uiState.dockCollapsed = true;
      } else if (st.phase === 'day') {
        uiState.dockCollapsed = false;
      }
      uiState.lastPhase = st.phase;
    }
    U.syncDockAndHudState();

    // Toggle Day vs Night action controls & top-right enemy counter
    const isDay = st.phase === 'day';
    document.getElementById('day-actions').classList.toggle('hidden', !isDay);
    document.getElementById('night-actions').classList.toggle('hidden', st.phase !== 'night');
    document.getElementById('night-top-status')?.classList.toggle('hidden', st.phase !== 'night');
    document.getElementById('build-dock').style.opacity = isDay ? '1' : uiState.dockCollapsed ? '0.96' : '0.90';

    if (st.phase !== prevPhase && st.phase === 'night') {
      const ob = st.onboarding || {};
      if ((st.wave || 1) === 1 && st.tutorialPaused && !ob.seenW1NightTour) {
        openW1NightTour();
      } else {
        closeWaveBriefingPanel();
      }
    } else if (st.phase === 'night' && activeBriefingState.nightTourMode) {
      refreshBriefingCallout();
    }

    renderReconCard(st);

    if (isDay) {
      const isUg = st.activeLayer === 'underground';
      const tutShortHint = !isUg ? getTutorialWaveShortHint(st) : '';
      const startBtn = document.getElementById('btn-start-wave');
      if (startBtn) {
        startBtn.disabled = isUg;
        startBtn.classList.toggle('b1-locked', isUg);
        startBtn.classList.toggle('tut-locked', !isUg && !!tutShortHint);
        startBtn.classList.toggle('boss-wave', !isUg && !tutShortHint && st.wave % 5 === 0);
      }
      document.getElementById('cta-wave-sub').innerHTML = isUg
        ? `${ozIcon('state-lock', 13, 'icon-ap')}<span>지상 복귀 후 웨이브 시작 [B]</span>`
        : tutShortHint
        ? `${ozIcon('state-lock', 13, 'icon-coin')}<span>${escapeHtml(tutShortHint)}</span>`
        : st.wave % 5 === 0
        ? `${ozIcon('state-alert', 13, 'icon-danger')}<span>WAVE ${st.wave} 보스전 개시</span>`
        : `<span>WAVE ${st.wave} 야간 방어 돌입</span>`;

      const rep = ZS.Game.getRepairAllInfo();
      const repBtn = document.getElementById('btn-repair-all');
      const repTitle = document.getElementById('repair-bar-title');
      const repLbl = document.getElementById('repair-cost-label');
      repBtn.disabled = !rep.needed;
      if (rep.needed) {
        const repParts = [];
        const titleParts = [];
        if (rep.woodCost > 0) {
          repParts.push(`${ozIcon('res-wood', 13, 'icon-wood')}<span>${rep.woodCost}</span>`);
          titleParts.push(`목재 ${rep.woodCost}`);
        }
        if (rep.scrapCost > 0) {
          repParts.push(`${ozIcon('res-scrap', 13, 'icon-scrap')}<span>${rep.scrapCost}</span>`);
          titleParts.push(`고철 ${rep.scrapCost}`);
        }
        if (repTitle) repTitle.textContent = '일괄 수리';
        repLbl.innerHTML = repParts.join('');
        repLbl.classList.remove('hidden');
        setOzTitle(repBtn, `기지 일괄 정비 (${titleParts.join(' · ')})`);
      } else {
        if (repTitle) repTitle.textContent = '정비 완료';
        repLbl.textContent = '';
        repLbl.classList.add('hidden');
        setOzTitle(repBtn, '기지 일괄 정비 — 모든 시설 내구도 100%');
      }
    } else if (st.phase === 'night') {
      updateCombatHud();
    }

    U.renderItemCards();
    if (uiState.inspectedTile && uiState.mode === 'inspect') {
      U.inspectTileAt(uiState.inspectedTile.tx, uiState.inspectedTile.ty);
    } else if (U.syncDetailBarVisibility) {
      U.syncDetailBarVisibility();
    }
    if (!document.getElementById('trader-modal').classList.contains('hidden')) {
      U.renderTraderModal();
    }
    if (U.isAnyPopTechModalOpen && U.isAnyPopTechModalOpen() && U.renderOpenPopTechModals) {
      U.renderOpenPopTechModals();
    }
    U.updateCursorTooltip();
  }

  const ACTION_TARGET_MAP = {
    open_pop: { selector: '#btn-open-pop', label: '여기 클릭 · 인구 배치 [P]', side: 'bottom' },
    open_tech: { selector: '#btn-open-tech', label: '여기 클릭 · 연구 [T]', side: 'bottom' },
    open_trader: { selector: '#btn-trader', label: '여기 클릭 · 보급 교역소', side: 'bottom' },
    open_recon: { selector: '#btn-toggle-recon', label: '여기 클릭 · 정찰 레이더', side: 'bottom' },
    open_wind: { selector: '#btn-toggle-wind-layer', label: '여기 클릭 · 강풍 지대 보기 [V]', side: 'right' },
    focus_hq: { selector: '#hud-hq-box', label: '여기 클릭 · 지휘 본부 조회', side: 'right' }
  };

  const activeBriefingState = {
    briefing: null,
    activeIndex: 0,
    hoverTarget: null,
    hoverAnchorEl: null,
    isB1: false,
    moveStage: 0,
    canvasTarget: null,
    completedSteps: new Set(),
    manualDone: new Set(),
    baselines: { fieldTents: 0, labs: 0, researchers: 0, bunkers: 0, snipers: 0, workshops: 0 },
    panDist: 0,
    nightTourMode: false,
    nightTourIdx: 0,
    popCloseHintPending: false,
    popCloseHintMode: null,
    traderCloseHintPending: false,
    techCloseHintPending: false,
    techCloseHintFor: null,
    trackerBound: false
  };

  const W1_NIGHT_TOUR_BRIEFING = {
    wave: 1,
    isTutorial: true,
    isNightTour: true,
    eyebrow: 'WAVE 01 · 야간 컨트롤',
    title: '전투 컨트롤 3종 (일시정지)',
    summary: '',
    changes: [
      {
        id: 'night_speed',
        explainOnly: true,
        badge: '1/3',
        icon: 'act-speed',
        iconCls: '',
        title: '전투 배속 [일시정지 · 1배 · 2배]',
        chips: [
          { icon: 'act-pause', text: '일시정지 [Space]' },
          { icon: 'act-play', text: '1배속 [1]' },
          { icon: 'act-speed', text: '2배속 [2]' }
        ],
        target: { selector: '#night-speed-group', label: '1/3 전투 배속 (일시정지·1배·2배)', side: 'left' }
      },
      {
        id: 'night_repair',
        explainOnly: true,
        badge: '2/3',
        icon: 'skill-drone',
        iconCls: 'icon-heal',
        title: '긴급 나노 수리 드론',
        chips: [{ icon: 'skill-drone', iconCls: 'icon-heal', text: '즉시 전체 시설 +95 HP' }],
        target: { selector: '#btn-skill-repair', label: '2/3 나노 수리 드론 (+95 HP)', side: 'left' }
      },
      {
        id: 'night_airstrike',
        explainOnly: true,
        badge: '3/3',
        icon: 'skill-airstrike',
        iconCls: 'icon-danger',
        title: '전술 조명탄 & 폭격',
        chips: [{ icon: 'skill-airstrike', iconCls: 'icon-danger', text: '지정 위치 광역 폭격·조명' }],
        target: { selector: '#btn-skill-airstrike', label: '3/3 전술 폭격 (광역 딜)', side: 'left' }
      }
    ],
    actions: []
  };

  function isPopModalOpenDom() {
    const m = document.getElementById('pop-modal');
    return !!(m && !m.classList.contains('hidden'));
  }

  function isTraderModalOpenDom() {
    const m = document.getElementById('trader-modal');
    return !!(m && !m.classList.contains('hidden'));
  }

  function isTechModalOpenDom() {
    const m = document.getElementById('tech-modal');
    return !!(m && !m.classList.contains('hidden'));
  }

  function countStructuresById(st, itemId) {
    if (!st || !st.structGrid) return 0;
    let count = 0;
    const grid = st.structGrid;
    for (let y = 0; y < grid.length; y++) {
      const row = grid[y];
      if (!row) continue;
      for (let x = 0; x < row.length; x++) {
        const cell = row[x];
        if (!cell) continue;
        if (cell.id === itemId) count += 1;
        if (cell.mounted && cell.mounted.id === itemId) count += 1;
      }
    }
    return count;
  }

  function isTileBlockedByTerrain(st, x, y) {
    const t = st && st.terrainGrid && st.terrainGrid[y] && st.terrainGrid[y][x];
    return !!(t && t.kind === 'rock');
  }

  function getW5FenceShiftStatus(st) {
    const HQ = (ZS.DATA && ZS.DATA.HQ_POS) || { x: 13, y: 13 };
    const srcX = HQ.x + 2;
    const dstX = HQ.x + 3;
    const unshifted = [];
    let shiftedCount = 0;
    for (let y = HQ.y - 2; y <= HQ.y + 2; y++) {
      const srcCell = st && st.structGrid && st.structGrid[y] && st.structGrid[y][srcX];
      const dstCell = st && st.structGrid && st.structGrid[y] && st.structGrid[y][dstX];
      if (
        srcCell &&
        (srcCell.id === 'barricade_wall' || srcCell.id === 'tactical_gate') &&
        !dstCell &&
        !isTileBlockedByTerrain(st, dstX, y)
      ) {
        unshifted.push({ fromX: srcX, fromY: y, toX: dstX, toY: y, id: srcCell.id });
      }
      if (dstCell) shiftedCount += 1;
    }
    const gapCoords = [
      [srcX, HQ.y - 2],
      [srcX, HQ.y + 2],
      [dstX, HQ.y - 2],
      [dstX, HQ.y - 1],
      [dstX, HQ.y],
      [dstX, HQ.y + 1],
      [dstX, HQ.y + 2]
    ];
    const gaps = [];
    for (let i = 0; i < gapCoords.length; i++) {
      const gx = gapCoords[i][0];
      const gy = gapCoords[i][1];
      if (!(st && st.structGrid && st.structGrid[gy] && st.structGrid[gy][gx]) && !isTileBlockedByTerrain(st, gx, gy)) {
        gaps.push({ tx: gx, ty: gy });
      }
    }
    return { unshifted, shiftedCount, gaps };
  }

  function findTutorialEmptyTile(st, itemId) {
    if (!st || !st.structGrid || !ZS.DATA) return null;
    const HQ = ZS.DATA.HQ_POS || { x: 13, y: 13 };
    const N = ZS.DATA.GRID_SIZE || 26;
    const checkId = itemId || 'field_tent';
    const innerCandidates = [
      [12, 12], [13, 12], [13, 14], [12, 14], [12, 13], [14, 13], [14, 12], [14, 14]
    ];
    for (let i = 0; i < innerCandidates.length; i++) {
      const tx = innerCandidates[i][0];
      const ty = innerCandidates[i][1];
      if (tx <= 0 || ty <= 0 || tx >= N - 1 || ty >= N - 1) continue;
      if (ZS.Game && ZS.Game.canPlaceItem) {
        if (ZS.Game.canPlaceItem(checkId, tx, ty).ok) return { tx, ty };
      } else if (!st.structGrid[ty][tx]) {
        return { tx, ty };
      }
    }
    const candidates = [
      [11, 10], [10, 12], [10, 13], [12, 10], [14, 10], [10, 14], [11, 16], [12, 16],
      [16, 12], [16, 14], [15, 10], [10, 11], [10, 15], [15, 16]
    ];
    for (let i = 0; i < candidates.length; i++) {
      const tx = candidates[i][0];
      const ty = candidates[i][1];
      if (tx <= 0 || ty <= 0 || tx >= N - 1 || ty >= N - 1) continue;
      if (ZS.Game && ZS.Game.canPlaceItem) {
        if (ZS.Game.canPlaceItem(checkId, tx, ty).ok) return { tx, ty };
      } else if (!st.structGrid[ty][tx]) {
        return { tx, ty };
      }
    }
    for (let r = 3; r <= 6; r++) {
      for (let dy = -r; dy <= r; dy++) {
        for (let dx = -r; dx <= r; dx++) {
          const tx = HQ.x + dx;
          const ty = HQ.y + dy;
          if (tx <= 1 || ty <= 1 || tx >= N - 2 || ty >= N - 2) continue;
          if (ZS.Game && ZS.Game.canPlaceItem && ZS.Game.canPlaceItem(checkId, tx, ty).ok) {
            return { tx, ty };
          }
        }
      }
    }
    return null;
  }

  function getPopTutorialGoal(st) {
    if (!st) return null;
    if (ZS.Game && ZS.Game.isBriefingsEnabled && !ZS.Game.isBriefingsEnabled()) return null;
    const b = activeBriefingState.briefing;
    if (st.wave === 1 && ((b && b.tutorialWave === 1) || !(st.onboarding && st.onboarding.seenW1NightTour))) {
      const jobs = st.jobs || { combat: 0, research: 0, prod: 0 };
      if (jobs.combat === 2 && jobs.prod === 2 && jobs.research === 2 && (!b || activeBriefingState.completedSteps.has(3))) {
        return null;
      }
      return { mode: 'exact', combat: 2, prod: 2, research: 2 };
    }
    if (b && b.tutorialWave === 2 && !activeBriefingState.completedSteps.has(3)) {
      return { mode: 'combat_min', targetCombat: 4 };
    }
    if (b && b.tutorialWave === 3 && !activeBriefingState.completedSteps.has(2)) {
      const targetResearch = Math.min((st.jobCaps && st.jobCaps.research) || 4, 4);
      return { mode: 'research_min', targetResearch };
    }
    if (b && b.tutorialWave === 4 && !activeBriefingState.completedSteps.has(5)) {
      const targetCombat = Math.min((st.jobCaps && st.jobCaps.combat) || 5, 5);
      const targetProd = Math.min((st.jobCaps && st.jobCaps.prod) || 4, 3);
      return { mode: 'w4_split', targetCombat, targetProd };
    }
    return null;
  }

  function getPopTutorialGoalHtml() {
    const st = ZS.Game && ZS.Game.state;
    const goal = getPopTutorialGoal(st);
    if (!goal || !st) return '';
    const jobs = st.jobs || { combat: 0, research: 0, prod: 0 };
    if (goal.mode === 'exact') {
      const items = [
        { label: '전투', icon: 'cat-defense', cls: 'icon-coin', cur: jobs.combat || 0, tgt: goal.combat },
        { label: '연구', icon: 'res-rp', cls: 'icon-rp', cur: jobs.research || 0, tgt: goal.research },
        { label: '생산', icon: 'job-prod', cls: 'icon-ap', cur: jobs.prod || 0, tgt: goal.prod }
      ];
      return `
        <div class="pop-tut-bar">
          <span class="pop-tut-title">${ozIcon('res-agent', 15, 'icon-coin')}<span>튜토리얼 배치 목표</span></span>
          <div class="pop-tut-chips">
            ${items
              .map(
                (it) => `<span class="pop-tut-chip${it.cur === it.tgt ? ' is-met' : ''}">${ozIcon(it.icon, 14, it.cls)}<span>${it.label} ${it.cur}/${it.tgt}</span></span>`
              )
              .join('')}
          </div>
        </div>
      `;
    }
    if (goal.mode === 'combat_min') {
      const cCur = jobs.combat || 0;
      const met = cCur >= goal.targetCombat;
      return `
        <div class="pop-tut-bar">
          <span class="pop-tut-title">${ozIcon('cat-defense', 15, 'icon-coin')}<span>튜토리얼 전투 배치</span></span>
          <div class="pop-tut-chips">
            <span class="pop-tut-chip${met ? ' is-met' : ''}">${ozIcon('cat-defense', 14, 'icon-coin')}<span>전투 ${cCur}/${goal.targetCombat}</span></span>
          </div>
        </div>
      `;
    }
    if (goal.mode === 'w4_split') {
      const cCur = jobs.combat || 0;
      const pCur = jobs.prod || 0;
      const cMet = cCur >= goal.targetCombat;
      const pMet = pCur >= goal.targetProd;
      return `
        <div class="pop-tut-bar">
          <span class="pop-tut-title">${ozIcon('res-agent', 15, 'icon-coin')}<span>튜토리얼 인원 배치</span></span>
          <div class="pop-tut-chips">
            <span class="pop-tut-chip${cMet ? ' is-met' : ''}">${ozIcon('cat-defense', 14, 'icon-coin')}<span>전투 ${cCur}/${goal.targetCombat}</span></span>
            <span class="pop-tut-chip${pMet ? ' is-met' : ''}">${ozIcon('job-prod', 14, 'icon-ap')}<span>생산 ${pCur}/${goal.targetProd}</span></span>
          </div>
        </div>
      `;
    }
    const rCur = jobs.research || 0;
    const met = rCur >= goal.targetResearch;
    return `
      <div class="pop-tut-bar">
        <span class="pop-tut-title">${ozIcon('res-rp', 15, 'icon-rp')}<span>튜토리얼 연구 증원</span></span>
        <div class="pop-tut-chips">
          <span class="pop-tut-chip${met ? ' is-met' : ''}">${ozIcon('res-rp', 14, 'icon-rp')}<span>연구 ${rCur}/${goal.targetResearch}</span></span>
        </div>
      </div>
    `;
  }

  function getTutorialWaveBlockReason(st) {
    if (!st || st.phase !== 'day') return '';
    if (ZS.Game && ZS.Game.isBriefingsEnabled && !ZS.Game.isBriefingsEnabled()) return '';
    const HQ = (ZS.DATA && ZS.DATA.HQ_POS) || { x: 13, y: 13 };
    const jobs = st.jobs || { combat: 0, research: 0, prod: 0 };

    if ((st.wave || 1) === 1) {
      const ob = st.onboarding || {};
      if (ob.seenW1NightTour) return '';
      const b1 = activeBriefingState.briefing;
      if (b1 && b1.tutorialWave === 1 && isWaveBriefingPanelOpen()) {
        if (!activeBriefingState.completedSteps.has(0)) {
          return '먼저 마우스 휠로 화면을 확대·축소해보세요.';
        }
        if (!activeBriefingState.completedSteps.has(1)) {
          return '먼저 좌클릭 드래그(또는 WASD)로 화면을 이동해보세요.';
        }
      }
      const botPost = st.structGrid && st.structGrid[HQ.y + 1] && st.structGrid[HQ.y + 1][HQ.x + 1];
      if (!(botPost && botPost.id === 'shotgun_post')) {
        return '먼저 본부 아래쪽 지정 위치에 초소를 1기 배치하세요.';
      }
      if (!(jobs.combat === 2 && jobs.prod === 2 && jobs.research === 2)) {
        return `인구 배치 [P]에서 전투 2 · 연구 2 · 생산 2로 배치해야 전투를 시작할 수 있습니다. (현재 ${jobs.combat || 0}/${jobs.research || 0}/${jobs.prod || 0})`;
      }
      return '';
    }

    if ((st.wave || 1) === 2) {
      const b = activeBriefingState.briefing;
      if (b && b.tutorialWave === 2 && isWaveBriefingPanelOpen()) {
        const repInfo = ZS.Game && ZS.Game.getRepairAllInfo ? ZS.Game.getRepairAllInfo() : { needed: false };
        if (repInfo.needed && !activeBriefingState.completedSteps.has(0)) {
          return '먼저 일괄 수리 버튼을 눌러 손상된 시설을 정비하세요.';
        }
        if (!activeBriefingState.completedSteps.has(1)) {
          return '먼저 본부 왼쪽 위에 막사를 건설하세요.';
        }
        if (!activeBriefingState.completedSteps.has(2)) {
          return '먼저 본부와 게이트 사이에 벙커를 건설하세요.';
        }
        if ((jobs.combat || 0) < 4) {
          return `인구 배치 [P]에서 전투요원을 4명으로 배치해야 전투를 시작할 수 있습니다. (현재 ${jobs.combat || 0}/4)`;
        }
      }
    }

    if ((st.wave || 1) === 3) {
      const b = activeBriefingState.briefing;
      if (b && b.tutorialWave === 3 && isWaveBriefingPanelOpen()) {
        if (!activeBriefingState.completedSteps.has(0)) {
          return '먼저 막사를 추가 건설하세요.';
        }
        if (!activeBriefingState.completedSteps.has(1)) {
          return '먼저 연구소를 건설하세요.';
        }
        const targetR = Math.min((st.jobCaps && st.jobCaps.research) || 4, 4);
        if ((jobs.research || 0) < targetR) {
          return `인구 배치 [P]에서 연구요원을 ${targetR}명으로 배치해야 전투를 시작할 수 있습니다. (현재 ${jobs.research || 0}/${targetR})`;
        }
      }
    }

    if ((st.wave || 1) === 4) {
      const b = activeBriefingState.briefing;
      if (b && b.tutorialWave === 4 && isWaveBriefingPanelOpen()) {
        if (!activeBriefingState.completedSteps.has(0)) {
          return '먼저 연구 [T]에서 감시탑 Lv.1을 완료하세요.';
        }
        if (!activeBriefingState.completedSteps.has(1)) {
          return '먼저 본부 좌하단에 감시탑을 건설하세요.';
        }
        if (!activeBriefingState.completedSteps.has(2)) {
          return '먼저 연구 [T]에서 보급소 Lv.1을 완료하세요.';
        }
        if (!activeBriefingState.completedSteps.has(3)) {
          return '먼저 상점에서 목재 ×1 교환을 진행하세요.';
        }
        if (!activeBriefingState.completedSteps.has(4)) {
          return '먼저 본부 왼쪽에 보급소를 건설하세요.';
        }
        if ((jobs.combat || 0) < 5 || (jobs.prod || 0) < 3) {
          return `인구 배치 [P]에서 전투 5명 · 생산 3명 이상으로 배치해야 전투를 시작할 수 있습니다. (현재 전투 ${jobs.combat || 0}/5 · 생산 ${jobs.prod || 0}/3)`;
        }
      }
    }

    if ((st.wave || 1) === 5) {
      const b = activeBriefingState.briefing;
      if (b && b.tutorialWave === 5 && isWaveBriefingPanelOpen()) {
        if (!activeBriefingState.completedSteps.has(0)) {
          return '먼저 무료 이동 [M]으로 우하단 철조망·게이트 1줄을 우하단으로 한 칸씩 옮기세요.';
        }
        if (!activeBriefingState.completedSteps.has(1)) {
          return '양옆에 벌어진 철조망 빈 틈 2칸을 방벽으로 연결하세요.';
        }
      }
    }
    return '';
  }

  function getTutorialWaveShortHint(st) {
    const full = getTutorialWaveBlockReason(st);
    if (!full) return '';
    const jobs = (st && st.jobs) || { combat: 0, research: 0, prod: 0 };
    if (full.includes('확대·축소')) return '1단계: 화면 확대·축소 필요';
    if (full.includes('화면을 이동')) return '2단계: 화면 이동 필요';
    if (full.includes('초소를 1기 배치')) return '본부 아래 초소 배치 필요';
    if (full.includes('전투 2 · 연구 2 · 생산 2')) return `인구 2·2·2 배치 (${jobs.combat || 0}/${jobs.research || 0}/${jobs.prod || 0})`;
    if (full.includes('일괄 수리')) return '먼저 일괄 수리 실행 필요';
    if (full.includes('막사를 건설')) return '본부 좌상단 막사 건설 필요';
    if (full.includes('벙커를 건설')) return '본부 우측 벙커 건설 필요';
    if (full.includes('전투요원을 4명')) return `전투요원 배치 필요 (${jobs.combat || 0}/4)`;
    if (full.includes('막사를 추가 건설')) return '막사 추가 건설 필요';
    if (full.includes('연구소를 건설')) return '연구소 건설 필요';
    if (full.includes('연구요원을')) return '연구요원 추가 배치 필요';
    if (full.includes('감시탑 Lv.1')) return '연구 [T]: 감시탑 Lv.1 필요';
    if (full.includes('감시탑을 건설')) return '감시탑 건설 필요';
    if (full.includes('보급소 Lv.1')) return '연구 [T]: 보급소 Lv.1 필요';
    if (full.includes('목재 ×1 교환')) return '상점: 목재 ×1 교환 필요';
    if (full.includes('보급소를 건설')) return '보급소 건설 필요';
    if (full.includes('전투 5명 · 생산 3명')) return `전투 ${jobs.combat || 0}/5 · 생산 ${jobs.prod || 0}/3 배치`;
    if (full.includes('무료 이동 [M]')) return '무료 이동 [M]으로 방벽 확장';
    if (full.includes('철조망 빈 틈')) return '방벽 빈 틈 2칸 연결 필요';
    return '튜토리얼 목표 완료 필요';
  }

  function getTutorialCanvasConstraint() {
    const b = activeBriefingState.briefing;
    if (!b || !b.isTutorial || !isWaveBriefingPanelOpen()) return null;
    const HQ = (ZS.DATA && ZS.DATA.HQ_POS) || { x: 13, y: 13 };
    const st = ZS.Game && ZS.Game.state;
    const idx = activeBriefingState.activeIndex;
    if (b.tutorialWave === 1 && idx === 2 && uiState.mode === 'build' && uiState.selectedItemId === 'shotgun_post') {
      return { mode: 'build_dest', itemId: 'shotgun_post', tx: HQ.x + 1, ty: HQ.y + 1, hint: '가이드 위치(본부 아래쪽)를 클릭해 초소를 배치하세요.' };
    }
    if (b.tutorialWave === 2 && idx === 1 && uiState.mode === 'build' && uiState.selectedItemId === 'field_tent') {
      if (st && st.structGrid && st.structGrid[HQ.y] && !st.structGrid[HQ.y][HQ.x - 1]) {
        return { mode: 'build_dest', itemId: 'field_tent', tx: HQ.x - 1, ty: HQ.y, hint: '가이드 위치(본부 왼쪽 위)를 클릭해 막사를 건설하세요.' };
      }
    }
    if (b.tutorialWave === 2 && idx === 2 && uiState.mode === 'build' && uiState.selectedItemId === 'rifle_bunker') {
      if (st && st.structGrid && st.structGrid[HQ.y] && !st.structGrid[HQ.y][HQ.x + 1]) {
        return { mode: 'build_dest', itemId: 'rifle_bunker', tx: HQ.x + 1, ty: HQ.y, hint: '가이드 위치(본부와 게이트 사이)를 클릭해 벙커를 건설하세요.' };
      }
    }
    if (b.tutorialWave === 4 && idx === 1 && uiState.mode === 'build' && uiState.selectedItemId === 'sniper_tower') {
      if (ZS.Game && ZS.Game.canPlaceItem && ZS.Game.canPlaceItem('sniper_tower', HQ.x, HQ.y + 1).ok) {
        return { mode: 'build_dest', itemId: 'sniper_tower', tx: HQ.x, ty: HQ.y + 1, hint: '가이드 위치(본부 좌하단)를 클릭해 감시탑을 건설하세요.' };
      }
    }
    if (b.tutorialWave === 4 && idx === 4 && uiState.mode === 'build' && uiState.selectedItemId === 'supply_workshop') {
      if (ZS.Game && ZS.Game.canPlaceItem && ZS.Game.canPlaceItem('supply_workshop', HQ.x - 1, HQ.y + 1).ok) {
        return { mode: 'build_dest', itemId: 'supply_workshop', tx: HQ.x - 1, ty: HQ.y + 1, hint: '가이드 위치(본부 왼쪽)를 클릭해 보급소를 건설하세요.' };
      }
    }
    if (b.tutorialWave === 5) {
      if (idx === 0 && uiState.mode === 'move') {
        const fStatus = getW5FenceShiftStatus(st);
        if (!uiState.movingSource && fStatus.unshifted.length > 0) {
          return {
            mode: 'move_src',
            tx: fStatus.unshifted[0].fromX,
            ty: fStatus.unshifted[0].fromY,
            allowAnyInSet: (x, y) => fStatus.unshifted.some((u) => u.fromX === x && u.fromY === y),
            hint: '우하단 철조망·게이트 줄의 시설을 클릭해 선택하세요.'
          };
        }
        if (uiState.movingSource) {
          const match = fStatus.unshifted.find((u) => u.fromX === uiState.movingSource.tx && u.fromY === uiState.movingSource.ty);
          if (match) {
            return {
              mode: 'move_dest',
              tx: match.toX,
              ty: match.toY,
              keepMoveMode: fStatus.unshifted.length > 1,
              hint: '선택한 시설의 바로 우하단 옆 칸을 클릭해 이동하세요.'
            };
          }
        }
      }
      if (idx === 1 && uiState.mode === 'build' && uiState.selectedItemId === 'barricade_wall') {
        const fStatus = getW5FenceShiftStatus(st);
        if (fStatus.gaps.length > 0) {
          return {
            mode: 'build_dest',
            itemId: 'barricade_wall',
            tx: fStatus.gaps[0].tx,
            ty: fStatus.gaps[0].ty,
            allowAnyInSet: (x, y) => fStatus.gaps.some((g) => g.tx === x && g.ty === y),
            keepBuildMode: fStatus.gaps.length > 1,
            hint: '벌어진 양옆 철조망 빈 틈을 클릭해 연결하세요.'
          };
        }
      }
    }
    return null;
  }

  function isNightTourActive() {
    return !!(activeBriefingState.nightTourMode && isWaveBriefingPanelOpen());
  }

  function evaluateTutorialProgress() {
    const b = activeBriefingState.briefing;
    const st = ZS.Game && ZS.Game.state;
    if (!b || !b.isTutorial || !st || !isWaveBriefingPanelOpen()) return false;
    if (b.isNightTour) return false;

    const changes = Array.isArray(b.changes) ? b.changes : [];
    const done = new Set();
    const base = activeBriefingState.baselines || { fieldTents: 0, labs: 0, researchers: 0 };
    const jobs = st.jobs || { combat: 0, research: 0, prod: 0 };
    const HQ = (ZS.DATA && ZS.DATA.HQ_POS) || { x: 13, y: 13 };

    if (b.tutorialWave === 1) {
      const botPost = st.structGrid[HQ.y + 1] && st.structGrid[HQ.y + 1][HQ.x + 1];
      const botHasPost = !!(botPost && botPost.id === 'shotgun_post');
      const jobsExact = jobs.combat === 2 && jobs.prod === 2 && jobs.research === 2;
      const tourDone = !!(st.onboarding && st.onboarding.seenW1NightTour) || st.phase === 'night';
      if (activeBriefingState.manualDone.has(0)) done.add(0);
      if (activeBriefingState.manualDone.has(1)) done.add(1);
      if (botHasPost) done.add(2);
      if (botHasPost && jobsExact) done.add(3);
      if (tourDone) done.add(4);
    } else if (b.tutorialWave === 2) {
      if (activeBriefingState.manualDone.has(0)) done.add(0);
      const tentSpot = st.structGrid[HQ.y] && st.structGrid[HQ.y][HQ.x - 1];
      const hasBarracks = !!(tentSpot && tentSpot.id === 'field_tent') || countStructuresById(st, 'field_tent') >= (base.fieldTents || 0) + 1;
      const bunkerSpot = st.structGrid[HQ.y] && st.structGrid[HQ.y][HQ.x + 1];
      const hasBunker = !!(bunkerSpot && bunkerSpot.id === 'rifle_bunker') || countStructuresById(st, 'rifle_bunker') >= (base.bunkers || 0) + 1;
      if (hasBarracks) done.add(1);
      if (hasBunker) done.add(2);
      if (hasBunker && (jobs.combat || 0) >= 4) done.add(3);
    } else if (b.tutorialWave === 3) {
      const labOk = countStructuresById(st, 'research_lab') >= (base.labs || 0) + 1;
      const targetR = Math.min((st.jobCaps && st.jobCaps.research) || 4, 4);
      if (countStructuresById(st, 'field_tent') >= (base.fieldTents || 0) + 1) done.add(0);
      if (labOk) done.add(1);
      if (labOk && (jobs.research || 0) >= targetR) done.add(2);
    } else if (b.tutorialWave === 4) {
      const hasSniperTech = !!(ZS.Game && ZS.Game.getTechLevel && ZS.Game.getTechLevel('inf_sniper') > 0);
      const hasWorkshopTech = !!(ZS.Game && ZS.Game.getTechLevel && ZS.Game.getTechLevel('inf_workshop') > 0);
      const sniperSpot = st.structGrid[HQ.y + 1] && st.structGrid[HQ.y + 1][HQ.x];
      const sniperBuilt = !!(sniperSpot && sniperSpot.id === 'sniper_tower') || countStructuresById(st, 'sniper_tower') >= (base.snipers || 0) + 1;
      const workshopSpot = st.structGrid[HQ.y + 1] && st.structGrid[HQ.y + 1][HQ.x - 1];
      const workshopBuilt = !!(workshopSpot && workshopSpot.id === 'supply_workshop') || countStructuresById(st, 'supply_workshop') >= (base.workshops || 0) + 1;
      if (hasSniperTech) done.add(0);
      if (sniperBuilt) done.add(1);
      if (hasWorkshopTech) done.add(2);
      if (activeBriefingState.manualDone.has(3) || workshopBuilt) done.add(3);
      if (workshopBuilt) done.add(4);
      if (sniperBuilt && workshopBuilt && (jobs.combat || 0) >= 5 && (jobs.prod || 0) >= 3) done.add(5);
    } else if (b.tutorialWave === 5) {
      const fStatus = getW5FenceShiftStatus(st);
      const rowShifted = fStatus.unshifted.length === 0 && fStatus.shiftedCount >= 1;
      if (rowShifted) done.add(0);
      if (rowShifted && fStatus.gaps.length === 0) done.add(1);
    }

    activeBriefingState.completedSteps = done;
    let firstIncomplete = -1;
    for (let i = 0; i < changes.length; i++) {
      if (!done.has(i)) {
        firstIncomplete = i;
        break;
      }
    }
    activeBriefingState.activeIndex = firstIncomplete;
    activeBriefingState.moveStage = b.tutorialWave === 1 && firstIncomplete === 0
      ? (uiState.mode !== 'move' ? 0 : uiState.movingSource ? 2 : 1)
      : 0;
    return true;
  }

  function onTutorialStateChanged() {
    if (!isWaveBriefingPanelOpen()) {
      refreshBriefingCallout();
      return;
    }
    if (evaluateTutorialProgress()) {
      applyBriefingCardStates();
    }
    refreshBriefingCallout();
  }

  function markTutorialStepAck(stepId) {
    const b = activeBriefingState.briefing;
    if (!b || !b.isTutorial || !isWaveBriefingPanelOpen()) return false;
    const changes = Array.isArray(b.changes) ? b.changes : [];
    const idx = changes.findIndex((c) => c && c.id === stepId);
    if (idx < 0) return false;
    activeBriefingState.manualDone.add(idx);
    onTutorialStateChanged();
    return true;
  }

  function notifyTutorialCameraZoom() {
    const b = activeBriefingState.briefing;
    if (!b || !b.isTutorial || b.tutorialWave !== 1 || !isWaveBriefingPanelOpen()) return false;
    if (activeBriefingState.completedSteps.has(0)) return false;
    return markTutorialStepAck('w1_camera_zoom');
  }

  function notifyTutorialCameraPan(dx, dy) {
    const b = activeBriefingState.briefing;
    if (!b || !b.isTutorial || b.tutorialWave !== 1 || !isWaveBriefingPanelOpen()) return false;
    if (!activeBriefingState.completedSteps.has(0) || activeBriefingState.completedSteps.has(1)) return false;
    activeBriefingState.panDist = (activeBriefingState.panDist || 0) + Math.hypot(dx || 0, dy || 0);
    if (activeBriefingState.panDist >= 20) {
      return markTutorialStepAck('w1_camera_pan');
    }
    return false;
  }

  function hideBriefingCallout() {
    const el = document.getElementById('briefing-callout');
    if (el) el.classList.add('hidden');
  }

  function findMoveDemoIndex() {
    const b = activeBriefingState.briefing;
    if (!b || !isWaveBriefingPanelOpen()) return -1;
    const changes = Array.isArray(b.changes) ? b.changes : [];
    for (let i = 0; i < changes.length; i++) {
      if (changes[i] && (changes[i].scenario === 'move_demo' || changes[i].scenario === 'w1_move') && !activeBriefingState.completedSteps.has(i)) {
        return i;
      }
    }
    return -1;
  }

  function findDemoMoveSource(st) {
    if (!st || !st.structGrid || !ZS.DATA) return null;
    const HQ = ZS.DATA.HQ_POS || { x: 13, y: 13 };
    const N = ZS.DATA.GRID_SIZE || 26;
    const starterY = HQ.y - 1;
    if (starterY > 0 && st.structGrid[starterY] && st.structGrid[starterY][HQ.x] && st.structGrid[starterY][HQ.x].id !== 'command_hq') {
      return { tx: HQ.x, ty: starterY };
    }
    let best = null;
    let bestDist = 9999;
    for (let y = 1; y < N - 1; y++) {
      for (let x = 1; x < N - 1; x++) {
        const s = st.structGrid[y] && st.structGrid[y][x];
        if (!s || s.id === 'command_hq') continue;
        const d = Math.abs(x - HQ.x) + Math.abs(y - HQ.y);
        if (d < bestDist) {
          bestDist = d;
          best = { tx: x, ty: y };
        }
      }
    }
    return best;
  }

  function findDemoMoveDest(st, fromX, fromY) {
    if (!st || !st.structGrid || !ZS.DATA) return null;
    const HQ = ZS.DATA.HQ_POS || { x: 13, y: 13 };
    const N = ZS.DATA.GRID_SIZE || 26;
    const candidates = [
      [-1, -1], [-1, 0], [1, 0], [0, 1], [1, -1], [-1, 1], [1, 1],
      [0, -2], [-2, 0], [2, 0], [0, 2], [-1, -2], [1, -2]
    ];
    for (let i = 0; i < candidates.length; i++) {
      const tx = HQ.x + candidates[i][0];
      const ty = HQ.y + candidates[i][1];
      if (tx < 2 || ty < 2 || tx >= N - 2 || ty >= N - 2) continue;
      if (tx === fromX && ty === fromY) continue;
      if (st.structGrid[ty] && st.structGrid[ty][tx]) continue;
      const tCell = ZS.Game.getTerrainAt ? ZS.Game.getTerrainAt(tx, ty) : null;
      if (tCell && (tCell.kind === 'rock' || tCell.kind === 'ramp')) continue;
      return { tx, ty };
    }
    return null;
  }

  function projectCanvasTileRect(tx, ty, zPx, w, h) {
    if (!ZS.Iso || !ZS.Iso.gridToScreen) return null;
    const canvas = document.getElementById('game-canvas');
    if (!canvas) return null;
    const cRect = canvas.getBoundingClientRect();
    const pt = ZS.Iso.gridToScreen(tx + 0.5, ty + 0.5, zPx || 0);
    if (!pt || !Number.isFinite(pt.x) || !Number.isFinite(pt.y)) return null;
    const sx = cRect.left + pt.x;
    const sy = cRect.top + pt.y;
    const bw = w || 54;
    const bh = h || 44;
    return {
      left: sx - bw / 2,
      top: sy - bh / 2,
      right: sx + bw / 2,
      bottom: sy + bh / 2,
      width: bw,
      height: bh,
      sx,
      sy
    };
  }

  function applyBriefingCardStates() {
    const panel = document.getElementById('wave-briefing-panel');
    if (!panel) return;
    const b = activeBriefingState.briefing;
    const changes = b && Array.isArray(b.changes) ? b.changes : [];
    panel.querySelectorAll('.wb-item-card').forEach((cardEl) => {
      const idx = Number(cardEl.getAttribute('data-wb-idx'));
      const isDone = activeBriefingState.completedSteps.has(idx);
      const isActive = idx === activeBriefingState.activeIndex;
      cardEl.classList.toggle('is-done', isDone);
      cardEl.classList.toggle('is-active', isActive);
      const titleRow = cardEl.querySelector('.wb-item-title-row');
      const c = changes[idx];
      if (titleRow) {
        let nextBtn = titleRow.querySelector('.wb-step-next-btn');
        if (c && c.explainOnly && !b.isNightTour && isActive && !isDone) {
          if (!nextBtn) {
            nextBtn = document.createElement('button');
            nextBtn.type = 'button';
            nextBtn.className = 'wb-step-next-btn';
            nextBtn.textContent = '확인 ›';
            nextBtn.addEventListener('click', (ev) => {
              ev.stopPropagation();
              activeBriefingState.manualDone.add(idx);
              onTutorialStateChanged();
            });
            titleRow.appendChild(nextBtn);
          }
        } else if (nextBtn) {
          nextBtn.remove();
        }

        let chip = titleRow.querySelector('.wb-done-chip');
        if (isDone && !chip) {
          chip = document.createElement('span');
          chip.className = 'wb-done-chip';
          chip.textContent = '완료';
          titleRow.appendChild(chip);
        } else if (!isDone && chip) {
          chip.remove();
        }
      }
      if (c && (c.scenario === 'move_demo' || c.scenario === 'w1_move')) {
        const curStage = isDone ? 3 : (activeBriefingState.moveStage || 0);
        cardEl.querySelectorAll('.wb-flow-step').forEach((stepEl) => {
          const sIdx = Number(stepEl.getAttribute('data-flow-idx'));
          stepEl.classList.toggle('is-done', sIdx < curStage);
          stepEl.classList.toggle('is-current', !isDone && sIdx === curStage);
        });
      } else if (c && c.scenario === 'w1_build_post') {
        const curBuildStage = isDone ? 2 : (uiState.mode === 'build' && uiState.selectedItemId === 'shotgun_post' ? 1 : 0);
        cardEl.querySelectorAll('.wb-flow-step').forEach((stepEl) => {
          const sIdx = Number(stepEl.getAttribute('data-flow-idx'));
          stepEl.classList.toggle('is-done', sIdx < curBuildStage);
          stepEl.classList.toggle('is-current', !isDone && sIdx === curBuildStage);
        });
      } else if (c && (c.scenario === 'w2_build_barracks' || c.scenario === 'w3_build_barracks')) {
        const curBuildStage = isDone ? 2 : (uiState.mode === 'build' && uiState.selectedItemId === 'field_tent' ? 1 : 0);
        cardEl.querySelectorAll('.wb-flow-step').forEach((stepEl) => {
          const sIdx = Number(stepEl.getAttribute('data-flow-idx'));
          stepEl.classList.toggle('is-done', sIdx < curBuildStage);
          stepEl.classList.toggle('is-current', !isDone && sIdx === curBuildStage);
        });
      } else if (c && c.scenario === 'w2_build_bunker') {
        const curBuildStage = isDone ? 2 : (uiState.mode === 'build' && uiState.selectedItemId === 'rifle_bunker' ? 1 : 0);
        cardEl.querySelectorAll('.wb-flow-step').forEach((stepEl) => {
          const sIdx = Number(stepEl.getAttribute('data-flow-idx'));
          stepEl.classList.toggle('is-done', sIdx < curBuildStage);
          stepEl.classList.toggle('is-current', !isDone && sIdx === curBuildStage);
        });
      } else if (c && c.scenario === 'w3_build_lab') {
        const curBuildStage = isDone ? 2 : (uiState.mode === 'build' && uiState.selectedItemId === 'research_lab' ? 1 : 0);
        cardEl.querySelectorAll('.wb-flow-step').forEach((stepEl) => {
          const sIdx = Number(stepEl.getAttribute('data-flow-idx'));
          stepEl.classList.toggle('is-done', sIdx < curBuildStage);
          stepEl.classList.toggle('is-current', !isDone && sIdx === curBuildStage);
        });
      } else if (c && c.scenario === 'w4_build_sniper') {
        const curBuildStage = isDone ? 2 : (uiState.mode === 'build' && uiState.selectedItemId === 'sniper_tower' ? 1 : 0);
        cardEl.querySelectorAll('.wb-flow-step').forEach((stepEl) => {
          const sIdx = Number(stepEl.getAttribute('data-flow-idx'));
          stepEl.classList.toggle('is-done', sIdx < curBuildStage);
          stepEl.classList.toggle('is-current', !isDone && sIdx === curBuildStage);
        });
      } else if (c && c.scenario === 'w4_build_workshop') {
        const curBuildStage = isDone ? 2 : (uiState.mode === 'build' && uiState.selectedItemId === 'supply_workshop' ? 1 : 0);
        cardEl.querySelectorAll('.wb-flow-step').forEach((stepEl) => {
          const sIdx = Number(stepEl.getAttribute('data-flow-idx'));
          stepEl.classList.toggle('is-done', sIdx < curBuildStage);
          stepEl.classList.toggle('is-current', !isDone && sIdx === curBuildStage);
        });
      } else if (c && c.scenario === 'w5_shift_fence') {
        const curStage = isDone ? 3 : (uiState.mode !== 'move' ? 0 : uiState.movingSource ? 2 : 1);
        cardEl.querySelectorAll('.wb-flow-step').forEach((stepEl) => {
          const sIdx = Number(stepEl.getAttribute('data-flow-idx'));
          stepEl.classList.toggle('is-done', sIdx < curStage);
          stepEl.classList.toggle('is-current', !isDone && sIdx === curStage);
        });
      } else if (c && c.scenario === 'w5_seal_fence_gaps') {
        const curStage = isDone ? 2 : (uiState.mode === 'build' && uiState.selectedItemId === 'barricade_wall' ? 1 : 0);
        cardEl.querySelectorAll('.wb-flow-step').forEach((stepEl) => {
          const sIdx = Number(stepEl.getAttribute('data-flow-idx'));
          stepEl.classList.toggle('is-done', sIdx < curStage);
          stepEl.classList.toggle('is-current', !isDone && sIdx === curStage);
        });
      }
    });
  }

  function markBriefingStepCompleted(idx) {
    const b = activeBriefingState.briefing;
    if (!b || !isWaveBriefingPanelOpen()) return false;
    const changes = Array.isArray(b.changes) ? b.changes : [];
    if (idx < 0 || idx >= changes.length) return false;

    activeBriefingState.completedSteps.add(idx);
    activeBriefingState.hoverTarget = null;
    activeBriefingState.hoverAnchorEl = null;
    if (changes[idx] && (changes[idx].scenario === 'move_demo' || changes[idx].scenario === 'w1_move')) {
      activeBriefingState.moveStage = 0;
      activeBriefingState.canvasTarget = null;
    }

    if (activeBriefingState.activeIndex === idx || activeBriefingState.activeIndex < 0) {
      let nextIdx = -1;
      for (let i = idx + 1; i < changes.length; i++) {
        if (changes[i] && changes[i].target && !activeBriefingState.completedSteps.has(i)) {
          nextIdx = i;
          break;
        }
      }
      if (nextIdx < 0) {
        for (let i = 0; i < changes.length; i++) {
          if (changes[i] && changes[i].target && !activeBriefingState.completedSteps.has(i)) {
            nextIdx = i;
            break;
          }
        }
      }
      activeBriefingState.activeIndex = nextIdx;
    }

    applyBriefingCardStates();
    requestAnimationFrame(() => refreshBriefingCallout());
    return true;
  }

  function completeBriefingStepBySelector(selector) {
    const b = activeBriefingState.briefing;
    if (!b || b.isTutorial || !selector || !isWaveBriefingPanelOpen()) return false;
    const changes = Array.isArray(b.changes) ? b.changes : [];
    for (let i = 0; i < changes.length; i++) {
      const ch = changes[i];
      const tgt = ch && ch.target;
      if (!tgt || activeBriefingState.completedSteps.has(i)) continue;
      if (ch.scenario === 'move_demo' || ch.scenario === 'w1_move') continue;
      if (tgt.selector === selector || tgt.matchSelector === selector) {
        return markBriefingStepCompleted(i);
      }
    }
    return false;
  }

  function ensureBriefingTargetTracker() {
    if (activeBriefingState.trackerBound) return;
    activeBriefingState.trackerBound = true;
    document.addEventListener(
      'click',
      (e) => {
        const b = activeBriefingState.briefing;
        if (!b || b.isTutorial || !isWaveBriefingPanelOpen()) return;
        const rawTarget = e.target && e.target.nodeType === 1 ? e.target : null;
        if (!rawTarget || rawTarget.closest('#wave-briefing-panel')) return;
        const changes = Array.isArray(b.changes) ? b.changes : [];
        for (let i = 0; i < changes.length; i++) {
          const ch = changes[i];
          const tgt = ch && ch.target;
          if (!tgt || activeBriefingState.completedSteps.has(i)) continue;
          if (ch.scenario === 'move_demo' || ch.scenario === 'w1_move') continue;
          const matchSel = tgt.matchSelector || tgt.selector;
          if (matchSel && rawTarget.closest(matchSel)) {
            markBriefingStepCompleted(i);
            break;
          }
        }
      },
      true
    );
  }

  function isAnyBlockingModalOpen(allowPopModal, allowTraderModal, allowTechModal) {
    if (uiState.mainMenuOpen || isWaveReportModalOpen()) return true;
    const modalIds = ['guide-modal', 'division-modal', 'confirm-modal', 'gameover-modal'];
    if (!allowTechModal) modalIds.unshift('tech-modal');
    if (!allowTraderModal) modalIds.unshift('trader-modal');
    if (!allowPopModal) modalIds.unshift('pop-modal');
    for (let i = 0; i < modalIds.length; i++) {
      const m = document.getElementById(modalIds[i]);
      if (m && !m.classList.contains('hidden')) return true;
    }
    return false;
  }

  function resolvePopModalStepCallout(st, mode) {
    const jobs = (st && st.jobs) || { combat: 0, research: 0, prod: 0 };
    const caps = (st && st.jobCaps) || { combat: 1, research: 2, prod: 2 };
    if (mode === 'w1') {
      if ((caps.combat || 0) < 2) {
        return { selector: '#btn-close-pop', label: '먼저 본부 아래쪽 초소 배치 (닫기)', side: 'left', insidePopModal: true };
      }
      if ((jobs.combat || 0) < 2) {
        return { selector: '#pop-modal .pop-step-btn.plus[data-job-role="combat"]', label: `전투 + 클릭 (${jobs.combat || 0}/2)`, side: 'top', insidePopModal: true };
      }
      if ((jobs.combat || 0) > 2) {
        return { selector: '#pop-modal .pop-step-btn.minus[data-job-role="combat"]', label: `전투 − 클릭 (${jobs.combat || 0}/2)`, side: 'top', insidePopModal: true };
      }
      if ((jobs.research || 0) < 2) {
        return { selector: '#pop-modal .pop-step-btn.plus[data-job-role="research"]', label: `연구 + 클릭 (${jobs.research || 0}/2)`, side: 'top', insidePopModal: true };
      }
      if ((jobs.research || 0) > 2) {
        return { selector: '#pop-modal .pop-step-btn.minus[data-job-role="research"]', label: `연구 − 클릭 (${jobs.research || 0}/2)`, side: 'top', insidePopModal: true };
      }
      if ((jobs.prod || 0) < 2) {
        return { selector: '#pop-modal .pop-step-btn.plus[data-job-role="prod"]', label: `생산 + 클릭 (${jobs.prod || 0}/2)`, side: 'top', insidePopModal: true };
      }
      if ((jobs.prod || 0) > 2) {
        return { selector: '#pop-modal .pop-step-btn.minus[data-job-role="prod"]', label: `생산 − 클릭 (${jobs.prod || 0}/2)`, side: 'top', insidePopModal: true };
      }
      return { selector: '#btn-close-pop', label: '2·2·2 배치 완료! 닫기', side: 'left', insidePopModal: true };
    }
    if (mode === 'w2') {
      if ((caps.combat || 0) < 4) {
        return { selector: '#btn-close-pop', label: '먼저 벙커 건설 (닫기)', side: 'left', insidePopModal: true };
      }
      if ((jobs.combat || 0) < 4) {
        return { selector: '#pop-modal .pop-step-btn.plus[data-job-role="combat"]', label: `전투 + 클릭 (${jobs.combat || 0}/4)`, side: 'top', insidePopModal: true };
      }
      return { selector: '#btn-close-pop', label: '전투 4명 배치 완료! 닫기', side: 'left', insidePopModal: true };
    }
    if (mode === 'w3') {
      const targetR = Math.min(caps.research || 4, 4);
      if ((caps.research || 0) < 4) {
        return { selector: '#btn-close-pop', label: '먼저 연구소 건설 (닫기)', side: 'left', insidePopModal: true };
      }
      if ((jobs.research || 0) < targetR) {
        const unassigned = Math.max(0, (st.agents || 0) - ((jobs.combat || 0) + (jobs.research || 0) + (jobs.prod || 0)));
        if (unassigned > 0) {
          return { selector: '#pop-modal .pop-step-btn.plus[data-job-role="research"]', label: `연구 + 클릭 (${jobs.research || 0}/${targetR})`, side: 'top', insidePopModal: true };
        }
        const freeRole = (jobs.prod || 0) > 2 ? 'prod' : 'combat';
        return { selector: `#pop-modal .pop-step-btn.minus[data-job-role="${freeRole}"]`, label: '연구 인원 확보 위해 기존 인원 − 클릭', side: 'top', insidePopModal: true };
      }
      return { selector: '#btn-close-pop', label: '연구 4명 배치 완료! 닫기', side: 'left', insidePopModal: true };
    }
    if (mode === 'w4') {
      if ((caps.combat || 0) < 5) {
        return { selector: '#btn-close-pop', label: '먼저 감시탑 건설 (닫기)', side: 'left', insidePopModal: true };
      }
      if ((caps.prod || 0) < 3) {
        return { selector: '#btn-close-pop', label: '먼저 보급소 건설 (닫기)', side: 'left', insidePopModal: true };
      }
      const unassigned = Math.max(0, (st.agents || 0) - ((jobs.combat || 0) + (jobs.research || 0) + (jobs.prod || 0)));
      if ((jobs.combat || 0) < 5) {
        if (unassigned > 0) {
          return { selector: '#pop-modal .pop-step-btn.plus[data-job-role="combat"]', label: `전투 + 클릭 (${jobs.combat || 0}/5)`, side: 'top', insidePopModal: true };
        }
        const freeRole = (jobs.prod || 0) > 2 ? 'prod' : 'research';
        return { selector: `#pop-modal .pop-step-btn.minus[data-job-role="${freeRole}"]`, label: '전투 인원 확보 위해 − 클릭', side: 'top', insidePopModal: true };
      }
      if ((jobs.prod || 0) < 3) {
        if (unassigned > 0) {
          return { selector: '#pop-modal .pop-step-btn.plus[data-job-role="prod"]', label: `생산 + 클릭 (${jobs.prod || 0}/3)`, side: 'top', insidePopModal: true };
        }
        const freeRole = (jobs.combat || 0) > 5 ? 'combat' : 'research';
        return { selector: `#pop-modal .pop-step-btn.minus[data-job-role="${freeRole}"]`, label: '생산 인원 확보 위해 − 클릭', side: 'top', insidePopModal: true };
      }
      return { selector: '#btn-close-pop', label: '인구 배치 완료! 닫기', side: 'left', insidePopModal: true };
    }
    const baseR = activeBriefingState.baselines ? (activeBriefingState.baselines.researchers || 0) : 0;
    const capR = caps.research || 2;
    const targetR = Math.min(capR, Math.max(4, baseR + 2));
    if (capR < targetR) {
      return { selector: '#btn-close-pop', label: '먼저 연구막사 건설 (닫기)', side: 'left', insidePopModal: true };
    }
    if ((jobs.research || 0) < targetR) {
      const btn = document.querySelector('#pop-modal .pop-step-btn.plus[data-job-role="research"]');
      if (btn && !btn.disabled) {
        return { selector: '#pop-modal .pop-step-btn.plus[data-job-role="research"]', label: `연구 + 클릭 (${jobs.research || 0}/${targetR})`, side: 'top', insidePopModal: true };
      }
    }
    return { selector: '#btn-close-pop', label: '연구 증원 완료! 닫기', side: 'left', insidePopModal: true };
  }

  function resolveTraderModalStepCallout() {
    if (!activeBriefingState.completedSteps.has(3)) {
      const btn = document.querySelector('#trader-modal .exchange-mult-btn[data-route="coin_to_wood"][data-mult="1"]');
      if (btn) {
        return {
          selector: '#trader-modal .exchange-mult-btn[data-route="coin_to_wood"][data-mult="1"]',
          label: '목재 ×1 클릭 (12코인 → +22목재)',
          side: 'top',
          insideTraderModal: true
        };
      }
    }
    return {
      selector: '#btn-close-trader',
      label: '목재 교환 완료! 상점 닫기',
      side: 'left',
      insideTraderModal: true
    };
  }

  function resolveTechModalStepCallout(targetTechId) {
    if (ZS.Game && ZS.Game.getTechLevel && ZS.Game.getTechLevel(targetTechId) > 0) {
      return {
        selector: '#btn-close-tech',
        label: targetTechId === 'inf_sniper' ? '감시탑 연구 완료! 닫기' : '보급소 연구 완료! 닫기',
        side: 'left',
        insideTechModal: true
      };
    }
    const selId = ZS._UI && ZS._UI.getSelectedTechId ? ZS._UI.getSelectedTechId() : null;
    if (selId !== targetTechId) {
      return {
        selector: `#tech-modal .tech-graph-node[data-tech-id="${targetTechId}"]`,
        label: targetTechId === 'inf_sniper' ? '1) 감시탑 Lv.1 클릭' : '1) 보급소 Lv.1 클릭',
        side: 'right',
        insideTechModal: true,
        techNodeId: targetTechId
      };
    }
    return {
      selector: '#btn-tech-research-exec',
      label: targetTechId === 'inf_sniper' ? '2) 연구 실행 (4 RP) 클릭' : '2) 연구 실행 (1 RP) 클릭',
      side: 'top',
      insideTechModal: true,
      techNodeId: targetTechId
    };
  }

  function resolveActiveCalloutSpec() {
    if (activeBriefingState.hoverTarget) {
      return { spec: activeBriefingState.hoverTarget, canvasInfo: null };
    }
    const b = activeBriefingState.briefing;
    const changes = b && Array.isArray(b.changes) ? b.changes : [];
    const activeChange = changes[activeBriefingState.activeIndex];
    const st = ZS.Game && ZS.Game.state;
    const popOpen = isPopModalOpenDom();
    const traderOpen = isTraderModalOpenDom();
    const techOpen = isTechModalOpenDom();
    if (!popOpen) {
      activeBriefingState.popCloseHintPending = false;
      activeBriefingState.popCloseHintMode = null;
    }
    if (!traderOpen) activeBriefingState.traderCloseHintPending = false;
    if (!techOpen) {
      activeBriefingState.techCloseHintPending = false;
      activeBriefingState.techCloseHintFor = null;
    }

    if (b && b.isTutorial && popOpen) {
      const popMode = activeChange
        ? (activeChange.scenario === 'w1_pop_assign'
            ? 'w1'
            : activeChange.scenario === 'w2_pop_assign'
            ? 'w2'
            : (activeChange.scenario === 'w3_pop_assign' || activeChange.scenario === 'w3_add_researcher')
            ? 'w3'
            : activeChange.scenario === 'w4_pop_assign'
            ? 'w4'
            : null)
        : null;
      if (popMode) {
        activeBriefingState.popCloseHintPending = true;
        activeBriefingState.popCloseHintMode = popMode;
        return { spec: resolvePopModalStepCallout(st, popMode), canvasInfo: null };
      }
      if (activeBriefingState.popCloseHintPending && activeBriefingState.popCloseHintMode) {
        return { spec: resolvePopModalStepCallout(st, activeBriefingState.popCloseHintMode), canvasInfo: null };
      }
    }
    if (b && b.isTutorial && traderOpen && b.tutorialWave === 4) {
      if (activeBriefingState.activeIndex === 3) {
        activeBriefingState.traderCloseHintPending = true;
        return { spec: resolveTraderModalStepCallout(), canvasInfo: null };
      }
      if (activeBriefingState.traderCloseHintPending) {
        return { spec: resolveTraderModalStepCallout(), canvasInfo: null };
      }
    }
    if (b && b.isTutorial && techOpen && b.tutorialWave === 4) {
      if (activeBriefingState.activeIndex === 0) {
        activeBriefingState.techCloseHintPending = true;
        activeBriefingState.techCloseHintFor = 'inf_sniper';
        return { spec: resolveTechModalStepCallout('inf_sniper'), canvasInfo: null };
      }
      if (activeBriefingState.activeIndex === 2) {
        activeBriefingState.techCloseHintPending = true;
        activeBriefingState.techCloseHintFor = 'inf_workshop';
        return { spec: resolveTechModalStepCallout('inf_workshop'), canvasInfo: null };
      }
      if (activeBriefingState.techCloseHintPending && activeBriefingState.techCloseHintFor) {
        return { spec: resolveTechModalStepCallout(activeBriefingState.techCloseHintFor), canvasInfo: null };
      }
    }

    if (!activeChange) return { spec: null, canvasInfo: null };

    if (activeChange.scenario === 'w1_camera_zoom') {
      return {
        spec: { centerHint: true, label: '카메라 조작: 마우스 휠을 위·아래로 굴려 확대·축소하세요', side: 'bottom' },
        canvasInfo: null
      };
    }

    if (activeChange.scenario === 'w1_camera_pan') {
      return {
        spec: { centerHint: true, label: '카메라 조작: 빈 땅 드래그(또는 WASD)로 화면을 이동하세요', side: 'bottom' },
        canvasInfo: null
      };
    }

    if (activeChange.scenario === 'w1_build_post') {
      const HQ = (ZS.DATA && ZS.DATA.HQ_POS) || { x: 13, y: 13 };
      if (uiState.mode === 'build' && uiState.selectedItemId === 'shotgun_post') {
        const rect = projectCanvasTileRect(HQ.x + 1, HQ.y + 1, 0, 56, 36);
        if (rect) {
          return {
            spec: { label: '2) 본부 아래쪽에 초소 배치', side: 'top' },
            canvasInfo: { tx: HQ.x + 1, ty: HQ.y + 1, zPx: 0, w: 56, h: 36, rect }
          };
        }
      }
      if (uiState.activeCategory !== 'attack') {
        return { spec: { selector: '#category-tabs [data-cat="attack"]', label: '공격 탭 클릭', side: 'top' }, canvasInfo: null };
      }
      return { spec: { selector: '#item-cards [data-item-id="shotgun_post"]', label: '1) 초소 선택', side: 'top', scrollCard: true }, canvasInfo: null };
    }

    if (activeChange.scenario === 'w1_pop_assign' || activeChange.scenario === 'w2_pop_assign' || activeChange.scenario === 'w3_pop_assign' || activeChange.scenario === 'w4_pop_assign') {
      return { spec: { selector: '#btn-open-pop', label: '인구 배치 [P] 열기', side: 'bottom' }, canvasInfo: null };
    }

    if (activeChange.scenario === 'w2_repair_all') {
      const repInfo = ZS.Game && ZS.Game.getRepairAllInfo ? ZS.Game.getRepairAllInfo() : { needed: false };
      return {
        spec: {
          selector: '#btn-repair-all',
          label: repInfo.needed ? '일괄 수리 버튼 클릭' : '일괄 정비 확인 ([확인 ›] 클릭)',
          side: 'top'
        },
        canvasInfo: null
      };
    }

    if (activeChange.scenario === 'w2_build_barracks' || activeChange.scenario === 'w3_build_barracks') {
      const HQ = (ZS.DATA && ZS.DATA.HQ_POS) || { x: 13, y: 13 };
      if (uiState.mode === 'build' && uiState.selectedItemId === 'field_tent') {
        const prefValid =
          activeChange.scenario === 'w2_build_barracks' &&
          ZS.Game &&
          ZS.Game.canPlaceItem &&
          ZS.Game.canPlaceItem('field_tent', HQ.x - 1, HQ.y).ok;
        const tile = prefValid ? { tx: HQ.x - 1, ty: HQ.y } : findTutorialEmptyTile(st, 'field_tent');
        if (tile) {
          const rect = projectCanvasTileRect(tile.tx, tile.ty, 0, 56, 36);
          if (rect) {
            return {
              spec: {
                label: activeChange.scenario === 'w2_build_barracks' ? '2) 본부 왼쪽 위에 막사 건설' : '2) 방벽 안쪽 빈 땅에 막사 건설',
                side: 'top'
              },
              canvasInfo: { tx: tile.tx, ty: tile.ty, zPx: 0, w: 56, h: 36, rect }
            };
          }
        }
      }
      if (uiState.activeCategory !== 'infra') {
        return { spec: { selector: '#category-tabs [data-cat="infra"]', label: '1) 건설 탭 클릭', side: 'top' }, canvasInfo: null };
      }
      return { spec: { selector: '#item-cards [data-item-id="field_tent"]', label: '막사 선택', side: 'top', scrollCard: true }, canvasInfo: null };
    }

    if (activeChange.scenario === 'w2_build_bunker') {
      const HQ = (ZS.DATA && ZS.DATA.HQ_POS) || { x: 13, y: 13 };
      if (uiState.mode === 'build' && uiState.selectedItemId === 'rifle_bunker') {
        const prefValid =
          ZS.Game && ZS.Game.canPlaceItem && ZS.Game.canPlaceItem('rifle_bunker', HQ.x + 1, HQ.y).ok;
        const tile = prefValid ? { tx: HQ.x + 1, ty: HQ.y } : findTutorialEmptyTile(st, 'rifle_bunker');
        if (tile) {
          const rect = projectCanvasTileRect(tile.tx, tile.ty, 0, 56, 40);
          if (rect) {
            return {
              spec: { label: '2) 본부와 게이트 사이에 벙커 건설', side: 'top' },
              canvasInfo: { tx: tile.tx, ty: tile.ty, zPx: 0, w: 56, h: 40, rect }
            };
          }
        }
      }
      if (uiState.activeCategory !== 'attack') {
        return { spec: { selector: '#category-tabs [data-cat="attack"]', label: '1) 공격 탭 클릭', side: 'top' }, canvasInfo: null };
      }
      return { spec: { selector: '#item-cards [data-item-id="rifle_bunker"]', label: '벙커 선택', side: 'top', scrollCard: true }, canvasInfo: null };
    }

    if (activeChange.scenario === 'w3_build_lab') {
      if (uiState.mode === 'build' && uiState.selectedItemId === 'research_lab') {
        const tile = findTutorialEmptyTile(st, 'research_lab');
        if (tile) {
          const rect = projectCanvasTileRect(tile.tx, tile.ty, 0, 56, 36);
          if (rect) {
            return {
              spec: { label: '2) 방벽 안쪽 빈 땅에 연구소 건설', side: 'top' },
              canvasInfo: { tx: tile.tx, ty: tile.ty, zPx: 0, w: 56, h: 36, rect }
            };
          }
        }
      }
      if (uiState.activeCategory !== 'infra') {
        return { spec: { selector: '#category-tabs [data-cat="infra"]', label: '1) 건설 탭 클릭', side: 'top' }, canvasInfo: null };
      }
      return { spec: { selector: '#item-cards [data-item-id="research_lab"]', label: '연구소 선택', side: 'top' }, canvasInfo: null };
    }

    if (activeChange.scenario === 'w4_trade_wood') {
      if (!isTraderModalOpenDom()) {
        return { spec: { selector: '#btn-trader', label: '보급 상점 열기', side: 'bottom' }, canvasInfo: null };
      }
      return { spec: resolveTraderModalStepCallout(), canvasInfo: null };
    }

    if (activeChange.scenario === 'w3_build_bunker') {
      if (uiState.mode === 'build' && uiState.selectedItemId === 'rifle_bunker') {
        const tile = findTutorialEmptyTile(st, 'rifle_bunker');
        if (tile) {
          const rect = projectCanvasTileRect(tile.tx, tile.ty, 0, 56, 40);
          if (rect) {
            return {
              spec: { label: '2) 방벽 안쪽 빈 땅에 벙커 건설', side: 'top' },
              canvasInfo: { tx: tile.tx, ty: tile.ty, zPx: 0, w: 56, h: 40, rect }
            };
          }
        }
      }
      if (uiState.activeCategory !== 'attack') {
        return { spec: { selector: '#category-tabs [data-cat="attack"]', label: '1) 공격 탭 클릭', side: 'top' }, canvasInfo: null };
      }
      return { spec: { selector: '#item-cards [data-item-id="rifle_bunker"]', label: '벙커 선택', side: 'top' }, canvasInfo: null };
    }

    if (activeChange.scenario === 'w4_tech_sniper') {
      if (!isTechModalOpenDom()) {
        return { spec: { selector: '#btn-open-tech', label: '방어선 연구 [T] 열기', side: 'bottom' }, canvasInfo: null };
      }
      return { spec: resolveTechModalStepCallout('inf_sniper'), canvasInfo: null };
    }

    if (activeChange.scenario === 'w4_build_sniper') {
      const HQ = (ZS.DATA && ZS.DATA.HQ_POS) || { x: 13, y: 13 };
      if (uiState.mode === 'build' && uiState.selectedItemId === 'sniper_tower') {
        const prefValid =
          ZS.Game && ZS.Game.canPlaceItem && ZS.Game.canPlaceItem('sniper_tower', HQ.x, HQ.y + 1).ok;
        const tile = prefValid ? { tx: HQ.x, ty: HQ.y + 1 } : findTutorialEmptyTile(st, 'sniper_tower');
        if (tile) {
          const rect = projectCanvasTileRect(tile.tx, tile.ty, 0, 56, 46);
          if (rect) {
            return {
              spec: { label: '2) 본부 좌하단에 감시탑 건설', side: 'top' },
              canvasInfo: { tx: tile.tx, ty: tile.ty, zPx: 0, w: 56, h: 46, rect }
            };
          }
        }
      }
      if (uiState.activeCategory !== 'attack') {
        return { spec: { selector: '#category-tabs [data-cat="attack"]', label: '1) 공격 탭 클릭', side: 'top' }, canvasInfo: null };
      }
      return { spec: { selector: '#item-cards [data-item-id="sniper_tower"]', label: '감시탑 선택', side: 'top', scrollCard: true }, canvasInfo: null };
    }

    if (activeChange.scenario === 'w4_tech_workshop') {
      if (!isTechModalOpenDom()) {
        return { spec: { selector: '#btn-open-tech', label: '방어선 연구 [T] 열기', side: 'bottom' }, canvasInfo: null };
      }
      return { spec: resolveTechModalStepCallout('inf_workshop'), canvasInfo: null };
    }

    if (activeChange.scenario === 'w4_build_workshop') {
      const HQ = (ZS.DATA && ZS.DATA.HQ_POS) || { x: 13, y: 13 };
      if (uiState.mode === 'build' && uiState.selectedItemId === 'supply_workshop') {
        const prefValid =
          ZS.Game && ZS.Game.canPlaceItem && ZS.Game.canPlaceItem('supply_workshop', HQ.x - 1, HQ.y + 1).ok;
        const tile = prefValid ? { tx: HQ.x - 1, ty: HQ.y + 1 } : findTutorialEmptyTile(st, 'supply_workshop');
        if (tile) {
          const rect = projectCanvasTileRect(tile.tx, tile.ty, 0, 56, 38);
          if (rect) {
            return {
              spec: { label: '2) 본부 왼쪽에 보급소 건설', side: 'top' },
              canvasInfo: { tx: tile.tx, ty: tile.ty, zPx: 0, w: 56, h: 38, rect }
            };
          }
        }
      }
      if (uiState.activeCategory !== 'infra') {
        return { spec: { selector: '#category-tabs [data-cat="infra"]', label: '1) 건설 탭 클릭', side: 'top' }, canvasInfo: null };
      }
      return { spec: { selector: '#item-cards [data-item-id="supply_workshop"]', label: '보급소 선택', side: 'top', scrollCard: true }, canvasInfo: null };
    }

    if (activeChange.scenario === 'w5_shift_fence') {
      const fStatus = getW5FenceShiftStatus(st);
      if (uiState.mode !== 'move') {
        return { spec: { selector: '#tool-move', label: '1) 무료 이동 [M] 클릭', side: 'top' }, canvasInfo: null };
      }
      if (!uiState.movingSource && fStatus.unshifted.length > 0) {
        const nextU = fStatus.unshifted[0];
        const movedIdx = Math.min(5, 5 - fStatus.unshifted.length + 1);
        const nameLbl = nextU.id === 'tactical_gate' ? '게이트' : '철조망';
        const rect = projectCanvasTileRect(nextU.fromX, nextU.fromY, 6, 56, 40);
        if (rect) {
          return {
            spec: { label: `2) ${nameLbl} 클릭 (${movedIdx}/5)`, side: 'top' },
            canvasInfo: { tx: nextU.fromX, ty: nextU.fromY, zPx: 6, w: 56, h: 40, rect }
          };
        }
      }
      if (uiState.movingSource) {
        const match = fStatus.unshifted.find((u) => u.fromX === uiState.movingSource.tx && u.fromY === uiState.movingSource.ty) || fStatus.unshifted[0];
        if (match) {
          const rect = projectCanvasTileRect(match.toX, match.toY, 0, 56, 36);
          if (rect) {
            return {
              spec: { label: '3) 우하단 바로 옆 칸 클릭', side: 'top' },
              canvasInfo: { tx: match.toX, ty: match.toY, zPx: 0, w: 56, h: 36, rect }
            };
          }
        }
      }
      return { spec: { selector: '#tool-move', label: '무료 이동 [M] 진행', side: 'top' }, canvasInfo: null };
    }

    if (activeChange.scenario === 'w5_seal_fence_gaps') {
      const fStatus = getW5FenceShiftStatus(st);
      if (uiState.mode === 'build' && uiState.selectedItemId === 'barricade_wall' && fStatus.gaps.length > 0) {
        const g0 = fStatus.gaps[0];
        const rect = projectCanvasTileRect(g0.tx, g0.ty, 0, 56, 36);
        if (rect) {
          return {
            spec: { label: '2) 빈 틈에 철조망 설치', side: 'top' },
            canvasInfo: { tx: g0.tx, ty: g0.ty, zPx: 0, w: 56, h: 36, rect }
          };
        }
      }
      if (uiState.activeCategory !== 'defense') {
        return { spec: { selector: '#category-tabs [data-cat="defense"]', label: '1) 방어 탭 클릭', side: 'top' }, canvasInfo: null };
      }
      return { spec: { selector: '#item-cards [data-item-id="barricade_wall"]', label: '방벽(철조망) 선택', side: 'top', scrollCard: true }, canvasInfo: null };
    }

    if (activeChange.scenario === 'w2_recon') {
      if (!uiState.reconOpen) {
        return { spec: { selector: '#btn-toggle-recon', label: '1) 정찰 레이더 열기', side: 'bottom' }, canvasInfo: null };
      }
      return { spec: { selector: '#btn-toggle-recon-paths', label: '2) 경로선 ON/OFF 클릭', side: 'left' }, canvasInfo: null };
    }

    if (activeChange.scenario === 'move_demo' && activeBriefingState.moveStage > 0) {
      if (activeBriefingState.moveStage === 1) {
        const src = findDemoMoveSource(st);
        if (src) {
          const rect = projectCanvasTileRect(src.tx, src.ty, 8, 58, 48);
          if (rect) {
            return {
              spec: { label: '2) 옮길 시설 클릭', side: 'top' },
              canvasInfo: { tx: src.tx, ty: src.ty, zPx: 8, w: 58, h: 48, rect }
            };
          }
        }
      } else if (activeBriefingState.moveStage === 2) {
        const src = uiState.movingSource || findDemoMoveSource(st);
        const dest = src ? findDemoMoveDest(st, src.tx, src.ty) : null;
        if (dest) {
          const rect = projectCanvasTileRect(dest.tx, dest.ty, 0, 56, 36);
          if (rect) {
            return {
              spec: { label: '3) 빈 칸에 배치', side: 'top' },
              canvasInfo: { tx: dest.tx, ty: dest.ty, zPx: 0, w: 56, h: 36, rect }
            };
          }
        }
      }
    }

    return { spec: activeChange.target || null, canvasInfo: null };
  }

  function refreshBriefingCallout() {
    const panel = document.getElementById('wave-briefing-panel');
    const callout = document.getElementById('briefing-callout');
    if (!panel || !callout || panel.classList.contains('hidden') || !activeBriefingState.briefing) {
      activeBriefingState.canvasTarget = null;
      activeBriefingState.popCloseHintPending = false;
      activeBriefingState.traderCloseHintPending = false;
      activeBriefingState.techCloseHintPending = false;
      activeBriefingState.techCloseHintFor = null;
      hideBriefingCallout();
      return;
    }

    const popOpen = isPopModalOpenDom();
    const traderOpen = isTraderModalOpenDom();
    const techOpen = isTechModalOpenDom();
    if (!popOpen) activeBriefingState.popCloseHintPending = false;
    if (!traderOpen) activeBriefingState.traderCloseHintPending = false;
    if (!techOpen) {
      activeBriefingState.techCloseHintPending = false;
      activeBriefingState.techCloseHintFor = null;
    }
    if (isAnyBlockingModalOpen(popOpen, traderOpen, techOpen)) {
      activeBriefingState.canvasTarget = null;
      hideBriefingCallout();
      return;
    }

    if (activeBriefingState.activeIndex < 0 && !activeBriefingState.hoverTarget && !popOpen && !traderOpen && !techOpen) {
      activeBriefingState.canvasTarget = null;
      hideBriefingCallout();
      return;
    }

    const resolved = resolveActiveCalloutSpec();
    const spec = resolved.spec;
    if (!spec || (popOpen && !spec.insidePopModal) || (traderOpen && !spec.insideTraderModal) || (techOpen && !spec.insideTechModal)) {
      activeBriefingState.canvasTarget = null;
      hideBriefingCallout();
      return;
    }

    const reticle = document.getElementById('bc-reticle');
    const pill = document.getElementById('bc-pill');
    const pillLabel = document.getElementById('bc-pill-label');
    const arrow = document.getElementById('bc-arrow');
    const line = document.getElementById('bc-line');
    const dot = document.getElementById('bc-dot');
    const spotHole = document.getElementById('bc-spot-hole');
    const panelHole = document.getElementById('bc-panel-hole');
    if (!reticle || !pill || !pillLabel || !arrow || !line || !dot) return;

    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const panelRect = panel.getBoundingClientRect();

    if (spec.centerHint) {
      activeBriefingState.canvasTarget = null;
      callout.classList.toggle('is-b1', !!activeBriefingState.isB1);
      callout.classList.remove('is-pop-spot', 'hidden');
      reticle.style.display = 'none';
      arrow.style.display = 'none';
      line.style.display = 'none';
      dot.style.display = 'none';
      if (spotHole) {
        spotHole.setAttribute('width', '0');
        spotHole.setAttribute('height', '0');
      }
      if (panelHole) {
        panelHole.setAttribute('x', String(Math.round(panelRect.left - 2)));
        panelHole.setAttribute('y', String(Math.round(panelRect.top - 2)));
        panelHole.setAttribute('width', String(Math.max(0, Math.round(panelRect.width + 4))));
        panelHole.setAttribute('height', String(Math.max(0, Math.round(panelRect.height + 4))));
      }
      pillLabel.textContent = spec.label || '';
      const pRect = pill.getBoundingClientRect();
      const pillW = pRect.width || 240;
      const pillLeft = Math.max(panelRect.right + 18, Math.min(vw - pillW - 16, Math.round((vw - pillW) / 2)));
      const secHud = document.getElementById('hud-secondary');
      const secBottom = secHud ? secHud.getBoundingClientRect().bottom : 76;
      const pillTop = Math.max(88, Math.round(secBottom + 16));
      pill.className = 'bc-pill is-center-hint';
      pill.style.left = `${pillLeft}px`;
      pill.style.top = `${pillTop}px`;
      return;
    }

    reticle.style.display = '';
    arrow.style.display = '';

    let tRect = null;
    if (resolved.canvasInfo) {
      tRect = resolved.canvasInfo.rect;
      activeBriefingState.canvasTarget = {
        tx: resolved.canvasInfo.tx,
        ty: resolved.canvasInfo.ty,
        zPx: resolved.canvasInfo.zPx,
        w: resolved.canvasInfo.w,
        h: resolved.canvasInfo.h,
        lastSx: tRect.sx,
        lastSy: tRect.sy
      };
    } else {
      activeBriefingState.canvasTarget = null;
      if (!spec.selector) {
        hideBriefingCallout();
        return;
      }
      const targetEl = document.querySelector(spec.selector);
      if (!targetEl) {
        hideBriefingCallout();
        return;
      }
      if ((spec.insideTraderModal || spec.scrollCard) && targetEl.scrollIntoView) {
        targetEl.scrollIntoView({ block: 'nearest', inline: 'center' });
      }
      tRect = targetEl.getBoundingClientRect();
    }

    if (!tRect || tRect.width <= 0 || tRect.height <= 0) {
      hideBriefingCallout();
      return;
    }

    callout.classList.toggle('is-b1', !!activeBriefingState.isB1);
    callout.classList.toggle('is-pop-spot', !!(spec.insidePopModal || spec.insideTraderModal || spec.insideTechModal));
    callout.classList.remove('hidden');

    const pad = 5;
    const retLeft = tRect.left - pad;
    const retTop = tRect.top - pad;
    const retW = tRect.width + pad * 2;
    const retH = tRect.height + pad * 2;
    const retRight = retLeft + retW;
    const retBottom = retTop + retH;
    const tCx = tRect.left + tRect.width / 2;
    const tCy = tRect.top + tRect.height / 2;

    reticle.style.left = `${Math.round(retLeft)}px`;
    reticle.style.top = `${Math.round(retTop)}px`;
    reticle.style.width = `${Math.round(retW)}px`;
    reticle.style.height = `${Math.round(retH)}px`;

    pillLabel.textContent = spec.label || '';

    if (spotHole) {
      spotHole.setAttribute('x', String(Math.round(retLeft)));
      spotHole.setAttribute('y', String(Math.round(retTop)));
      spotHole.setAttribute('width', String(Math.max(0, Math.round(retW))));
      spotHole.setAttribute('height', String(Math.max(0, Math.round(retH))));
    }
    if (panelHole) {
      if (spec.insidePopModal) {
        const tutBar = document.querySelector('#pop-modal .pop-tut-bar');
        const tbRect = tutBar && tutBar.offsetParent !== null ? tutBar.getBoundingClientRect() : null;
        if (tbRect && tbRect.width > 0 && tbRect.height > 0) {
          panelHole.setAttribute('x', String(Math.round(tbRect.left - 2)));
          panelHole.setAttribute('y', String(Math.round(tbRect.top - 2)));
          panelHole.setAttribute('width', String(Math.round(tbRect.width + 4)));
          panelHole.setAttribute('height', String(Math.round(tbRect.height + 4)));
        } else {
          panelHole.setAttribute('width', '0');
          panelHole.setAttribute('height', '0');
        }
      } else if (spec.insideTraderModal) {
        const tradeBtn = !activeBriefingState.completedSteps.has(3)
          ? document.querySelector('#trader-modal .exchange-mult-btn[data-route="coin_to_wood"][data-mult="1"]')
          : null;
        const tradeRow = tradeBtn && tradeBtn.closest ? tradeBtn.closest('.exchange-row') : null;
        const trRect = tradeRow && tradeRow.offsetParent !== null ? tradeRow.getBoundingClientRect() : null;
        if (trRect && trRect.width > 0 && trRect.height > 0) {
          panelHole.setAttribute('x', String(Math.round(trRect.left - 2)));
          panelHole.setAttribute('y', String(Math.round(trRect.top - 2)));
          panelHole.setAttribute('width', String(Math.round(trRect.width + 4)));
          panelHole.setAttribute('height', String(Math.round(trRect.height + 4)));
        } else {
          panelHole.setAttribute('width', '0');
          panelHole.setAttribute('height', '0');
        }
      } else if (spec.insideTechModal) {
        if (spec.selector === '#btn-tech-research-exec') {
          const insp = document.getElementById('tech-inspector');
          const iRect = insp && insp.offsetParent !== null ? insp.getBoundingClientRect() : null;
          if (iRect && iRect.width > 0 && iRect.height > 0) {
            panelHole.setAttribute('x', String(Math.round(iRect.left - 2)));
            panelHole.setAttribute('y', String(Math.round(iRect.top - 2)));
            panelHole.setAttribute('width', String(Math.round(iRect.width + 4)));
            panelHole.setAttribute('height', String(Math.round(iRect.height + 4)));
          } else {
            panelHole.setAttribute('width', '0');
            panelHole.setAttribute('height', '0');
          }
        } else if (spec.techNodeId) {
          const tHead = document.querySelector('#tech-modal .tech-modal-head');
          const hRect = tHead && tHead.offsetParent !== null ? tHead.getBoundingClientRect() : null;
          if (hRect && hRect.width > 0 && hRect.height > 0) {
            panelHole.setAttribute('x', String(Math.round(hRect.left - 2)));
            panelHole.setAttribute('y', String(Math.round(hRect.top - 2)));
            panelHole.setAttribute('width', String(Math.round(hRect.width + 4)));
            panelHole.setAttribute('height', String(Math.round(hRect.height + 4)));
          } else {
            panelHole.setAttribute('width', '0');
            panelHole.setAttribute('height', '0');
          }
        } else {
          panelHole.setAttribute('width', '0');
          panelHole.setAttribute('height', '0');
        }
      } else {
        panelHole.setAttribute('x', String(Math.round(panelRect.left - 2)));
        panelHole.setAttribute('y', String(Math.round(panelRect.top - 2)));
        panelHole.setAttribute('width', String(Math.max(0, Math.round(panelRect.width + 4))));
        panelHole.setAttribute('height', String(Math.max(0, Math.round(panelRect.height + 4))));
      }
    }
    const pRect = pill.getBoundingClientRect();
    const pillW = pRect.width || 160;
    const pillH = pRect.height || 30;
    const gap = 11;

    let side = spec.side || 'bottom';
    if (side === 'bottom' && retBottom + gap + pillH > vh - 12) side = 'top';
    else if (side === 'top' && retTop - gap - pillH < 12) side = 'bottom';
    else if (side === 'right' && retRight + gap + pillW > vw - 12) side = 'left';
    else if (side === 'left' && retLeft - gap - pillW < 12) side = 'right';

    let pillLeft = 0;
    let pillTop = 0;
    if (side === 'bottom' || side === 'top') {
      pillLeft = Math.max(12, Math.min(vw - pillW - 12, tCx - pillW / 2));
      pillTop = side === 'bottom' ? retBottom + gap : retTop - gap - pillH;
      if (pillLeft < panelRect.right + 10 && pillTop < panelRect.bottom && pillTop + pillH > panelRect.top) {
        pillLeft = Math.min(vw - pillW - 12, panelRect.right + 12);
      }
      pillTop = Math.max(12, Math.min(vh - pillH - 12, pillTop));
      const arrowX = Math.max(12, Math.min(pillW - 22, tCx - pillLeft - 5));
      arrow.style.left = `${Math.round(arrowX)}px`;
      arrow.style.top = '';
    } else {
      pillLeft = side === 'right' ? retRight + gap : retLeft - gap - pillW;
      pillTop = Math.max(12, Math.min(vh - pillH - 12, tCy - pillH / 2));
      pillLeft = Math.max(12, Math.min(vw - pillW - 12, pillLeft));
      const arrowY = Math.max(8, Math.min(pillH - 18, tCy - pillTop - 5));
      arrow.style.top = `${Math.round(arrowY)}px`;
      arrow.style.left = '';
    }

    pill.className = `bc-pill side-${side}`;
    pill.style.left = `${Math.round(pillLeft)}px`;
    pill.style.top = `${Math.round(pillTop)}px`;

    const srcEl = activeBriefingState.hoverAnchorEl || panel.querySelector(`.wb-item-card[data-wb-idx="${activeBriefingState.activeIndex}"]`) || panel;
    const sRect = srcEl.getBoundingClientRect();
    const sx = Math.round(panelRect.right);
    const sy = Math.round(Math.max(panelRect.top + 14, Math.min(panelRect.bottom - 14, sRect.top + sRect.height / 2)));

    if (spec.insidePopModal || spec.insideTraderModal || spec.insideTechModal) {
      line.style.display = 'none';
      dot.style.display = 'none';
    } else {
      line.style.display = '';
      dot.style.display = '';
      let ex;
      let ey;
      if (tRect.left < panelRect.right + 28 && side === 'right') {
        ex = Math.round(pillLeft + Math.min(40, pillW * 0.3));
        ey = Math.round(pillTop + pillH + 3);
        const ctrlX = Math.max(sx + 38, ex + 26);
        line.setAttribute('d', `M ${sx} ${sy} C ${ctrlX} ${sy}, ${ctrlX} ${ey + 32}, ${ex} ${ey}`);
      } else {
        ex = Math.round(retLeft - 3);
        ey = Math.round(tCy);
        if (side === 'left') {
          ex = Math.round(tCx);
          ey = Math.round(retBottom + 3);
        }
        const dx = Math.max(36, Math.abs(ex - sx));
        line.setAttribute('d', `M ${sx} ${sy} C ${Math.round(sx + dx * 0.45)} ${sy}, ${Math.round(ex - dx * 0.35)} ${ey}, ${ex} ${ey}`);
      }
      dot.setAttribute('cx', String(ex));
      dot.setAttribute('cy', String(ey));
    }
  }

  function syncBriefingCanvasCallout() {
    const ct = activeBriefingState.canvasTarget;
    if (!ct || !isWaveBriefingPanelOpen()) return;
    const next = projectCanvasTileRect(ct.tx, ct.ty, ct.zPx, ct.w, ct.h);
    if (!next) return;
    if (Math.abs(next.sx - ct.lastSx) >= 1 || Math.abs(next.sy - ct.lastSy) >= 1) {
      refreshBriefingCallout();
    }
  }

  function onBriefingMoveStateChanged() {
    const b = activeBriefingState.briefing;
    if (b && b.isTutorial) {
      onTutorialStateChanged();
      return;
    }
    const moveIdx = findMoveDemoIndex();
    if (moveIdx < 0) return;
    const nextStage = uiState.mode !== 'move' ? 0 : uiState.movingSource ? 2 : 1;
    if (nextStage > 0) {
      activeBriefingState.activeIndex = moveIdx;
    }
    activeBriefingState.moveStage = nextStage;
    applyBriefingCardStates();
    refreshBriefingCallout();
  }

  function onBriefingMoveCompleted() {
    const b = activeBriefingState.briefing;
    if (b && b.isTutorial) {
      onTutorialStateChanged();
      return;
    }
    const moveIdx = findMoveDemoIndex();
    if (moveIdx < 0) return;
    markBriefingStepCompleted(moveIdx);
  }

  function renderBriefingParts(briefing) {
    const changes = Array.isArray(briefing.changes) ? briefing.changes : [];
    const actions = Array.isArray(briefing.actions) ? briefing.actions : [];
    const itemsHtml = changes
      .map((c, idx) => {
        const steps = Array.isArray(c.steps) ? c.steps : null;
        const chips = Array.isArray(c.chips) ? c.chips : null;
        let subHtml = '';
        if (steps && steps.length > 0) {
          subHtml = `<div class="wb-flow-row">${steps
            .map(
              (s, sIdx) =>
                `<span class="wb-flow-step" data-flow-idx="${sIdx}">${ozIcon(s.icon || 'stat-check', 15, s.iconCls || '')}<span>${escapeHtml(s.text || '')}</span></span>`
            )
            .join('<span class="wb-flow-sep" aria-hidden="true">›</span>')}</div>`;
        } else if (chips && chips.length > 0) {
          subHtml = `<div class="wb-chips-row">${chips
            .map(
              (ch) =>
                `<span class="wb-chip">${ozIcon(ch.icon || 'stat-check', 16, ch.iconCls || '')}<span>${escapeHtml(ch.text || '')}</span></span>`
            )
            .join('')}</div>`;
        } else if (c.desc) {
          subHtml = `<div class="wb-item-desc">${escapeHtml(c.desc)}</div>`;
        }
        return `
        <div class="wb-item-card${c.target ? ' has-target' : ''}" data-wb-idx="${idx}">
          <span class="wb-item-icon" aria-hidden="true">${ozIcon(c.icon || 'state-alert', 24, c.iconCls || '')}</span>
          <div class="wb-item-copy">
            <div class="wb-item-title-row">
              ${c.badge ? `<span class="wb-item-badge">${escapeHtml(c.badge)}</span>` : ''}
              <span class="wb-item-title">${escapeHtml(c.title || '')}</span>
            </div>
            ${subHtml}
          </div>
        </div>
      `;
      })
      .join('');
    const actionsHtml = briefing.isNightTour
      ? `<button type="button" class="wb-tour-cta${activeBriefingState.nightTourIdx >= 2 ? ' is-finish' : ''}" data-tour-next="1">${ozIcon(activeBriefingState.nightTourIdx >= 2 ? 'stat-check' : 'act-speed', 16)}<span>${activeBriefingState.nightTourIdx >= 2 ? '전투 시작 (일시정지 해제)' : `다음 설명 (${activeBriefingState.nightTourIdx + 2}/3) ›`}</span></button>`
      : actions
          .map(
            (a) => `
            <button type="button" class="wb-action-btn" data-briefing-action="${escapeHtml(a.id)}">
              ${ozIcon(a.icon || 'stat-check', 18)}
              <span>${escapeHtml(a.label || '')}</span>
            </button>
          `
          )
          .join('');
    return { itemsHtml, actionsHtml };
  }

  function renderNightTourActions() {
    const actionsEl = document.getElementById('wave-briefing-actions');
    if (!actionsEl || !activeBriefingState.nightTourMode) return;
    const idx = activeBriefingState.nightTourIdx || 0;
    actionsEl.innerHTML = `<button type="button" class="wb-tour-cta${idx >= 2 ? ' is-finish' : ''}" data-tour-next="1">${ozIcon(idx >= 2 ? 'stat-check' : 'act-speed', 16)}<span>${idx >= 2 ? '전투 시작 (일시정지 해제)' : `다음 설명 (${idx + 2}/3) ›`}</span></button>`;
    const btn = actionsEl.querySelector('.wb-tour-cta');
    if (btn) btn.addEventListener('click', advanceW1NightTour);
  }

  function openW1NightTour() {
    activeBriefingState.nightTourMode = true;
    activeBriefingState.nightTourIdx = 0;
    openWaveBriefingPanel(W1_NIGHT_TOUR_BRIEFING);
  }

  function advanceW1NightTour() {
    if (!activeBriefingState.nightTourMode) return false;
    const next = (activeBriefingState.nightTourIdx || 0) + 1;
    if (next < 3) {
      activeBriefingState.completedSteps.add(next - 1);
      activeBriefingState.nightTourIdx = next;
      activeBriefingState.activeIndex = next;
      applyBriefingCardStates();
      renderNightTourActions();
      refreshBriefingCallout();
      requestAnimationFrame(() => refreshBriefingCallout());
      return true;
    }
    finishW1NightTour();
    return false;
  }

  function finishW1NightTour() {
    const st = ZS.Game && ZS.Game.state;
    if (st) {
      st.tutorialPaused = false;
      const ob = ZS.Game.ensureOnboardingState ? ZS.Game.ensureOnboardingState() : st.onboarding;
      if (ob) ob.seenW1NightTour = true;
      if (ZS.Game.saveGame) ZS.Game.saveGame();
    }
    activeBriefingState.nightTourMode = false;
    activeBriefingState.nightTourIdx = 0;
    closeWaveBriefingPanel();
  }

  function executeBriefingAction(actionId) {
    if (!actionId) return;
    const mapped = ACTION_TARGET_MAP[actionId];
    if (mapped) {
      completeBriefingStepBySelector(mapped.selector);
    }
    if (actionId === 'open_recon') {
      uiState.reconOpen = true;
      renderReconCard(ZS.Game.state);
      updateHud();
      refreshBriefingCallout();
      return;
    }
    if (actionId === 'open_wind') {
      if (ZS.Game.setWindOverlay) ZS.Game.setWindOverlay(true);
      refreshBriefingCallout();
      return;
    }
    closeWaveReportModal();
    if (actionId === 'open_pop') {
      hideBriefingCallout();
      if (U.openPopModal) U.openPopModal();
    } else if (actionId === 'open_tech') {
      hideBriefingCallout();
      if (U.openTechModal) U.openTechModal();
    } else if (actionId === 'open_trader') {
      if (ZS.Game.state.phase === 'day') {
        hideBriefingCallout();
        if (U.renderTraderModal) U.renderTraderModal();
        document.getElementById('trader-modal')?.classList.remove('hidden');
      }
    } else if (actionId === 'focus_hq') {
      if (ZS.Game.state.activeLayer === 'underground' && ZS.Game.exitUnderground) {
        ZS.Game.exitUnderground();
      }
      if (U.setToolMode) U.setToolMode('inspect');
      if (ZS.Iso && ZS.Iso.resetCamera) ZS.Iso.resetCamera();
      if (U.inspectTileAt && ZS.DATA && ZS.DATA.HQ_POS) {
        U.inspectTileAt(ZS.DATA.HQ_POS.x, ZS.DATA.HQ_POS.y);
      }
      refreshBriefingCallout();
    }
  }

  function isWaveBriefingPanelOpen() {
    const panel = document.getElementById('wave-briefing-panel');
    return !!(panel && !panel.classList.contains('hidden'));
  }

  function closeWaveBriefingPanel() {
    const wasNightTour = !!activeBriefingState.nightTourMode;
    const st = ZS.Game && ZS.Game.state;
    if (st) {
      if (wasNightTour) {
        const ob = ZS.Game.ensureOnboardingState ? ZS.Game.ensureOnboardingState() : st.onboarding;
        if (ob) ob.seenW1NightTour = true;
        if (ZS.Game.saveGame) ZS.Game.saveGame();
      }
      st.tutorialPaused = false;
    }
    const panel = document.getElementById('wave-briefing-panel');
    if (panel) panel.classList.add('hidden');
    document.body.classList.remove('briefing-open');
    activeBriefingState.briefing = null;
    activeBriefingState.hoverTarget = null;
    activeBriefingState.hoverAnchorEl = null;
    activeBriefingState.moveStage = 0;
    activeBriefingState.canvasTarget = null;
    activeBriefingState.completedSteps = new Set();
    activeBriefingState.manualDone = new Set();
    activeBriefingState.panDist = 0;
    activeBriefingState.nightTourMode = false;
    activeBriefingState.nightTourIdx = 0;
    activeBriefingState.popCloseHintPending = false;
    activeBriefingState.popCloseHintMode = null;
    hideBriefingCallout();
  }

  function openWaveBriefingPanel(briefing) {
    if (!briefing) return;
    ensureBriefingTargetTracker();
    const panel = document.getElementById('wave-briefing-panel');
    const badgeEl = document.getElementById('wave-briefing-badge');
    const eyebrowEl = document.getElementById('wave-briefing-eyebrow');
    const titleEl = document.getElementById('wave-briefing-title');
    const summaryEl = document.getElementById('wave-briefing-summary');
    const itemsEl = document.getElementById('wave-briefing-items');
    const actionsEl = document.getElementById('wave-briefing-actions');
    if (!panel || !itemsEl || !actionsEl) return;

    const st = ZS.Game && ZS.Game.state;
    const changes = Array.isArray(briefing.changes) ? briefing.changes : [];
    const firstTargetIdx = changes.findIndex((c) => c && c.target);
    activeBriefingState.briefing = briefing;
    activeBriefingState.activeIndex = firstTargetIdx >= 0 ? firstTargetIdx : 0;
    activeBriefingState.hoverTarget = null;
    activeBriefingState.hoverAnchorEl = null;
    activeBriefingState.isB1 = !!briefing.isB1Intro;
    activeBriefingState.moveStage = 0;
    activeBriefingState.canvasTarget = null;
    activeBriefingState.completedSteps = new Set();
    activeBriefingState.manualDone = new Set();
    activeBriefingState.panDist = 0;
    activeBriefingState.popCloseHintPending = false;
    activeBriefingState.popCloseHintMode = null;
    activeBriefingState.traderCloseHintPending = false;
    activeBriefingState.techCloseHintPending = false;
    activeBriefingState.techCloseHintFor = null;
    activeBriefingState.nightTourMode = !!briefing.isNightTour;
    if (!briefing.isNightTour) {
      activeBriefingState.nightTourIdx = 0;
      activeBriefingState.baselines = {
        fieldTents: countStructuresById(st, 'field_tent'),
        labs: countStructuresById(st, 'research_lab'),
        researchers: (st && st.jobs && st.jobs.research) || 0,
        bunkers: countStructuresById(st, 'rifle_bunker'),
        snipers: countStructuresById(st, 'sniper_tower'),
        workshops: countStructuresById(st, 'supply_workshop')
      };
    }

    panel.classList.toggle('is-b1', !!briefing.isB1Intro);
    panel.classList.toggle('is-tutorial', !!briefing.isTutorial);
    if (badgeEl) {
      badgeEl.innerHTML = ozIcon(
        briefing.isB1Intro ? 'b1-elevator' : (briefing.isNightTour ? 'phase-night' : 'phase-day'),
        24,
        briefing.isB1Intro ? 'icon-ap' : 'icon-coin'
      );
    }
    if (eyebrowEl) eyebrowEl.textContent = briefing.eyebrow || `WAVE ${briefing.wave || 1}`;
    if (titleEl) titleEl.textContent = briefing.title || '작전 브리핑';
    if (summaryEl) summaryEl.textContent = briefing.summary || '';

    const { itemsHtml, actionsHtml } = renderBriefingParts(briefing);
    itemsEl.innerHTML = itemsHtml;
    actionsEl.innerHTML = actionsHtml;

    const cardEls = itemsEl.querySelectorAll('.wb-item-card');
    cardEls.forEach((cardEl) => {
      const idx = Number(cardEl.getAttribute('data-wb-idx'));
      if (!cardEl.classList.contains('has-target')) return;
      const activateCard = () => {
        if (briefing.isNightTour) {
          activeBriefingState.nightTourIdx = idx;
          activeBriefingState.activeIndex = idx;
          applyBriefingCardStates();
          renderNightTourActions();
          refreshBriefingCallout();
          return;
        }
        activeBriefingState.activeIndex = idx;
        activeBriefingState.hoverTarget = null;
        activeBriefingState.hoverAnchorEl = null;
        applyBriefingCardStates();
        refreshBriefingCallout();
      };
      if (!briefing.isTutorial) {
        cardEl.addEventListener('mouseenter', activateCard);
      }
      cardEl.addEventListener('click', activateCard);
    });

    if (briefing.isNightTour) {
      actionsEl.querySelectorAll('.wb-tour-cta').forEach((btn) => {
        btn.addEventListener('click', advanceW1NightTour);
      });
    } else {
      actionsEl.querySelectorAll('.wb-action-btn').forEach((btn) => {
        const actionId = btn.getAttribute('data-briefing-action');
        const mapped = ACTION_TARGET_MAP[actionId];
        if (mapped) {
          btn.addEventListener('mouseenter', () => {
            activeBriefingState.hoverTarget = mapped;
            activeBriefingState.hoverAnchorEl = btn;
            refreshBriefingCallout();
          });
          btn.addEventListener('mouseleave', () => {
            activeBriefingState.hoverTarget = null;
            activeBriefingState.hoverAnchorEl = null;
            refreshBriefingCallout();
          });
        }
        btn.addEventListener('click', () => {
          executeBriefingAction(actionId);
        });
      });
    }

    if (briefing.isTutorial && !briefing.isNightTour) {
      evaluateTutorialProgress();
    }

    document.body.classList.add('briefing-open');
    panel.classList.remove('hidden');
    applyBriefingCardStates();
    refreshBriefingCallout();
    requestAnimationFrame(() => refreshBriefingCallout());
  }

  function toggleWaveBriefingPanel(briefing) {
    if (isWaveBriefingPanelOpen()) {
      closeWaveBriefingPanel();
      return false;
    }
    if (briefing) {
      openWaveBriefingPanel(briefing);
      return true;
    }
    return false;
  }

  function renderReconCard(st) {
    const el = document.getElementById('recon-card');
    const reconBtn = document.getElementById('btn-toggle-recon');
    let intel = st && st.nextWaveIntel;
    if (st && st.phase === 'day' && (!intel || intel.wave !== st.wave) && ZS.Game && ZS.Game.generateWaveIntel) {
      intel = ZS.Game.generateWaveIntel(st.wave);
    }
    const isDayIntel = !!(intel && st && st.phase === 'day');
    const isBossWave = !!(intel && (intel.bossSide != null || (intel.counts && intel.counts.boss > 0)));
    const reconOpen = !!uiState.reconOpen;
    if (reconBtn) {
      reconBtn.disabled = !isDayIntel;
      reconBtn.classList.toggle('active', isDayIntel && reconOpen);
      reconBtn.classList.toggle('boss', isDayIntel && isBossWave);
      reconBtn.setAttribute('aria-expanded', isDayIntel && reconOpen ? 'true' : 'false');
      setOzTitle(
        reconBtn,
        !isDayIntel
          ? '야간 방어 중에는 정찰 레이더가 숨겨집니다'
          : reconOpen
          ? '정찰 레이더 숨기기'
          : '정찰 레이더 펼치기'
      );
    }
    if (!el) return;
    if (!isDayIntel || !reconOpen) {
      if (lastReconSig !== 'hidden') {
        lastReconSig = 'hidden';
        el.style.display = 'none';
      }
      return;
    }

    const showPaths = st.showReconPaths !== false;
    const pathLen = st.previewPaths ? st.previewPaths.length : 0;
    const breachLen = st.breachMarkers ? st.breachMarkers.length : 0;
    const reconSig = `${intel.wave}|${intel.pattern}|${intel.totalCount}|${showPaths ? 1 : 0}|${pathLen}|${breachLen}|${(intel.sideKinds || []).join(',')}`;
    if (reconSig === lastReconSig) return;
    lastReconSig = reconSig;

    el.style.display = 'flex';
    el.classList.toggle('boss', isBossWave);

    const SIDE_NAMES = ['북동', '남동', '남서', '북서'];
    // Isometric diamond (center 60,42; N=60,10; E=108,42; S=60,74; W=12,42)
    const SIDE_EDGES = {
      0: [60, 10, 108, 42, 84, 26, -0.832, 0.555],
      1: [108, 42, 60, 74, 84, 58, -0.832, -0.555],
      2: [60, 74, 12, 42, 36, 58, 0.832, -0.555],
      3: [12, 42, 60, 10, 36, 26, 0.832, 0.555]
    };

    // 6x6 internal isometric radar grid lines matching 26x26 scale
    const gridLines = [1, 2, 3, 4, 5]
      .map((step) => {
        const u = step / 6;
        const ax = 60 - 48 * u;
        const ay = 10 + 32 * u;
        const bx = 108 - 48 * u;
        const by = 42 + 32 * u;
        const cx = 60 + 48 * u;
        const cy = 10 + 32 * u;
        const dx = 12 + 48 * u;
        const dy = 42 + 32 * u;
        return `<line x1="${ax.toFixed(1)}" y1="${ay.toFixed(1)}" x2="${bx.toFixed(1)}" y2="${by.toFixed(1)}" stroke="rgba(146, 154, 134, 0.18)" stroke-width="0.9"/><line x1="${cx.toFixed(1)}" y1="${cy.toFixed(1)}" x2="${dx.toFixed(1)}" y2="${dy.toFixed(1)}" stroke="rgba(146, 154, 134, 0.18)" stroke-width="0.9"/>`;
      })
      .join('');

    const kinds = intel.sideKinds || ['none', 'none', 'none', 'none'];
    const linesSvg = [0, 1, 2, 3]
      .map((sd) => {
        const k = kinds[sd];
        const e = SIDE_EDGES[sd];
        const strokeAttr =
          k === 'boss'
            ? 'stroke="#E040FB" stroke-width="3.6"'
            : k === 'main'
            ? 'stroke="#FF4D6D" stroke-width="3.4"'
            : k === 'sub'
            ? 'stroke="#FF8FA3" stroke-width="2.2"'
            : k === 'min'
            ? 'stroke="#FF8FA3" stroke-width="1.5" stroke-dasharray="3 3"'
            : 'stroke="#4A5246" stroke-width="1.4"';
        return `<line x1="${e[0]}" y1="${e[1]}" x2="${e[2]}" y2="${e[3]}" ${strokeAttr} stroke-linecap="round"/>`;
      })
      .join('');

    // Inward directional chevron arrows on threatened edges
    const arrowsSvg = [0, 1, 2, 3]
      .map((sd) => {
        const k = kinds[sd];
        if (!k || k === 'none' || k === 'min') return '';
        const e = SIDE_EDGES[sd];
        const mx = e[4];
        const my = e[5];
        const ix = e[6];
        const iy = e[7];
        const tx = -iy;
        const ty = ix;
        const col = k === 'boss' ? '#E040FB' : k === 'main' ? '#FF4D6D' : '#FF8FA3';
        const reach = k === 'sub' ? 8.5 : 11;
        const back = k === 'sub' ? -2 : -3;
        const wing = k === 'sub' ? 4.8 : 6.2;
        const pTip = `${(mx + ix * reach).toFixed(1)},${(my + iy * reach).toFixed(1)}`;
        const pW1 = `${(mx + ix * back + tx * wing).toFixed(1)},${(my + iy * back + ty * wing).toFixed(1)}`;
        const pNotch = `${(mx + ix * (back + 3.2)).toFixed(1)},${(my + iy * (back + 3.2)).toFixed(1)}`;
        const pW2 = `${(mx + ix * back - tx * wing).toFixed(1)},${(my + iy * back - ty * wing).toFixed(1)}`;
        return `<polygon points="${pTip} ${pW1} ${pNotch} ${pW2}" fill="${col}" stroke="#111512" stroke-width="0.9" stroke-linejoin="round"/>`;
      })
      .join('');

    const bossDot =
      intel.bossSide != null
        ? `<circle cx="${SIDE_EDGES[intel.bossSide][4]}" cy="${SIDE_EDGES[intel.bossSide][5]}" r="6.2" fill="rgba(224, 64, 251, 0.28)"/><circle cx="${SIDE_EDGES[intel.bossSide][4]}" cy="${SIDE_EDGES[intel.bossSide][5]}" r="3.4" fill="#E040FB" stroke="#FFFFFF" stroke-width="0.9"/>`
        : '';

    const patTitle = formatReconPatternTitle(intel);

    const ENEMY_ORDER = [
      ['walker', '보행자'],
      ['runner', '러너'],
      ['brute', '저거너트'],
      ['spitter', '애시드 스피터'],
      ['leaper', '스토커 리퍼'],
      ['shocker', '볼트 쇼커']
    ];
    const counts = intel.counts || {};
    const chipsHtml = ENEMY_ORDER.map(([id, label]) => {
      const cnt = counts[id] || 0;
      if (cnt <= 0) return '';
      const isNew =
        id === 'spitter' ||
        id === 'leaper' ||
        id === 'shocker' ||
        (id === 'runner' && intel.wave === 2) ||
        (id === 'brute' && intel.wave === 3);
      return `<span class="recon-chip${isNew ? ' new' : ''}" title="${escapeHtml(label)} ${cnt}기">${ozIcon(`en-${id}`, 13)}<span>${cnt}</span></span>`;
    }).join('');

    const bossRowHtml =
      isBossWave && intel.bossSide != null
        ? `<div class="recon-boss-row">${ozIcon('en-boss', 15)}<span>알파 타이탄${counts.boss > 1 ? ` ×${counts.boss}` : ''} · ${SIDE_NAMES[intel.bossSide]}</span></div>`
        : '';

    const waveBadge = String(st.wave || intel.wave || 1).padStart(2, '0');
    el.innerHTML = `
      <div class="recon-head">
        <span class="recon-title">${ozIcon('recon-compass', 15)}<span>정찰 레이더 · W${waveBadge}</span></span>
      </div>
      <div class="recon-radar-wrap">
        <svg class="recon-compass" viewBox="0 0 120 84" aria-hidden="true">
          <polygon points="60,10 108,42 60,74 12,42" fill="rgba(28, 35, 29, 0.92)"/>
          ${gridLines}
          ${linesSvg}
          <circle cx="60" cy="42" r="7.5" fill="rgba(255, 210, 122, 0.22)"/>
          <circle cx="60" cy="42" r="3.4" fill="#FFD27A" stroke="#111512" stroke-width="0.8"/>
          ${arrowsSvg}
          ${bossDot}
        </svg>
      </div>
      <div class="recon-pat">${ozIcon('state-alert', 14, isBossWave ? 'icon-boss' : 'icon-danger')}<span>${escapeHtml(patTitle)}</span></div>
      <div class="recon-chips">${chipsHtml}</div>
      ${bossRowHtml}
      <div class="recon-foot">
        <span class="recon-total-badge">${ozIcon('hud-enemy', 15, 'icon-danger')}<strong>×${intel.totalCount || 0}</strong></span>
        <button id="btn-toggle-recon-paths" type="button" class="recon-toggle${showPaths ? ' on' : ''}" aria-pressed="${showPaths ? 'true' : 'false'}" title="${showPaths ? '예상 침공 경로선 숨기기' : '예상 침공 경로선 표시'}">${ozIcon('recon-route', 14)}<span>경로선 ${showPaths ? 'ON' : 'OFF'}</span></button>
      </div>
    `;
  }

  function showWaveBanner(title, sub, tone) {
    if (uiState.mainMenuOpen) return;
    const el = document.getElementById('wave-banner');
    el.className = `wave-banner ${tone || 'info'}`;
    document.getElementById('banner-title').textContent = title;
    document.getElementById('banner-sub').textContent = sub;
    el.classList.remove('hidden');

    if (bannerTimer) clearTimeout(bannerTimer);
    bannerTimer = setTimeout(() => {
      el.classList.add('hidden');
    }, 4200);
  }

  function isWaveReportModalOpen() {
    const modal = document.getElementById('wave-report-modal');
    return !!(modal && !modal.classList.contains('hidden'));
  }

  function closeWaveReportModal() {
    const modal = document.getElementById('wave-report-modal');
    if (modal) modal.classList.add('hidden');
    refreshBriefingCallout();
  }

  function openWaveReportModal(report) {
    if (uiState.mainMenuOpen || !report) return;
    hideBriefingCallout();
    const modal = document.getElementById('wave-report-modal');
    const codeEl = document.getElementById('wave-report-code');
    const highlightsEl = document.getElementById('wave-report-highlights');
    const gridEl = document.getElementById('wave-report-grid');
    if (!modal || !highlightsEl || !gridEl) return;

    const clearedPad = String(Math.max(1, Math.floor(report.clearedWave || 1))).padStart(2, '0');
    const nextPad = String(Math.max(2, Math.floor(report.nextWave || 2))).padStart(2, '0');
    if (codeEl) {
      codeEl.textContent = `WAVE ${clearedPad} → WAVE ${nextPad}`;
    }

    const alerts = [];
    if (report.starving) {
      alerts.push({
        cls: 'is-danger',
        icon: 'state-alert',
        iconCls: 'icon-danger',
        title: '기아 경보',
        chips: [
          { icon: 'cat-defense', iconCls: 'icon-danger', text: '화력 -25%' },
          { icon: 'res-rp', iconCls: 'icon-danger', text: '생산 -35%' },
          { icon: 'res-cozy', iconCls: 'icon-danger', text: '안락 -2Lv' },
          { icon: 'res-food', iconCls: 'icon-danger', text: '식량 필요' }
        ]
      });
    } else if (report.recoveredFromStarve) {
      alerts.push({
        cls: 'is-hq',
        icon: 'res-food',
        iconCls: 'icon-food',
        title: '식량 정상 복구',
        chips: [{ icon: 'stat-check', iconCls: 'icon-heal', text: '페널티 해제' }]
      });
    }
    if (report.arrivedAgent > 0) {
      alerts.push({
        cls: 'is-arrival',
        icon: 'res-agent',
        iconCls: 'icon-coin',
        title: `생존자 +${report.arrivedAgent}명 합류`,
        progress: report.recruitProgress || 0,
        chips: [
          { icon: 'res-agent', iconCls: 'icon-coin', text: `${report.totalAgents}/${report.popCap}명` },
          { icon: 'state-rank', iconCls: 'icon-heal', text: `+${report.recruitRate || 0}/일` },
          { icon: 'tool-inspect', iconCls: '', text: '배치 [P]' }
        ]
      });
    }
    if ((report.turnedAway || 0) > 0) {
      alerts.push({
        cls: 'is-danger',
        icon: 'state-alert',
        iconCls: 'icon-danger',
        title: `숙소 부족 (-${report.turnedAway}명)`,
        chips: [
          { icon: 'res-agent', iconCls: 'icon-danger', text: `${report.totalAgents}/${report.popCap}명` },
          { icon: 'cat-infra', iconCls: 'icon-coin', text: '막사 증설' }
        ]
      });
    } else if (report.arrivedAgent <= 0 && (report.incomingAgents || 0) === 0 && !report.starveBlockedArrival) {
      alerts.push({
        cls: 'is-info',
        icon: 'res-agent',
        iconCls: 'icon-muted',
        title: report.popFull ? `수용 한도 (${report.totalAgents}/${report.popCap})` : `모집 진행 ${report.recruitProgress || 0}%`,
        progress: report.recruitProgress || 0,
        chips: report.popFull
          ? [
              { icon: 'res-agent', iconCls: 'icon-coin', text: `대기 ${report.recruitProgress || 0}%` },
              { icon: 'cat-infra', iconCls: '', text: '막사 증설' }
            ]
          : [
              { icon: 'res-agent', iconCls: 'icon-coin', text: `${report.totalAgents}/${report.popCap}명` },
              { icon: 'state-rank', iconCls: 'icon-heal', text: `+${report.recruitRate || 0}/일` },
              { icon: 'act-trader', iconCls: 'icon-coin', text: '스카우트' }
            ]
      });
    }

    if (report.unlockedHqLevel) {
      const chips = [{ icon: 'hud-hq', iconCls: 'icon-heal', text: `Lv.${report.unlockedHqLevel} 증축` }];
      if (report.unlockedHqLevel === 2) {
        chips.push({ icon: 'b1-elevator', iconCls: 'icon-ap', text: '지하 B1' });
      }
      alerts.push({
        cls: 'is-hq',
        icon: 'hud-hq',
        iconCls: 'icon-heal',
        title: `본부 Lv.${report.unlockedHqLevel} 해금`,
        chips
      });
    }

    if (Array.isArray(report.newlyUnlocked) && report.newlyUnlocked.length > 0) {
      alerts.push({
        cls: 'is-unlock',
        icon: 'state-rank',
        iconCls: 'icon-coin',
        title: '지휘 분과 해금',
        chips: report.newlyUnlocked.map((name) => ({ icon: 'state-rank', iconCls: 'icon-coin', text: name }))
      });
    }

    highlightsEl.innerHTML = alerts
      .map((a) => {
        const chipsHtml = Array.isArray(a.chips) && a.chips.length > 0
          ? `<div class="wr-chip-row">${a.chips
              .map((c) => `<span class="wr-chip">${ozIcon(c.icon || 'stat-check', 16, c.iconCls || '')}<span>${escapeHtml(c.text || '')}</span></span>`)
              .join('')}</div>`
          : '';
        const progHtml = typeof a.progress === 'number'
          ? `<div class="wr-prog-track"><div class="wr-prog-fill" style="width:${Math.max(0, Math.min(100, a.progress))}%"></div></div>`
          : '';
        return `
        <div class="wr-highlight ${a.cls}">
          <span class="wr-hl-icon" aria-hidden="true">${ozIcon(a.icon, 30, a.iconCls)}</span>
          <div class="wr-hl-copy">
            <div class="wr-hl-top">
              <div class="wr-hl-title">${escapeHtml(a.title)}</div>
              ${chipsHtml}
            </div>
            ${progHtml}
          </div>
        </div>
      `;
      })
      .join('');

    const woodTotal = (report.woodReward || 0) + (report.prodWood || 0) + (report.scavengeWood || 0);
    const scrapTotal = (report.scrapReward || 0) + (report.prodScrap || 0) + (report.scavengeScrap || 0);
    const coinTotal = (report.totalCoin || 0) + (report.supplyCoin || 0);

    const cells = [
      {
        icon: 'res-wood',
        iconCls: 'icon-wood',
        val: `+${woodTotal}`,
        sub: '목재',
        tip: `목재 +${woodTotal}`
      },
      {
        icon: 'res-scrap',
        iconCls: 'icon-scrap',
        val: `+${scrapTotal}`,
        sub: '고철',
        tip: `고철 +${scrapTotal}`
      },
      {
        icon: 'res-coin',
        iconCls: 'icon-coin',
        val: `+${coinTotal}`,
        sub: '코인',
        tip: `코인 +${coinTotal}`
      },
      {
        icon: 'res-rp',
        iconCls: 'icon-rp',
        val: `+${report.rpGain || 0} RP`,
        sub: `보유 ${Math.floor(report.totalRp || 0)}`,
        tip: `연구포인트 +${report.rpGain || 0} (보유 ${Math.floor(report.totalRp || 0)} RP)`
      },
      {
        icon: 'res-power',
        iconCls: 'icon-power',
        val: `+${report.gainedPower || 0}`,
        sub: '전력',
        tip: `전력 +${report.gainedPower || 0}`
      },
      report.b1Open
        ? {
            icon: 'b1-dig',
            iconCls: 'icon-ap',
            val: `+${report.digGain || 0} AP`,
            sub: `굴착 ${report.digAp || 0}/${report.digApCap || 16}`,
            tip: `지하 굴착력 +${report.digGain || 0} AP (보유 ${report.digAp || 0}/${report.digApCap || 16})`
          }
        : {
            icon: 'res-agent',
            iconCls: 'icon-coin',
            val: `${report.totalAgents || 0}/${report.popCap || 4}`,
            sub: '생존 인원',
            tip: `생존 인원 ${report.totalAgents || 0}/${report.popCap || 4}명`
          },
      {
        icon: 'res-food',
        iconCls: report.starving ? 'icon-danger' : 'icon-food',
        val: `${report.foodAfter || 0}/${report.foodCap || 160}`,
        sub: `식량 (+${report.foodGain || 0} / -${report.foodUsed || 0})`,
        tip: `식량 +${report.foodGain || 0} / -${report.foodUsed || 0}${report.starving ? ' (기아)' : ''}`
      },
      {
        icon: 'res-ammo',
        iconCls: 'icon-ammo',
        val: `+${report.ammoGain || 0}`,
        sub: `탄환 (${report.ammoAfter || 0}/${report.ammoCap || 140})`,
        tip: `탄환 +${report.ammoGain || 0} (보유 ${report.ammoAfter || 0}/${report.ammoCap || 140})`
      },
      {
        icon: 'res-rocket',
        iconCls: 'icon-rocket',
        val: `+${report.rocketGain || 0}`,
        sub: `로켓 (${report.rocketAfter || 0}/${report.rocketCap || 40})`,
        tip: `로켓 +${report.rocketGain || 0} (보유 ${report.rocketAfter || 0}/${report.rocketCap || 40})`
      }
    ];

    gridEl.innerHTML = cells
      .map(
        (c) => `
        <div class="wr-stat-cell" title="${escapeHtml(c.tip)}">
          <span class="wr-stat-icon-box" aria-hidden="true">${ozIcon(c.icon, 28, c.iconCls)}</span>
          <div class="wr-stat-copy">
            <strong class="wr-stat-val">${escapeHtml(c.val)}</strong>
            <span class="wr-stat-sub">${escapeHtml(c.sub)}</span>
          </div>
        </div>
      `
      )
      .join('');

    document.getElementById('wave-banner')?.classList.add('hidden');
    modal.classList.remove('hidden');
    document.getElementById('btn-close-wave-report')?.focus();
  }

  let lastStrikeTargeting = null;
  let lastPopSig = '';

  function updateCombatHud() {
    const st = ZS.Game.state;
    if (st.phase !== 'night') {
      updateHud();
      return;
    }
    const hq = st.structGrid[ZS.DATA.HQ_POS.y] && st.structGrid[ZS.DATA.HQ_POS.y][ZS.DATA.HQ_POS.x];
    const hqInfo = ZS.Game.getHqLevelInfo(st.hqLevel);
    const hqHp = hq ? Math.ceil(hq.hp) : 0;
    const hqMax = hq ? hq.maxHp : hqInfo.maxHp;
    document.getElementById('hud-hq-hp').textContent = `${hqHp} / ${hqMax}`;
    document.getElementById('hud-hq-bar').style.width = `${Math.max(0, (hqHp / hqMax) * 100)}%`;

    document.getElementById('res-wood').textContent = Math.floor(st.wood);
    document.getElementById('res-scrap').textContent = Math.floor(st.scrap);
    document.getElementById('res-coin').textContent = Math.floor(st.coin);
    updateDailyResourceDeltas(st);
    syncSupplyPillHud(st);
    const jobs = st.jobs || { combat: st.agents, research: 0, prod: 0 };
    const nextPopSig = `${st.popUsed}/${st.agents}/${st.popCap}/${jobs.combat}/${jobs.research}/${jobs.prod}/${Math.floor(st.rp || 0)}`;
    if (nextPopSig !== lastPopSig) {
      lastPopSig = nextPopSig;
      const popEl = document.getElementById('res-pop');
      if (popEl) {
        popEl.textContent = `${st.agents}/${st.popCap}`;
      }
      const assignedCount = (jobs.combat || 0) + (jobs.research || 0) + (jobs.prod || 0);
      const unassignedCount = Math.max(0, (st.agents || 0) - assignedCount);
      const rpEl = document.getElementById('res-rp');
      if (rpEl) {
        rpEl.textContent = `${Math.floor(st.rp || 0)} RP`;
      }
      const unassignedChipEl = document.getElementById('hud-unassigned-chip');
      if (unassignedChipEl) {
        unassignedChipEl.textContent = `+${unassignedCount}`;
        unassignedChipEl.classList.toggle('hidden', unassignedCount <= 0);
      }
      if (U.isAnyPopTechModalOpen && U.isAnyPopTechModalOpen() && U.renderOpenPopTechModals) {
        U.renderOpenPopTechModals();
      }
    }
    document.getElementById('res-cozy').textContent = `Lv.${st.cozyTier.level}`;

    syncNightPhaseAndPowerHud(st);
    syncDivisionBadge(st);
    syncWindLayerButton(st);
    syncUndergroundToggleButton(st);

    const left = st.spawnQueue.length + st.zombies.length;
    document.getElementById('hud-enemies-left').textContent = `${left}기`;
    const curSpeed = (st.gameSpeed === 0 || st.gameSpeed === 1 || st.gameSpeed === 2) ? st.gameSpeed : 1;
    [0, 1, 2].forEach((spd) => {
      const btn = document.getElementById(`btn-speed-${spd}`);
      if (!btn) return;
      const active = curSpeed === spd;
      btn.classList.toggle('is-active', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });

    const healAmt = 95 + (st.b1ArmoryDroneHealAdd || 0);
    const effMaxCd = Math.max(6, Math.round((st.skills.repairMaxCd || 18) - (st.b1ArmoryDroneCdRed || 0)));
    const rBtn = document.getElementById('btn-skill-repair');
    rBtn.disabled = st.skills.repairCd > 0;
    document.getElementById('skill-repair-cd').textContent =
      st.skills.repairCd > 0 ? `재충전 중 (${Math.ceil(st.skills.repairCd)}초)` : `즉시 전체 시설 +${healAmt} HP (${effMaxCd}초)`;

    const sBtn = document.getElementById('btn-skill-airstrike');
    sBtn.disabled = st.skills.airstrikeCd > 0;
    const strikeEl = document.getElementById('skill-strike-cd');
    if (st.skills.airstrikeCd > 0) {
      lastStrikeTargeting = 'cd';
      strikeEl.textContent = `재장전 중 (${Math.ceil(st.skills.airstrikeCd)}초)`;
    } else if (uiState.activeSkill === 'airstrike') {
      if (lastStrikeTargeting !== 'targeting') {
        lastStrikeTargeting = 'targeting';
        strikeEl.innerHTML = `${ozIcon('sys-center', 13, 'icon-danger')}<span>타격할 타일을 클릭하세요!</span>`;
      }
    } else if (lastStrikeTargeting !== 'idle') {
      lastStrikeTargeting = 'idle';
      strikeEl.textContent = '지정 위치 광역 폭격 + 조명';
    }
  }

  function updateLiveNightNumbers() {
    updateCombatHud();
  }

  function initDebugToolbar(env) {
    const bar = document.getElementById('debug-toolbar');
    if (!bar) return;

    // Strictly double-gated: NEVER mount or unhide when isDevEnvironment === false or ?debug=1 is absent
    if (!env || !env.isDevEnvironment || !env.isDebugMode) {
      bar.classList.add('hidden');
      bar.innerHTML = '';
      return;
    }

    bar.classList.remove('hidden');
    bar.innerHTML = `
      <div class="debug-head">
        <span class="debug-title">${ozIcon('act-repair', 14, 'icon-coin')}<span>DEBUG · ${env.saveKey === 'outpost_zero_save_dev' ? 'DEV SAVE' : 'LOCAL'}</span></span>
        <button id="btn-debug-collapse" class="debug-toggle-btn" title="디버그 바 접기/펼치기">접기 ▴</button>
      </div>
      <div class="debug-body">
        <button id="btn-dbg-res" class="debug-btn" title="목재·고철·코인 즉시 +500">${ozIcon('res-coin', 13, 'icon-coin')}<span>+500 자원</span></button>
        <button id="btn-dbg-supply" class="debug-btn" title="식량+100 · 탄환+100 · 로켓+40 즉시 보급">${ozIcon('res-ammo', 13, 'icon-ammo')}<span>+보급품</span></button>
        <button id="btn-dbg-rp" class="debug-btn" title="연구포인트(RP) 즉시 +20">${ozIcon('res-rp', 13, 'icon-rp')}<span>+20 RP</span></button>
        <button id="btn-dbg-digap" class="debug-btn" title="굴착력 +20 AP 지급 (본부 Lv.2 증축 후 사용)">${ozIcon('b1-dig', 13, 'icon-ap')}<span>+20 굴착 AP</span></button>
        <button id="btn-dbg-pwr" class="debug-btn" title="배터리 전력 완충 / 방전(0) 토글">${ozIcon('res-power', 13, 'icon-power')}<span>전력 완충/방전</span></button>
        <button id="btn-dbg-pop" class="debug-btn" title="가용 요원 및 임시 숙소 수용량 +2">${ozIcon('res-agent', 13)}<span>요원 +2</span></button>
        <button id="btn-dbg-wave1" class="debug-btn" title="주간 정비 상태에서 웨이브 +1">${ozIcon('act-speed', 13)}<span>웨이브 +1</span></button>
        <button id="btn-dbg-wave5" class="debug-btn" title="주간 정비 상태에서 웨이브 +5 (보스전 등)">${ozIcon('act-speed', 13)}<span>+5</span></button>
        <button id="btn-dbg-wave10" class="debug-btn" title="주간 정비 상태에서 웨이브 +10 (본부 웨이브 게이트 검증)">${ozIcon('act-speed', 13)}<span>웨이브 +10</span></button>
        <button id="btn-dbg-xp" class="debug-btn" title="조회 중인 초소·포탑에 숙련도 +20 XP 즉시 부여">${ozIcon('state-rank', 13, 'icon-coin')}<span>선택 시설 XP +20</span></button>
      </div>
    `;

    const toggleBtn = document.getElementById('btn-debug-collapse');
    if (toggleBtn) {
      toggleBtn.addEventListener('click', () => {
        const collapsed = bar.classList.toggle('collapsed');
        toggleBtn.textContent = collapsed ? '펼치기 ▾' : '접기 ▴';
      });
    }

    const bind = (id, fn) => {
      const el = document.getElementById(id);
      if (el) el.addEventListener('click', fn);
    };
    bind('btn-dbg-res', () => ZS.Game.debugAddResources(500));
    bind('btn-dbg-supply', () => ZS.Game.debugAddSupplies && ZS.Game.debugAddSupplies());
    bind('btn-dbg-rp', () => ZS.Game.debugAddRp && ZS.Game.debugAddRp(20));
    bind('btn-dbg-digap', () => ZS.Game.debugAddDigAp && ZS.Game.debugAddDigAp(20));
    bind('btn-dbg-pwr', () => ZS.Game.debugTogglePower());
    bind('btn-dbg-pop', () => ZS.Game.debugAddAgents(2));
    bind('btn-dbg-wave1', () => ZS.Game.debugAdvanceWave(1));
    bind('btn-dbg-wave5', () => ZS.Game.debugAdvanceWave(5));
    bind('btn-dbg-wave10', () => ZS.Game.debugAdvanceWave(10));
    bind('btn-dbg-xp', () => {
      const sel = uiState.inspectedTile;
      if (sel) {
        ZS.Game.debugGrantSelectedXp(sel.tx, sel.ty, 20);
      } else {
        ZS.Game.debugGrantSelectedXp(-1, -1, 20);
      }
    });
  }

  function onLayerChanged() {
    uiState.inspectedTile = null;
    uiState.movingSource = null;
    uiState.activeSkill = null;
    uiState.b1DragStart = null;
    uiState.b1DragCurrent = null;
    uiState.hoverB1DoorEdge = null;
    uiState.selectedItemId = null;
    uiState.selectedB1ToolId = null;
    uiState.selectedB1Role = null;
    uiState.b1BuildRot = 0;
    if (!uiState.activeB1Category) uiState.activeB1Category = 'b1_ops';
    if (U.renderCategoryTabs) U.renderCategoryTabs();
    if (U.setToolMode) U.setToolMode('inspect');
  }

  let activeHoverAnchor = null;
  let tooltipObserver = null;
  let tooltipsBound = false;

  const TOOLTIP_TARGET_SELECTOR = [
    '#hud-division-badge',
    '#hud-hq-box',
    '.power-pill',
    '#btn-toggle-underground',
    '#btn-toggle-wind-layer',
    '#res-wood-cell',
    '#res-scrap-cell',
    '#btn-open-trader-pill',
    '#pop-pill',
    '#rp-pill',
    '#food-pill',
    '#ammo-pill',
    '#cozy-pill',
    '#dig-ap-pill',
    '#btn-trader',
    '#btn-open-pop',
    '#btn-open-tech',
    '#btn-toggle-recon',
    '#btn-settings',
    '#btn-toggle-recon-paths',
    '#btn-repair-all',
    '#tool-move',
    '#tool-remove',
    '#tool-inspect',
    '#btn-toggle-dock',
    '#btn-expand-dock',
    '#btn-speed-0',
    '#btn-speed-1',
    '#btn-speed-2',
    '.tab-btn',
    '.item-card',
    '[data-pop-title]',
    '[data-oz-title]',
    '[title]'
  ].join(',');

  function harvestNativeTitle(el) {
    if (!el || el.namespaceURI === 'http://www.w3.org/2000/svg') return '';
    if (el.hasAttribute('title')) {
      const val = el.getAttribute('title') || '';
      if (val && el.dataset) el.dataset.ozTitle = val;
      el.removeAttribute('title');
    }
    return (el.dataset && el.dataset.ozTitle) || '';
  }

  function sweepNativeTitles(root) {
    const scope = root && root.querySelectorAll ? root : document.body;
    if (!scope) return;
    if (scope.nodeType === 1) harvestNativeTitle(scope);
    scope.querySelectorAll('[title]').forEach((el) => {
      harvestNativeTitle(el);
    });
  }

  function renderPopoverHtml(opts) {
    const o = opts || {};
    const iconHtml = o.icon ? ozIcon(o.icon, 15, o.iconCls || '') : '';
    const rightHtml = o.kbd
      ? `<span class="oz-pop-kbd">${escapeHtml(o.kbd)}</span>`
      : o.badge
      ? `<span class="oz-pop-badge">${escapeHtml(o.badge)}</span>`
      : '';
    const highlightHtml = o.highlight ? `<div class="oz-pop-highlight">${escapeHtml(o.highlight)}</div>` : '';
    const bodyHtml = o.body ? `<div class="oz-pop-body">${escapeHtml(o.body)}</div>` : '';
    const footHtml = o.foot ? `<div class="oz-pop-foot">${escapeHtml(o.foot)}</div>` : '';
    return `
      <div class="oz-pop-head">
        <span class="oz-pop-title">${iconHtml}<span>${escapeHtml(o.title || '')}</span></span>
        ${rightHtml}
      </div>
      ${highlightHtml}
      ${bodyHtml}
      ${footHtml}
    `;
  }

  function buildGenericFallbackSpec(el, rawText) {
    const clean = String(rawText || '').trim();
    if (!clean) return null;
    let title = clean;
    let body = '';
    const emIdx = clean.indexOf(' — ');
    if (emIdx > 0) {
      title = clean.slice(0, emIdx).trim();
      body = clean.slice(emIdx + 3).trim();
    } else {
      const colIdx = clean.indexOf(': ');
      if (colIdx > 0 && colIdx <= 20) {
        title = clean.slice(0, colIdx).trim();
        body = clean.slice(colIdx + 2).trim();
      }
    }
    let kbd = '';
    const kbdMatch = (body || title).match(/\((?:단축키\s+)?([A-Za-z0-9]{1,3}|ESC|Tab|Space)\)$/);
    if (kbdMatch) {
      kbd = kbdMatch[1];
      if (body) body = body.slice(0, kbdMatch.index).trim();
      else title = title.slice(0, kbdMatch.index).trim();
    }
    const tone = el.classList.contains('danger') || el.classList.contains('danger-outline') ? 'danger' : 'scrap';
    return {
      tone,
      compact: !body,
      html: renderPopoverHtml({ title, kbd, body })
    };
  }

  function buildUnifiedTooltipSpec(el, st) {
    if (!el || !st) return null;
    const rawFallback = harvestNativeTitle(el);
    const id = el.id || '';

    if (el.dataset && el.dataset.popTitle) {
      return {
        tone: el.dataset.popTone || 'scrap',
        align: el.closest('#detail-bar') ? 'left' : undefined,
        html: renderPopoverHtml({
          icon: el.dataset.popIcon || '',
          iconCls: el.dataset.popIconCls || '',
          title: el.dataset.popTitle,
          badge: el.dataset.popBadge || '',
          kbd: el.dataset.popKbd || '',
          highlight: el.dataset.popHighlight || '',
          body: el.dataset.popBody || '',
          foot: el.dataset.popFoot || ''
        })
      };
    }

    if (id === 'cozy-pill') {
      const tipEl = document.getElementById('cozy-tooltip');
      if (!tipEl || !tipEl.innerHTML.trim()) return null;
      return { tone: 'gold', html: tipEl.innerHTML, align: 'right' };
    }

    if (id === 'hud-division-badge') {
      const tipEl = document.getElementById('hud-division-tooltip');
      if (!tipEl || !tipEl.innerHTML.trim()) return null;
      return {
        tone: el.classList.contains('div-arc') ? 'power' : 'gold',
        wide: true,
        align: 'left',
        html: tipEl.innerHTML
      };
    }

    const jobs = st.jobs || { combat: st.agents || 0, research: 0, prod: 0 };
    const assigned = (jobs.combat || 0) + (jobs.research || 0) + (jobs.prod || 0);
    const unassigned = Math.max(0, (st.agents || 0) - assigned);

    if (id === 'res-wood-cell') {
      return {
        tone: 'wood',
        html: renderPopoverHtml({
          icon: 'res-wood',
          iconCls: 'icon-wood',
          title: '목재',
          badge: `${Math.floor(st.wood || 0)}`,
          body: '방벽, 전술 막사, 전투원 초소, 모던 가구 제작'
        })
      };
    }

    if (id === 'res-scrap-cell') {
      return {
        tone: 'scrap',
        html: renderPopoverHtml({
          icon: 'res-scrap',
          iconCls: 'icon-scrap',
          title: '고철',
          badge: `${Math.floor(st.scrap || 0)}`,
          body: '강화 장갑벽, 자동 포탑, 발전·배터리 설비 제작'
        })
      };
    }

    if (id === 'btn-open-trader-pill') {
      const coinBonus = st.cozyTier ? (st.cozyTier.coinBonus || 0) : 0;
      return {
        tone: 'gold',
        html: renderPopoverHtml({
          icon: 'res-coin',
          iconCls: 'icon-coin',
          title: '코인',
          badge: `${Math.floor(st.coin || 0)}`,
          body: '외부 보급 상인과 자재·특수 가구·요원 거래',
          foot: coinBonus > 0 ? `안락함 보너스 +${Math.round(coinBonus * 100)}% 적용 중` : '상단 상점 버튼에서 사용'
        })
      };
    }

    if (id === 'pop-pill') {
      return {
        tone: 'gold',
        html: renderPopoverHtml({
          icon: 'res-agent',
          title: '생존자',
          badge: `${st.agents || 0}/${st.popCap || 4}명`,
          highlight: `전투 ${jobs.combat || 0} · 연구 ${jobs.research || 0} · 생산 ${jobs.prod || 0}`,
          body: unassigned > 0 ? `미배정 대기 인원 ${unassigned}명이 대기 중입니다` : '모든 생존자가 직무에 배치되어 작전 중입니다',
          foot: '상단 인구배치 버튼 [P]에서 직무 배치'
        })
      };
    }

    if (id === 'rp-pill') {
      return {
        tone: 'rp',
        html: renderPopoverHtml({
          icon: 'res-rp',
          iconCls: 'icon-rp',
          title: '연구포인트 (RP)',
          badge: `${Math.floor(st.rp || 0)} RP`,
          body: '연구 요원이 매일 아침 생산하며 6계열 연구트랙에 사용',
          foot: `연구 요원 ${jobs.research || 0}명 배치 · 상단 연구 버튼 [T]`
        })
      };
    }

    if (id === 'food-pill') {
      const dSup = st.supplyDaily || { foodIn: 0, foodOut: 0, ammoIn: 0, rocketIn: 0 };
      const netFood = (dSup.foodIn || 0) - (dSup.foodOut || 0);
      const netSign = netFood >= 0 ? `+${netFood}` : `${netFood}`;
      return {
        tone: st.starving ? 'danger' : 'heal',
        html: renderPopoverHtml({
          icon: 'res-food',
          iconCls: st.starving ? 'icon-danger' : 'icon-food',
          title: '식량 보급',
          badge: st.starving ? '기아 경보' : `${Math.floor(st.food || 0)}/${st.foodCap || 160}`,
          highlight: `일일 수지 ${netSign} (+${dSup.foodIn || 0} / -${dSup.foodOut || 0})`,
          body: st.starving
            ? '식량 고갈 상태! 유인 화력 -25%, 연구·생산 -35%, 안락함 -2티어, 신규 유입 중단이 적용 중입니다.'
            : '매일 새벽 생존자 1명당 식량 1을 소비합니다. 생산요원 배치, B1 수경재배실, 상점 긴급 보급으로 채우세요.',
          foot: '상단 상점 또는 [B] 지하 수경재배실로 보급 확충'
        })
      };
    }

    if (id === 'ammo-pill') {
      const dSup = st.supplyDaily || { foodIn: 0, foodOut: 0, ammoIn: 0, rocketIn: 0 };
      const armParts = [];
      if ((st.b1ArmoryDmgAdd || 0) > 0) armParts.push(`화기 +${Math.round(st.b1ArmoryDmgAdd * 100)}%`);
      if ((st.b1ArmoryWallHpAdd || 0) > 0) armParts.push(`성벽 +${Math.round(st.b1ArmoryWallHpAdd * 100)}%`);
      if ((st.b1ArmoryDroneHealAdd || 0) > 0) armParts.push(`드론 +${st.b1ArmoryDroneHealAdd}HP`);
      const armLine = armParts.length > 0 ? `병기 공방: ${armParts.join(' · ')}` : '새벽 정산·B1 보급 창고·상점 긴급 보급으로 보충';
      return {
        tone: 'gold',
        html: renderPopoverHtml({
          icon: 'res-ammo',
          iconCls: 'icon-ammo',
          title: '무기 탄약 (탄환 · 로켓)',
          badge: `탄환 ${Math.floor(st.ammo || 0)} · 로켓 ${Math.floor(st.rocket || 0)}`,
          highlight: `탄환 ${Math.floor(st.ammo || 0)}/${st.ammoCap || 140} (+${dSup.ammoIn || 0}) · 로켓 ${Math.floor(st.rocket || 0)}/${st.rocketCap || 40} (+${dSup.rocketIn || 0})`,
          body: '발칸 포대는 탄환, 다연장 로켓은 로켓 탄두를 소모하며 고갈 시 즉시 정지(OFF)됩니다. 유인 초소는 무탄약·무전력 작동.',
          foot: armLine
        })
      };
    }

    if (id === 'dig-ap-pill') {
      const prodCount = (jobs && jobs.prod) || 0;
      const prodRates = (ZS.DATA && ZS.DATA.PROD_RATES) || { digBase: 0.75, digDrill1: 1.0 };
      const hasDrill1 = !!(ZS.Game.getTechLevel && ZS.Game.getTechLevel('b1_drill_1') > 0);
      const digPerProd = hasDrill1 ? prodRates.digDrill1 : prodRates.digBase;
      const digDaily = +((2 + prodCount * digPerProd) * (1 + (st.b1DigApBonusMult || st.b1DigMult || 0))).toFixed(1);
      return {
        tone: 'gold',
        html: renderPopoverHtml({
          icon: 'b1-dig',
          iconCls: 'icon-ap',
          title: '지하 굴착 포인트 (AP)',
          badge: `${Math.floor(st.digAp || 0)}/${st.digApCap || 24} AP`,
          highlight: `매일 새벽 +${digDaily} AP 충전 (기본 +2 · 생산요원 ${prodCount}명)`,
          body: '지하 B1 암반을 굴착할 때 거리별 1~3 AP를 소모합니다. 암반을 파낸 뒤 구역 지정·전술 복도·방폭문으로 연결하세요.',
          foot: '심부 굴착 공법 [T] 및 생산요원 배치로 일일 충전량·최대치 증가'
        })
      };
    }

    if (id === 'hud-hq-box') {
      const hqPos = ZS.DATA && ZS.DATA.HQ_POS;
      const hq = hqPos && st.structGrid && st.structGrid[hqPos.y] && st.structGrid[hqPos.y][hqPos.x];
      const hqInfo = ZS.Game.getHqLevelInfo ? ZS.Game.getHqLevelInfo(st.hqLevel) : { maxHp: 800 };
      const hqHp = hq ? Math.ceil(hq.hp) : 0;
      const hqMax = hq ? hq.maxHp : hqInfo.maxHp;
      const hqPct = hqMax > 0 ? Math.round((hqHp / hqMax) * 100) : 0;
      return {
        tone: 'heal',
        align: 'left',
        html: renderPopoverHtml({
          icon: 'hud-hq',
          title: '전술 지휘 본부',
          badge: `Lv.${st.hqLevel || 1}`,
          highlight: `내구도 ${hqHp} / ${hqMax} (${hqPct}%)`,
          body: '기지의 핵심 지휘 거점입니다. 파괴되면 작전이 실패합니다.',
          foot: '클릭하여 본부 상세 조회 및 증축'
        })
      };
    }

    if (el.classList.contains('power-pill')) {
      const isBlackout = !!(st.isNight && st.blackoutActive);
      return {
        tone: isBlackout ? 'danger' : 'power',
        align: 'left',
        html: renderPopoverHtml({
          icon: isBlackout ? 'state-power-off' : 'res-power',
          iconCls: isBlackout ? 'icon-danger' : 'icon-power',
          title: '배터리 전력',
          badge: isBlackout ? '정전' : `${Math.round(st.power || 0)} / ${st.powerCap || 0}`,
          highlight: formatPowerSubText(st),
          body: '낮에 태양광·풍력으로 충전되며, 밤에 자동 포탑과 전기 조명이 실시간 소모합니다.',
          foot: '유인 초소는 무전력으로 정전 시에도 작동'
        })
      };
    }

    if (id === 'btn-toggle-underground') {
      const unlocked = (st.hqLevel || 1) >= 2 && !!st.undergroundUnlocked;
      const isDay = st.phase === 'day';
      const isUg = st.activeLayer === 'underground';
      const lv2Wave = ZS.Game.getHqUnlockWave ? ZS.Game.getHqUnlockWave(2) : 10;
      const statusText = !unlocked
        ? (st.wave || 1) >= lv2Wave
          ? '잠금 · 본부 Lv.2 증축 필요'
          : `잠금 · WAVE ${lv2Wave} 이후 해금`
        : !isDay
        ? '야간 방어 중 이동 불가'
        : isUg
        ? '현재 지하 B1 쉘터 작전 중'
        : `입장 가능 · 보유 ${Math.floor(st.digAp || 0)}/${st.digApCap || 24} AP`;
      const bodyText = !unlocked
        ? `WAVE ${lv2Wave} 도달 후 지휘 본부를 Lv.2로 증축하면 지하 B1 쉘터가 개방됩니다.`
        : isUg
        ? '클릭하여 지상 본부 레이어로 복귀합니다.'
        : '지하 B1 쉘터를 굴착하고 생활관·연구·보급 시설을 배치합니다.';
      return {
        tone: !unlocked ? 'scrap' : 'gold',
        align: 'left',
        html: renderPopoverHtml({
          icon: 'b1-elevator',
          iconCls: unlocked ? 'icon-ap' : '',
          title: isUg ? '지상 본부 복귀' : '지하 B1 쉘터',
          kbd: 'B',
          highlight: statusText,
          body: bodyText,
          foot: '주간 정비 전용 · 단축키 B'
        })
      };
    }

    if (id === 'btn-toggle-wind-layer') {
      const isUg = st.activeLayer === 'underground';
      const on = !isUg && !!st.showWindOverlay;
      return {
        tone: isUg ? 'scrap' : 'heal',
        html: renderPopoverHtml({
          icon: 'hud-wind',
          title: '강풍 지대 오버레이',
          kbd: 'V',
          highlight: isUg ? '지상 레이어 전용' : on ? '표시 중 (ON)' : '숨김 (OFF)',
          body: '풍력 발전 효율 보너스 지대(주변 +40% · 중심 +70%)를 지형 위에 표시합니다.'
        })
      };
    }

    if (id === 'btn-trader') {
      return {
        tone: 'gold',
        align: 'right',
        html: renderPopoverHtml({
          icon: 'act-trader',
          iconCls: 'icon-coin',
          title: '상점',
          badge: `코인 ${Math.floor(st.coin || 0)}`,
          body: '크레딧 코인으로 전략 자재, 급속 파워셀, 작전 요원, 특수 가구를 거래합니다.',
          foot: '클릭하여 상점 열기'
        })
      };
    }

    if (id === 'btn-open-pop') {
      return {
        tone: 'gold',
        align: 'right',
        html: renderPopoverHtml({
          icon: 'res-agent',
          title: '인구배치',
          kbd: 'P',
          highlight: unassigned > 0 ? `미배정 대기 요원 +${unassigned}명` : `전원 배치 완료 (${st.agents || 0}/${st.popCap || 4}명)`,
          body: `전투 ${jobs.combat || 0} · 연구 ${jobs.research || 0} · 생산 ${jobs.prod || 0} 직무 배치 및 인원을 관리합니다.`
        })
      };
    }

    if (id === 'btn-open-tech') {
      return {
        tone: 'rp',
        align: 'right',
        html: renderPopoverHtml({
          icon: 'res-rp',
          iconCls: 'icon-rp',
          title: '연구',
          kbd: 'T',
          highlight: `보유 연구포인트 ${Math.floor(st.rp || 0)} RP`,
          body: '6계열 연구트랙을 발전시켜 고급 포탑과 기지 인프라를 강화합니다.'
        })
      };
    }

    if (id === 'btn-toggle-recon') {
      const intel = st.nextWaveIntel;
      const isDayIntel = !!(intel && st.phase === 'day');
      const isBossWave = !!(intel && (intel.bossSide != null || (intel.counts && intel.counts.boss > 0)));
      const reconOpen = !!uiState.reconOpen;
      return {
        tone: isBossWave ? 'rp' : 'danger',
        align: 'right',
        html: renderPopoverHtml({
          icon: 'recon-compass',
          title: '정찰 레이더',
          badge: !isDayIntel ? '야간 숨김' : reconOpen ? '표시 중' : '숨김',
          body: !isDayIntel
            ? '야간 방어 중에는 정찰 레이더가 자동으로 숨겨집니다.'
            : '다음 웨이브 침공 방향·적 구성·예상 침공 경로 브리핑 카드를 열고 닫습니다.'
        })
      };
    }

    if (id === 'btn-settings') {
      const sp = document.getElementById('settings-popover');
      if (sp && !sp.classList.contains('hidden')) return null;
      return {
        tone: 'scrap',
        align: 'right',
        html: renderPopoverHtml({
          icon: 'sys-settings',
          title: '메뉴',
          body: '효과음, 화면 흔들림, 카메라 복귀, 작전 가이드, 작전 초기화를 설정합니다.'
        })
      };
    }

    if (id === 'btn-toggle-recon-paths') {
      const showPaths = st.showReconPaths !== false;
      return {
        tone: 'danger',
        align: 'right',
        html: renderPopoverHtml({
          icon: 'recon-route',
          title: '예상 침공 경로선',
          badge: showPaths ? 'ON' : 'OFF',
          body: '전장 위에 표시되는 적 예상 침공 경로 점선을 켜거나 끕니다.'
        })
      };
    }

    if (id === 'btn-repair-all') {
      const rep = ZS.Game.getRepairAllInfo ? ZS.Game.getRepairAllInfo() : { needed: false, woodCost: 0, scrapCost: 0 };
      const costParts = [];
      if (rep.woodCost > 0) costParts.push(`목재 ${rep.woodCost}`);
      if (rep.scrapCost > 0) costParts.push(`고철 ${rep.scrapCost}`);
      return {
        tone: 'heal',
        align: 'right',
        html: renderPopoverHtml({
          icon: 'act-repair',
          iconCls: 'icon-heal',
          title: '기지 일괄 정비',
          badge: rep.needed ? '수리 필요' : '100%',
          highlight: rep.needed ? `필요 자원: ${costParts.join(' · ')}` : '모든 시설 내구도 100%',
          body: '손상된 모든 아군 방어 시설을 한 번에 수리합니다.'
        })
      };
    }

    if (id === 'tool-move') {
      return {
        tone: 'scrap',
        html: renderPopoverHtml({
          icon: 'tool-move',
          title: '시설 이동',
          kbd: 'M',
          body: '낮 동안 이미 설치한 시설을 무료로 다른 위치로 옮깁니다.'
        })
      };
    }

    if (id === 'tool-remove') {
      return {
        tone: 'danger',
        html: renderPopoverHtml({
          icon: 'tool-remove',
          iconCls: 'icon-danger',
          title: '시설 철거',
          kbd: 'X',
          body: '설치한 시설이나 바닥재를 철거하고 건설 비용의 80%를 돌려받습니다.'
        })
      };
    }

    if (id === 'tool-inspect') {
      return {
        tone: 'scrap',
        html: renderPopoverHtml({
          icon: 'tool-inspect',
          title: '시설 조회',
          kbd: 'ESC',
          body: '시설의 상세 능력치, 버프 반경, 전력 수치를 확인합니다.'
        })
      };
    }

    if (id === 'btn-toggle-dock' || id === 'btn-expand-dock') {
      const isExpand = id === 'btn-expand-dock';
      return {
        tone: 'scrap',
        html: renderPopoverHtml({
          icon: isExpand ? 'ui-chevron-up' : 'ui-chevron-down',
          title: isExpand ? '건설 도크 펼치기' : '건설 도크 접기',
          kbd: 'Tab',
          body: '하단 전술 건설 카드덱을 접거나 펼쳐 전장 시야를 확보합니다.'
        })
      };
    }

    if (id === 'btn-speed-0' || id === 'btn-speed-1' || id === 'btn-speed-2') {
      const speedSpecs = {
        'btn-speed-0': {
          tone: 'gold',
          icon: 'act-pause',
          title: '전투 일시정지',
          kbd: 'Space',
          body: '야간 전투 진행을 일시 정지하거나 재개합니다. 정지 중에도 카메라 이동과 시설 상태 확인, 공습·수리 드론 지정이 가능합니다.'
        },
        'btn-speed-1': {
          tone: 'scrap',
          icon: 'act-play',
          title: '전투 1배속',
          kbd: '1',
          body: '표준 전투 속도로 야간 방어전을 진행합니다.'
        },
        'btn-speed-2': {
          tone: 'gold',
          icon: 'act-speed',
          title: '전투 2배속',
          kbd: '2',
          body: '야간 전투 진행 속도를 2배로 가속합니다.'
        }
      };
      const sp = speedSpecs[id];
      return {
        tone: sp.tone,
        align: 'right',
        html: renderPopoverHtml({
          icon: sp.icon,
          title: sp.title,
          kbd: sp.kbd,
          body: sp.body
        })
      };
    }

    if (el.classList.contains('tab-btn')) {
      const b1CatId = el.getAttribute('data-b1-cat');
      const catId = el.getAttribute('data-cat');
      const catDef = b1CatId
        ? (ZS.DATA.B1_CATEGORIES || []).find((c) => c.id === b1CatId)
        : (ZS.DATA.CATEGORIES || []).find((c) => c.id === catId);
      if (catDef) {
        const iconId = catDef.iconId || (b1CatId ? 'b1-ops' : `cat-${catDef.id}`);
        return {
          tone: b1CatId || catDef.id === 'decor' ? 'gold' : catDef.id === 'power' ? 'power' : 'scrap',
          align: 'left',
          html: renderPopoverHtml({
            icon: iconId,
            title: catDef.label,
            body: catDef.desc
          })
        };
      }
    }

    if (el.classList.contains('item-card')) {
      const b1ToolId = el.getAttribute('data-b1-tool');
      if (b1ToolId) {
        const toolDef = (ZS.DATA.B1_TOOLS || []).find((t) => t.id === b1ToolId);
        if (toolDef) {
          return {
            tone: 'gold',
            html: renderPopoverHtml({
              icon: toolDef.iconId || 'b1-dig',
              iconCls: 'icon-ap',
              title: toolDef.name,
              badge: toolDef.costLabel || '',
              highlight: toolDef.tag || '',
              body: toolDef.desc || ''
            })
          };
        }
      }
      const itemId = el.getAttribute('data-item-id');
      const def = itemId && ZS.DATA.ITEMS ? ZS.DATA.ITEMS[itemId] : null;
      if (def) {
        const tagInfo = U.getCardTagInfo ? U.getCardTagInfo(def) : null;
        const tagText = tagInfo ? tagInfo.html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim() : '';
        const hotkeyEl = el.querySelector('.card-hotkey');
        const reqTechId = ZS.Game.getItemRequiredTech ? ZS.Game.getItemRequiredTech(def.id) : null;
        const techDef = reqTechId && ZS.DATA.TECH_TREE ? ZS.DATA.TECH_TREE[reqTechId] : null;
        const techLv = reqTechId && ZS.Game.getTechLevel ? ZS.Game.getTechLevel(reqTechId) : 1;
        const isTechLocked = !!(reqTechId && techLv <= 0 && el.classList.contains('locked'));
        const isElectric = !!(def.requiresPower || def.subType === 'power' || def.subType === 'turret');
        const tone = isElectric ? 'power' : isTechLocked ? 'rp' : def.category === 'decor' || def.cozy ? 'gold' : 'scrap';
        let foot = '';
        if (def.unlockedByBoss && !st.bossDefeated) {
          foot = '해금 조건: WAVE 5 보스 격파';
        } else if (isTechLocked && techDef) {
          const reqCost = ZS.Game.getTechCost ? ZS.Game.getTechCost(reqTechId) : techDef.costRp;
          foot = `필요 연구: ${techDef.name}${reqCost != null ? ` (${reqCost} RP)` : ''}`;
        }
        return {
          tone,
          html: renderPopoverHtml({
            title: def.name,
            kbd: hotkeyEl ? hotkeyEl.textContent.trim() : '',
            highlight: tagText,
            body: def.desc || '',
            foot
          })
        };
      }
    }

    return buildGenericFallbackSpec(el, rawFallback);
  }

  function findTooltipTarget(rawTarget, clientX, clientY) {
    if (rawTarget && rawTarget.nodeType === 1) {
      const hit = rawTarget.closest(TOOLTIP_TARGET_SELECTOR);
      if (hit && hit.id !== 'hud-popover') {
        const st = ZS.Game && ZS.Game.state;
        const isPrimaryCandidate =
          hit.id === 'hud-division-badge' ||
          hit.id === 'hud-hq-box' ||
          hit.id === 'cozy-pill' ||
          hit.classList.contains('power-pill') ||
          hit.classList.contains('res-cell') ||
          hit.classList.contains('item-card') ||
          hit.classList.contains('tab-btn') ||
          hit.tagName === 'BUTTON' ||
          hit.hasAttribute('data-pop-title') ||
          hit.hasAttribute('data-oz-title') ||
          hit.hasAttribute('title');
        if (isPrimaryCandidate && buildUnifiedTooltipSpec(hit, st)) {
          return hit;
        }
      }
      // Hit-test disabled <button disabled> inside container elements (browser skips pointer events on disabled buttons)
      const container = rawTarget.closest('.tl-view-row, .tr-controls-row, .day-cta-stack, .night-cta-stack, .detail-actions, .comp-actions, .detail-meta-row, .detail-action-row, .dock-tools, .settings-pop-list, #hud-top-left, #hud-top-right, #detail-bar, #build-dock, #bottom-right-cta');
      if (container) {
        const disabledBtns = container.querySelectorAll('button:disabled');
        for (let i = 0; i < disabledBtns.length; i++) {
          const btn = disabledBtns[i];
          const r = btn.getBoundingClientRect();
          if (r.width > 0 && r.height > 0 && clientX >= r.left && clientX <= r.right && clientY >= r.top && clientY <= r.bottom) {
            const st = ZS.Game && ZS.Game.state;
            if (buildUnifiedTooltipSpec(btn, st)) return btn;
          }
        }
      }
    }
    return null;
  }

  function positionUnifiedPopover(popEl, anchorEl, spec) {
    const r = anchorEl.getBoundingClientRect();
    const vw = window.innerWidth || 1280;
    const vh = window.innerHeight || 720;
    const popW = popEl.offsetWidth;
    const popH = popEl.offsetHeight;
    const margin = 12;
    const gap = 10;

    let left;
    if (spec.align === 'left') {
      left = r.left;
    } else if (spec.align === 'right') {
      left = r.right - popW;
    } else {
      left = r.left + r.width / 2 - popW / 2;
    }
    left = Math.max(margin, Math.min(vw - popW - margin, left));

    const preferAbove = r.top + r.height / 2 > vh * 0.55;
    let anchorTop = r.top;
    if (preferAbove && anchorEl.classList.contains('item-card')) {
      const dockEl = anchorEl.closest('#build-dock');
      const tabsEl = dockEl && dockEl.querySelector('#category-tabs');
      if (tabsEl) {
        const tr = tabsEl.getBoundingClientRect();
        if (tr.width > 0 && tr.height > 0 && tr.top < anchorTop) {
          anchorTop = tr.top;
        }
      }
    }
    let top = preferAbove ? anchorTop - popH - gap : r.bottom + gap;
    if (preferAbove && top < margin) {
      top = Math.min(vh - popH - margin, r.bottom + gap);
    } else if (!preferAbove && top + popH > vh - margin) {
      top = Math.max(margin, anchorTop - popH - gap);
    }
    top = Math.max(margin, Math.min(vh - popH - margin, top));

    popEl.style.left = `${Math.round(left)}px`;
    popEl.style.top = `${Math.round(top)}px`;
  }

  function showUnifiedTooltip(anchorEl) {
    const popEl = document.getElementById('hud-popover');
    if (!popEl || !anchorEl) return;
    if (uiState.mainMenuOpen && !anchorEl.closest('#main-menu-overlay')) {
      hideUnifiedTooltip();
      return;
    }
    const st = ZS.Game && ZS.Game.state;
    const spec = buildUnifiedTooltipSpec(anchorEl, st);
    if (!spec || !spec.html) {
      hideUnifiedTooltip();
      return;
    }

    activeHoverAnchor = anchorEl;
    const cls = ['oz-popover', `tone-${spec.tone || 'scrap'}`];
    if (spec.wide) cls.push('wide');
    if (spec.compact) cls.push('compact');
    popEl.className = cls.join(' ');
    popEl.innerHTML = spec.html;
    popEl.setAttribute('aria-hidden', 'false');
    positionUnifiedPopover(popEl, anchorEl, spec);
    void popEl.offsetHeight;
    popEl.classList.add('visible');
  }

  function hideUnifiedTooltip() {
    activeHoverAnchor = null;
    const popEl = document.getElementById('hud-popover');
    if (!popEl) return;
    popEl.classList.remove('visible');
    popEl.classList.add('hidden');
    popEl.setAttribute('aria-hidden', 'true');
  }

  function initUnifiedTooltips() {
    sweepNativeTitles(document.body);
    if (tooltipsBound) return;
    tooltipsBound = true;

    if (typeof MutationObserver === 'function' && !tooltipObserver) {
      tooltipObserver = new MutationObserver((mutations) => {
        for (let i = 0; i < mutations.length; i++) {
          const m = mutations[i];
          if (m.type === 'attributes' && m.attributeName === 'title') {
            harvestNativeTitle(m.target);
          } else if (m.type === 'childList' && m.addedNodes) {
            for (let j = 0; j < m.addedNodes.length; j++) {
              const node = m.addedNodes[j];
              if (node && node.nodeType === 1 && node.id !== 'hud-popover') {
                sweepNativeTitles(node);
              }
            }
          }
        }
      });
      tooltipObserver.observe(document.body, {
        subtree: true,
        childList: true,
        attributes: true,
        attributeFilter: ['title']
      });
    }

    const handlePointerHover = (e) => {
      const target = findTooltipTarget(e.target, e.clientX, e.clientY);
      if (target) {
        if (target !== activeHoverAnchor || document.getElementById('hud-popover')?.classList.contains('hidden')) {
          showUnifiedTooltip(target);
        }
      } else if (activeHoverAnchor) {
        hideUnifiedTooltip();
      }
    };

    document.addEventListener('pointermove', handlePointerHover, true);
    document.addEventListener('pointerover', handlePointerHover, true);

    document.addEventListener('focusin', (e) => {
      const target = findTooltipTarget(e.target, 0, 0);
      if (target && (target.matches(':focus-visible') || target.id === 'hud-division-badge')) {
        showUnifiedTooltip(target);
      }
    }, true);

    document.addEventListener('focusout', (e) => {
      if (activeHoverAnchor && e.target === activeHoverAnchor) {
        hideUnifiedTooltip();
      }
    }, true);

    document.addEventListener('pointerdown', hideUnifiedTooltip, true);
    document.addEventListener('scroll', hideUnifiedTooltip, true);
    document.addEventListener('keydown', hideUnifiedTooltip, true);
    window.addEventListener('blur', hideUnifiedTooltip);
    document.addEventListener('mouseout', (e) => {
      if (!e.relatedTarget) hideUnifiedTooltip();
    });
  }

  Object.assign(U, {
    ozIcon,
    escapeHtml,
    formatInlineCostHtml,
    formatPowerSubText,
    syncNightPhaseAndPowerHud,
    syncDivisionBadge,
    syncUndergroundToggleButton,
    onLayerChanged,
    updateHud,
    updateCombatHud,
    renderReconCard,
    isWaveBriefingPanelOpen,
    openWaveBriefingPanel,
    closeWaveBriefingPanel,
    toggleWaveBriefingPanel,
    completeBriefingStepBySelector,
    onBriefingMoveStateChanged,
    onBriefingMoveCompleted,
    onTutorialStateChanged,
    markTutorialStepAck,
    notifyTutorialCameraZoom,
    notifyTutorialCameraPan,
    getTutorialCanvasConstraint,
    getTutorialWaveBlockReason,
    getPopTutorialGoalHtml,
    isNightTourActive,
    advanceW1NightTour,
    syncBriefingCanvasCallout,
    refreshBriefingCallout,
    hideBriefingCallout,
    showInvasionAlert,
    showWaveBanner,
    isWaveReportModalOpen,
    openWaveReportModal,
    closeWaveReportModal,
    updateLiveNightNumbers,
    initUnifiedTooltips,
    hideUnifiedTooltip,
    initDebugToolbar
  });
})();
