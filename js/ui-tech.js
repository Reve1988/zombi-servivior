window.ZS = window.ZS || {};

(function () {
  const U = ZS._UI;
  const { ozIcon, escapeHtml } = U;

  let selectedTechId = null;

  // Virtual SVG graph coordinates (viewBox 0 0 1000 980; left track rail 0..116, 5 tier lanes 116..1000)
  const TECH_VIEW_H = 980;
  const TECH_TRACK_DIVIDERS = [76, 260, 388, 736, 912];

  const TECH_GRAPH_META = {
    // 1) 방벽
    def_t1: {
      icon: 'tech-shield',
      shortLabel: '헤스코 방벽',
      x: 381,
      y: 38,
      chips: [
        { icon: 'stat-unlock', tone: 'heal', text: '헤스코 방벽 Lv.2' },
        { icon: 'gate', tone: 'heal', text: '전술 게이트 · 트랩 Lv.2' },
        { icon: 'wall-upgrade', tone: 'gold', text: '방벽 상부 거치 개방' }
      ]
    },
    def_t2: {
      icon: 'tech-spike',
      shortLabel: '강철 콘크리트',
      x: 558,
      y: 38,
      chips: [
        { icon: 'stat-unlock', tone: 'heal', text: '강철 콘크리트 방벽 Lv.3' },
        { icon: 'emp-stun', tone: 'heal', text: '콘크리트 게이트·고전압 트랩' },
        { icon: 'stat-dmg', tone: 'gold', text: '근접 반사·둔화 강화' }
      ]
    },
    def_repeat: {
      icon: 'tech-repeat',
      shortLabel: '복합 장갑',
      x: 912,
      y: 38,
      chips: [
        { icon: 'tech-shield', tone: 'heal', text: '레벨당 방벽 HP +15%' },
        { icon: 'tech-spike', tone: 'heal', text: '레벨당 반사·트랩 피해 +12%' },
        { icon: 'stat-unlock', tone: 'muted', text: '최대 5단계 반복 연구' }
      ]
    },

    // 2) 보병 화기
    inf_sniper: {
      icon: 'tech-sniper',
      shortLabel: '감시탑 Lv.1',
      x: 204,
      y: 168,
      chips: [
        { icon: 'stat-unlock', tone: 'gold', text: '간이 저격 감시탑 배치' },
        { icon: 'stat-range', tone: 'gold', text: '무전력 장거리 대물 저격' },
        { icon: 'res-agent', tone: 'muted', text: '전투요원 1명 배치' }
      ]
    },
    inf_bunker_2: {
      icon: 'tech-rifle',
      shortLabel: '벙커 Lv.2',
      x: 381,
      y: 112,
      chips: [
        { icon: 'stat-unlock', tone: 'gold', text: '전술벙커 Lv.2 강화' },
        { icon: 'res-agent', tone: 'gold', text: '전투요원 최대 3명' },
        { icon: 'state-unpowered', tone: 'muted', text: '정전 면역 무전력 화기' }
      ]
    },
    inf_sniper_2: {
      icon: 'tech-sniper',
      shortLabel: '감시탑 Lv.2',
      x: 381,
      y: 168,
      chips: [
        { icon: 'stat-unlock', tone: 'gold', text: '저격 감시탑 Lv.2 강화' },
        { icon: 'res-agent', tone: 'gold', text: '전투요원 최대 2명' },
        { icon: 'stat-range', tone: 'muted', text: '원거리·보스·고속 우선 저격' }
      ]
    },
    inf_shotgun_2: {
      icon: 'cat-defense',
      shortLabel: '초소 Lv.2',
      x: 381,
      y: 224,
      chips: [
        { icon: 'stat-unlock', tone: 'gold', text: '경계초소 Lv.2 강화' },
        { icon: 'res-agent', tone: 'gold', text: '전투요원 최대 2명' },
        { icon: 'stat-dmg', tone: 'muted', text: '근접 산탄 화력 증강' }
      ]
    },
    inf_bunker_3: {
      icon: 'tech-specops',
      shortLabel: '벙커 Lv.3',
      x: 558,
      y: 112,
      chips: [
        { icon: 'stat-unlock', tone: 'gold', text: '강화벙커 Lv.3 특수 개조' },
        { icon: 'stat-dmg', tone: 'gold', text: '전술 2점사 · 최대 4명' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.3 (W20) 인가' }
      ]
    },
    inf_sniper_3: {
      icon: 'tech-sniper',
      shortLabel: '감시탑 Lv.3',
      x: 558,
      y: 168,
      chips: [
        { icon: 'stat-unlock', tone: 'gold', text: '정밀 저격 감시탑 Lv.3' },
        { icon: 'stat-range', tone: 'gold', text: '사거리 +1.0 · 2기 관통탄' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.3 (W20) 인가' }
      ]
    },
    inf_shotgun_3: {
      icon: 'tech-specops',
      shortLabel: '초소 Lv.3',
      x: 558,
      y: 224,
      chips: [
        { icon: 'stat-unlock', tone: 'gold', text: '요새초소 Lv.3 특수 개조' },
        { icon: 'stat-dmg', tone: 'gold', text: '중산탄 6펠릿 · 넉백 0.2칸' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.3 (W20) 인가' }
      ]
    },
    inf_repeat: {
      icon: 'tech-repeat',
      shortLabel: '정밀 탄약',
      x: 912,
      y: 168,
      chips: [
        { icon: 'stat-dmg', tone: 'gold', text: '레벨당 요원 진지 공격력 +12%' },
        { icon: 'tech-sniper', tone: 'gold', text: '레벨당 치명타율 +3%p' },
        { icon: 'stat-unlock', tone: 'muted', text: '최대 5단계 반복 연구' }
      ]
    },

    // 3) 자동 화기
    tur_vulcan: {
      icon: 'tech-vulcan',
      shortLabel: '자동포탑 Lv.1',
      x: 381,
      y: 295,
      chips: [
        { icon: 'stat-unlock', tone: 'orange', text: '기본자동포탑 배치' },
        { icon: 'stat-dmg', tone: 'orange', text: '무인 고속 자동 사격' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.2 (W10) 인가' }
      ]
    },
    tur_vulcan_2: {
      icon: 'tech-turret2',
      shortLabel: '자동포탑 Lv.2',
      x: 558,
      y: 295,
      chips: [
        { icon: 'stat-unlock', tone: 'orange', text: '장갑자동포탑 Lv.2 강화' },
        { icon: 'stat-dmg', tone: 'orange', text: '화력 및 내구도 증강' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.3 (W20) 인가' }
      ]
    },
    tur_missile: {
      icon: 'tech-missile',
      shortLabel: '로켓포대 Lv.1',
      x: 558,
      y: 353,
      chips: [
        { icon: 'stat-unlock', tone: 'orange', text: '경량로켓포대 배치' },
        { icon: 'stat-range', tone: 'orange', text: '산맥 너머 2연장 곡사 포격' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.3 (W20) 인가' }
      ]
    },
    tur_vulcan_3: {
      icon: 'tech-turret3',
      shortLabel: '자동포탑 Lv.3',
      x: 735,
      y: 295,
      chips: [
        { icon: 'stat-unlock', tone: 'orange', text: '레이더자동포탑 Lv.3' },
        { icon: 'stat-dmg', tone: 'orange', text: '초전도 급탄 · 치명타 +15%p' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.4 (W35) 인가' }
      ]
    },
    tur_missile_2: {
      icon: 'tech-missile',
      shortLabel: '로켓포대 Lv.2',
      x: 735,
      y: 353,
      chips: [
        { icon: 'stat-unlock', tone: 'orange', text: '전술로켓포대 Lv.2 강화' },
        { icon: 'stat-dmg', tone: 'orange', text: '3연장 광역 일제 포격' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.4 (W35) 인가' }
      ]
    },
    tur_missile_3: {
      icon: 'tech-turret3',
      shortLabel: '로켓포대 Lv.3',
      x: 868,
      y: 353,
      chips: [
        { icon: 'stat-unlock', tone: 'orange', text: '다연장로켓포대 Lv.3' },
        { icon: 'stat-dmg', tone: 'orange', text: '6연장 융단 포격 특수 개조' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.5 (W50) 인가' }
      ]
    },
    tur_repeat: {
      icon: 'tech-repeat',
      shortLabel: '화력 관제',
      x: 954,
      y: 295,
      chips: [
        { icon: 'stat-dmg', tone: 'orange', text: '레벨당 자동포탑·로켓 화력 +12%' },
        { icon: 'res-power', tone: 'orange', text: '레벨당 사격 전력 소모 -6%' },
        { icon: 'stat-unlock', tone: 'muted', text: '최대 5단계 반복 연구' }
      ]
    },

    // 4) 인프라
    inf_workshop: {
      icon: 'b1-supply',
      shortLabel: '보급소 Lv.1',
      x: 158,
      y: 427,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '임시보급소 건설 가능' },
        { icon: 'res-ammo', tone: 'gold', text: '생산 슬롯 +2 · 탄환 +8' },
        { icon: 'res-rp', tone: 'muted', text: '탄환 용량 +30 · 무전력' }
      ]
    },
    inf_workshop_2: {
      icon: 'b1-supply',
      shortLabel: '보급소 Lv.2',
      x: 381,
      y: 427,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '야전보급소 Lv.2 증축' },
        { icon: 'res-ammo', tone: 'gold', text: '생산 +4자리 · 탄환 +15' },
        { icon: 'hud-hq', tone: 'muted', text: '탄환 용량 +60 · 안락함 +6' }
      ]
    },
    inf_workshop_3: {
      icon: 'b1-supply',
      shortLabel: '보급소 Lv.3',
      x: 558,
      y: 427,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '군수보급소 Lv.3 증축' },
        { icon: 'res-ammo', tone: 'gold', text: '생산 +6자리 · 탄환 +24' },
        { icon: 'hud-hq', tone: 'muted', text: '탄환 용량 +100 · 안락함 +10' }
      ]
    },
    inf_workshop_4: {
      icon: 'b1-industry',
      shortLabel: '보급소 Lv.4',
      x: 735,
      y: 427,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '통합보급소 Lv.4 최종 증축' },
        { icon: 'res-ammo', tone: 'gold', text: '생산 +9자리 · 탄환 +36' },
        { icon: 'res-cozy', tone: 'muted', text: '탄환 용량 +150 · 안락함 +16' }
      ]
    },
    inf_lab_2: {
      icon: 'b1-lab',
      shortLabel: '연구소 Lv.2',
      x: 381,
      y: 481,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '야전연구소 Lv.2 증축' },
        { icon: 'res-rp', tone: 'rp', text: '연구 직무 +4자리' },
        { icon: 'res-cozy', tone: 'muted', text: '안락함 +7 · 내구도 220' }
      ]
    },
    inf_lab_3: {
      icon: 'b1-lab',
      shortLabel: '연구소 Lv.3',
      x: 558,
      y: 481,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '군사연구소 Lv.3 증축' },
        { icon: 'res-rp', tone: 'rp', text: '연구 직무 +6자리' },
        { icon: 'res-cozy', tone: 'muted', text: '안락함 +11 · 내구도 340' }
      ]
    },
    inf_lab_4: {
      icon: 'res-rp',
      shortLabel: '연구소 Lv.4',
      x: 735,
      y: 481,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '첨단국방연구소 Lv.4' },
        { icon: 'res-rp', tone: 'rp', text: '연구 직무 +9자리' },
        { icon: 'res-cozy', tone: 'muted', text: '안락함 +17 · 내구도 470' }
      ]
    },
    inf_barracks_2: {
      icon: 'b1-quarters',
      shortLabel: '막사 Lv.2',
      x: 345,
      y: 535,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '임시막사 Lv.2 증축' },
        { icon: 'res-agent', tone: 'gold', text: '요원 수용 +5명' },
        { icon: 'res-cozy', tone: 'muted', text: '안락함 +10 · 야간 조명' }
      ]
    },
    inf_barracks_3: {
      icon: 'b1-quarters',
      shortLabel: '막사 Lv.3',
      x: 558,
      y: 535,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '군용막사 Lv.3 증축' },
        { icon: 'res-agent', tone: 'gold', text: '요원 수용 +9명' },
        { icon: 'res-cozy', tone: 'muted', text: '안락함 +18 · 내구도 310' }
      ]
    },
    inf_barracks_4: {
      icon: 'b1-quarters',
      shortLabel: '막사 Lv.4',
      x: 735,
      y: 535,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '통합막사 Lv.4 최종 증축' },
        { icon: 'res-agent', tone: 'gold', text: '요원 수용 +14명' },
        { icon: 'res-cozy', tone: 'muted', text: '안락함 +28 · 내구도 420' }
      ]
    },
    inf_amenities: {
      icon: 'b1-lounge',
      shortLabel: '편의시설',
      x: 433,
      y: 589,
      chips: [
        { icon: 'cat-decor', tone: 'rp', text: '공원 · 광장 건설 가능' },
        { icon: 'res-cozy', tone: 'gold', text: '안락함 +10 / +16 상승' },
        { icon: 'stat-unlock', tone: 'muted', text: '생존자 사기·전투력 보너스' }
      ]
    },
    inf_flood_1: {
      icon: 'phase-day',
      shortLabel: '탐조등 Lv.1',
      x: 250,
      y: 643,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '전술 탐조등 배치' },
        { icon: 'stat-range', tone: 'gold', text: '전방 5.5칸 · 사거리 +12%' },
        { icon: 'stat-dmg', tone: 'muted', text: '반경 치명타 +10%' }
      ]
    },
    inf_flood_2: {
      icon: 'phase-day',
      shortLabel: '탐조등 Lv.2',
      x: 381,
      y: 643,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '고출력 전술 탐조등 Lv.2' },
        { icon: 'stat-range', tone: 'gold', text: '전방 7.5칸 · 사거리 +18%' },
        { icon: 'stat-dmg', tone: 'muted', text: '반경 치명타 +15%' }
      ]
    },
    inf_flood_3: {
      icon: 'phase-day',
      shortLabel: '탐조등 Lv.3',
      x: 558,
      y: 643,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '초고휘도 전술 탐조등 Lv.3' },
        { icon: 'stat-range', tone: 'gold', text: '전방 9.8칸 · 사거리 +25%' },
        { icon: 'stat-dmg', tone: 'muted', text: '반경 치명타 +22%' }
      ]
    },
    inf_repair_1: {
      icon: 'act-repair',
      shortLabel: '수리소 Lv.1',
      x: 250,
      y: 697,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '간이수리소 배치' },
        { icon: 'act-repair', tone: 'heal', text: '반경 2.2칸 +2.5 HP/s' },
        { icon: 'res-cozy', tone: 'muted', text: '안락함 +5 · 무전력' }
      ]
    },
    inf_repair_2: {
      icon: 'act-repair',
      shortLabel: '수리소 Lv.2',
      x: 381,
      y: 697,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '전술수리소 Lv.2 강화' },
        { icon: 'act-repair', tone: 'heal', text: '반경 2.6칸 +5.0 HP/s' },
        { icon: 'res-cozy', tone: 'muted', text: '안락함 +9 · 내구도 230' }
      ]
    },
    inf_repair_3: {
      icon: 'skill-drone',
      shortLabel: '수리소 Lv.3',
      x: 558,
      y: 697,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '무인정비소 Lv.3 강화' },
        { icon: 'skill-drone', tone: 'heal', text: '반경 3.2칸 +9.5 HP/s' },
        { icon: 'phase-day', tone: 'muted', text: '야간 조명 · 안락함 +15' }
      ]
    },

    // 5) 전기
    pwr_set_1: {
      icon: 'res-power',
      shortLabel: '전력세트 Lv.1',
      x: 381,
      y: 824,
      chips: [
        { icon: 'tech-solar', tone: 'rp', text: '태양광 · 풍력 발전기 배치' },
        { icon: 'tech-battery', tone: 'rp', text: '야전축전지 건설 가능' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.2 (W10) 인가' }
      ]
    },
    pwr_solar_2: {
      icon: 'tech-solar',
      shortLabel: '태양광 Lv.2',
      x: 558,
      y: 768,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '중형 태양광 발전기 Lv.2' },
        { icon: 'res-power', tone: 'gold', text: '주간 충전 +58 · 용량 +30' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.3 (W20) 인가' }
      ]
    },
    pwr_wind_2: {
      icon: 'hud-wind',
      shortLabel: '풍력 Lv.2',
      x: 558,
      y: 824,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '중형 풍력 발전기 Lv.2' },
        { icon: 'res-power', tone: 'gold', text: '야간 +1.45/s · 주간 +30' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.3 (W20) 인가' }
      ]
    },
    pwr_battery_2: {
      icon: 'tech-battery',
      shortLabel: '배터리 Lv.2',
      x: 558,
      y: 880,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '군용축전지 Lv.2 강화' },
        { icon: 'res-power', tone: 'gold', text: '전력 용량 +145 · 주간 +10' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.3 (W20) 인가' }
      ]
    },
    pwr_solar_3: {
      icon: 'tech-solar',
      shortLabel: '태양광 Lv.3',
      x: 735,
      y: 768,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '대형 태양광 발전기 Lv.3' },
        { icon: 'res-power', tone: 'gold', text: '주간 충전 +110 · 용량 +50' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.4 (W35) 인가' }
      ]
    },
    pwr_wind_3: {
      icon: 'hud-wind',
      shortLabel: '풍력 Lv.3',
      x: 735,
      y: 824,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '대형 풍력 발전기 Lv.3' },
        { icon: 'res-power', tone: 'gold', text: '야간 +2.60/s · 주간 +55' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.4 (W35) 인가' }
      ]
    },
    pwr_battery_3: {
      icon: 'tech-battery',
      shortLabel: '배터리 Lv.3',
      x: 735,
      y: 880,
      chips: [
        { icon: 'stat-unlock', tone: 'rp', text: '전력저장소 Lv.3 강화' },
        { icon: 'res-power', tone: 'gold', text: '전력 용량 +280 · 주간 +20' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.4 (W35) 인가' }
      ]
    },
    infra_repeat: {
      icon: 'tech-repeat',
      shortLabel: 'ESS 전력망',
      x: 912,
      y: 824,
      chips: [
        { icon: 'res-power', tone: 'rp', text: '레벨당 충전량 · 용량 +10%' },
        { icon: 'hud-hq', tone: 'rp', text: '본부 · 태양광 · 풍력 · 배터리' },
        { icon: 'stat-unlock', tone: 'muted', text: '최대 5단계 반복 연구' }
      ]
    },

    // 6) 지하
    b1_drill_1: {
      icon: 'tech-drill1',
      shortLabel: '심부 굴착',
      x: 381,
      y: 946,
      chips: [
        { icon: 'b1-dig', tone: 'amber', text: '생산요원 굴착력 1.2→1.6 AP' },
        { icon: 'b1-ops', tone: 'amber', text: 'AP 이월 상한 +8 증가' },
        { icon: 'res-scrap', tone: 'gold', text: '매몰 전리품 획득 +25%' }
      ]
    },
    b1_gadgets_adv: {
      icon: 'tech-b1gear',
      shortLabel: '고급 쉘터',
      x: 558,
      y: 946,
      chips: [
        { icon: 'stat-unlock', tone: 'amber', text: '로켓 조립·양액 탱크 인가' },
        { icon: 'b1-armory', tone: 'orange', text: '장갑 용접·드론 정비 개방' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.3 (W20) 인가' }
      ]
    },
    b1_drill_2: {
      icon: 'tech-drill2',
      shortLabel: '레이저 파쇄',
      x: 735,
      y: 946,
      chips: [
        { icon: 'b1-dig', tone: 'amber', text: '심부 현무암 소모 3→2 AP' },
        { icon: 'res-rp', tone: 'rp', text: '기지 전역 RP 획득량 +15%' },
        { icon: 'hud-hq', tone: 'muted', text: '본부 Lv.4 (W35) 인가' }
      ]
    }
  };

  const TRACK_Y_POS = {
    defense_eng: 38,
    infantry_weap: 168,
    auto_turret: 324,
    infra: 562,
    power: 824,
    bunker_eng: 946
  };

  function isPopModalOpen() {
    const modal = document.getElementById('pop-modal');
    return !!(modal && !modal.classList.contains('hidden'));
  }

  function isTechModalOpen() {
    const modal = document.getElementById('tech-modal');
    return !!(modal && !modal.classList.contains('hidden'));
  }

  function isAnyPopTechModalOpen() {
    return isPopModalOpen() || isTechModalOpen();
  }

  function openPopModal() {
    const popModal = document.getElementById('pop-modal');
    const techModal = document.getElementById('tech-modal');
    if (techModal) techModal.classList.add('hidden');
    if (!popModal) return;
    renderPopModal();
    popModal.classList.remove('hidden');
  }

  function closePopModal() {
    const popModal = document.getElementById('pop-modal');
    if (popModal) popModal.classList.add('hidden');
  }

  function togglePopModal() {
    if (isPopModalOpen()) {
      closePopModal();
      return false;
    }
    openPopModal();
    return true;
  }

  function getDefaultSelectedTechId(st) {
    const tree = (ZS.DATA && ZS.DATA.TECH_TREE) || {};
    const order = (ZS.DATA && ZS.DATA.TECH_ORDER) || Object.keys(tree);
    if (selectedTechId && tree[selectedTechId]) {
      return selectedTechId;
    }
    for (let i = 0; i < order.length; i++) {
      const id = order[i];
      if (ZS.Game.canResearchTech && ZS.Game.canResearchTech(id).ok) {
        return id;
      }
    }
    if (tree.inf_sniper && (!st || (st.hqLevel || 1) <= 1)) return 'inf_sniper';
    return order[0] || null;
  }

  function openTechModal(focusTechId) {
    const popModal = document.getElementById('pop-modal');
    const techModal = document.getElementById('tech-modal');
    if (popModal) popModal.classList.add('hidden');
    if (!techModal) return;
    if (focusTechId && ZS.DATA && ZS.DATA.TECH_TREE && ZS.DATA.TECH_TREE[focusTechId]) {
      selectedTechId = focusTechId;
    } else if (!selectedTechId || !(ZS.DATA && ZS.DATA.TECH_TREE && ZS.DATA.TECH_TREE[selectedTechId])) {
      selectedTechId = getDefaultSelectedTechId(ZS.Game.state);
    }
    renderTechModal();
    techModal.classList.remove('hidden');
  }

  function closeTechModal() {
    const techModal = document.getElementById('tech-modal');
    if (techModal) techModal.classList.add('hidden');
  }

  function toggleTechModal(focusTechId) {
    if (isTechModalOpen()) {
      closeTechModal();
      return false;
    }
    openTechModal(focusTechId);
    return true;
  }

  function closeAllPopTechModals() {
    closePopModal();
    closeTechModal();
  }

  function renderOpenPopTechModals() {
    if (isPopModalOpen()) renderPopModal();
    if (isTechModalOpen()) renderTechModal();
  }

  // Strict unassigned-pool check: NEVER steal from another assigned role
  function canAdjustRoleUp(st) {
    const jobs = st.jobs || { combat: st.agents, research: 0, prod: 0 };
    const used = (jobs.combat || 0) + (jobs.research || 0) + (jobs.prod || 0);
    return (st.agents || 0) > used;
  }

  function fmtPopDec(v) {
    const n = +Number(v || 0).toFixed(1);
    return Number.isInteger(n) ? String(n) : n.toFixed(1);
  }

  function getDailyRpPreview(st) {
    const jobs = st.jobs || { combat: st.popUsed || 0, research: 0, prod: 0 };
    const hqInfo = ZS.Game.getHqLevelInfo ? ZS.Game.getHqLevelInfo(st.hqLevel) : { baseRpPerScientist: 0.8 };
    const drill2Lv = ZS.Game.getTechLevel ? ZS.Game.getTechLevel('b1_drill_2') : 0;
    const rawRp = (jobs.research || 0) * (hqInfo.baseRpPerScientist || 0.8) + (st.b1LabFlatRp || 0) + (st.b1LabFlatPerWaveRp || 0);
    const rpMult = 1 + (st.b1LabMult || 0) + (drill2Lv > 0 ? 0.15 : 0);
    const starveMult = st.starving ? (1 - ((ZS.DATA.SUPPLY_RULES && ZS.DATA.SUPPLY_RULES.starveOutputPenalty) || 0.35)) : 1.0;
    return +(rawRp * rpMult * starveMult).toFixed(1);
  }

  function renderPopModal() {
    const body = document.getElementById('pop-modal-body');
    const st = ZS.Game.state;
    if (!body || !st) return;

    const jobs = st.jobs || { combat: st.popUsed || 0, research: 0, prod: 0 };
    const caps = st.jobCaps || { combat: 2, research: 2, prod: 2 };
    const hqInfo = ZS.Game.getHqLevelInfo ? ZS.Game.getHqLevelInfo(st.hqLevel) : { baseRpPerScientist: 0.8 };
    const totalAgents = Math.max(0, st.agents || 0);
    const popUsed = Math.max(0, st.popUsed || 0);
    const assigned = (jobs.combat || 0) + (jobs.research || 0) + (jobs.prod || 0);
    const unassigned = Math.max(0, totalAgents - assigned);
    const canAddAny = canAdjustRoleUp(st);

    const totalBadge = document.getElementById('pop-modal-total-badge');
    if (totalBadge) {
      totalBadge.innerHTML = `${ozIcon('res-agent', 15, 'icon-coin')}<span>총 인원 ${totalAgents} / ${st.popCap || 10}명</span>`;
    }

    const drill1Lv = ZS.Game.getTechLevel ? ZS.Game.getTechLevel('b1_drill_1') : 0;
    const rpPerScientist = hqInfo.baseRpPerScientist || 0.8;
    const rpGainPreview = getDailyRpPreview(st);

    const prodRates = (ZS.DATA && ZS.DATA.PROD_RATES) || { woodPerWorker: 2.0, scrapPerWorker: 1.5, foodPerWorker: 1.5, ammoPerWorker: 2.0, digBase: 1.2, digDrill1: 1.6 };
    const prodCount = jobs.prod || 0;
    const starveMult = st.starving ? (1 - ((ZS.DATA.SUPPLY_RULES && ZS.DATA.SUPPLY_RULES.starveOutputPenalty) || 0.35)) : 1.0;
    const prodWoodPreview = +((prodCount * prodRates.woodPerWorker + (st.b1SupplyWood || 0) + (st.b1SupplyProdWood || 0)) * starveMult).toFixed(1);
    const prodScrapPreview = +((prodCount * prodRates.scrapPerWorker + (st.b1SupplyScrap || 0) + (st.b1SupplyProdScrap || 0)) * starveMult).toFixed(1);
    const digPerProd = drill1Lv > 0 ? prodRates.digDrill1 : prodRates.digBase;
    const digGainPreview = +((2 + prodCount * digPerProd) * (1 + (st.b1DigApBonusMult || st.b1DigMult || 0))).toFixed(1);
    const prodFoodPerW = (prodRates.foodPerWorker || 1.5) + (st.b1ProdFoodAdd || 0);
    const prodAmmoPerW = (prodRates.ammoPerWorker || 2.0) + (st.b1ProdAmmoAdd || 0);

    const b1Open = (st.hqLevel || 1) >= 2 && !!st.undergroundUnlocked;
    const isGameOver = st.phase === 'gameover';

    // Agent pips bar (shows assigned vs unassigned visually)
    const maxPips = Math.min(12, totalAgents);
    let pipsHtml = '';
    for (let i = 0; i < maxPips; i++) {
      const isFree = i >= assigned;
      pipsHtml += `<span class="pop-agent-pip${isFree ? ' is-free' : ' is-assigned'}" title="${isFree ? '미배정 대기 요원' : '직무 배치 완료'}">${ozIcon('res-agent', 15)}</span>`;
    }
    if (totalAgents > maxPips) {
      pipsHtml += `<span class="pop-pip-overflow">+${totalAgents - maxPips}</span>`;
    }

    const plusLockHint = !canAddAny ? '미배정 인원이 0명입니다. 먼저 다른 직무에서 (-)로 감원하세요.' : '';
    const combatCap = Math.max(0, caps.combat || 0);
    const researchCap = Math.max(0, caps.research || 0);
    const prodCap = Math.max(0, caps.prod || 0);

    const roleCards = [
      {
        role: 'combat',
        title: '전투요원',
        badgeCls: 'role-combat',
        iconId: 'cat-defense',
        iconCls: 'icon-coin',
        count: jobs.combat || 0,
        cap: combatCap,
        canMinus: !isGameOver && (jobs.combat || 0) > 0,
        canPlus: !isGameOver && canAddAny && (jobs.combat || 0) < combatCap,
        atCap: (jobs.combat || 0) >= combatCap,
        minusTitle: (jobs.combat || 0) <= 0 ? '감원할 전투요원 없음' : '전투요원 1명을 미배정 대기 풀로 감원 (미배치 초소 발생 가능)',
        plusTitle: (jobs.combat || 0) >= combatCap
          ? `전투 슬롯 상한(${combatCap}자리) 도달 — 초소 추가 건설 또는 본부 Lv.2+ 증축`
          : (plusLockHint || '미배정 요원 1명을 빈 초소·포대에 자동 배정'),
        stats: [
          {
            icon: 'cat-defense',
            cls: popUsed > 0 ? 'icon-coin' : 'icon-muted',
            main: `가동 ${popUsed}/${combatCap}자리`,
            sub: combatCap > popUsed ? `빈 초소 슬롯 ${combatCap - popUsed}자리` : (combatCap > 0 ? '모든 전투 슬롯 가동' : '전투 초소를 건설하세요')
          }
        ]
      },
      {
        role: 'research',
        title: '연구요원',
        badgeCls: 'role-research',
        iconId: 'res-rp',
        iconCls: 'icon-rp',
        count: jobs.research || 0,
        cap: researchCap,
        canMinus: !isGameOver && (jobs.research || 0) > 0,
        canPlus: !isGameOver && canAddAny && (jobs.research || 0) < researchCap,
        atCap: (jobs.research || 0) >= researchCap,
        minusTitle: (jobs.research || 0) <= 0 ? '감원할 연구요원 없음' : '연구요원 1명을 미배정 대기 풀로 감원',
        plusTitle: (jobs.research || 0) >= researchCap
          ? `연구 슬롯 상한(${researchCap}자리) 도달 — [전력·숙소] 탭에서 연구막사 증설`
          : (plusLockHint || '미배정 요원 1명을 연구요원으로 배정'),
        stats: [
          {
            icon: 'res-rp',
            cls: 'icon-rp',
            main: `+${fmtPopDec(rpGainPreview)} RP / 일`,
            sub: `1인당 +${fmtPopDec(rpPerScientist)} RP`
          }
        ]
      },
      {
        role: 'prod',
        title: '생산요원',
        badgeCls: 'role-prod',
        iconId: 'act-repair',
        iconCls: 'icon-ap',
        count: jobs.prod || 0,
        cap: prodCap,
        canMinus: !isGameOver && (jobs.prod || 0) > 0,
        canPlus: !isGameOver && canAddAny && (jobs.prod || 0) < prodCap,
        atCap: (jobs.prod || 0) >= prodCap,
        minusTitle: (jobs.prod || 0) <= 0 ? '감원할 생산요원 없음' : '생산요원 1명을 미배정 대기 풀로 감원',
        plusTitle: (jobs.prod || 0) >= prodCap
          ? `생산 슬롯 상한(${prodCap}자리) 도달 — [전력·숙소] 탭에서 작업장 증설`
          : (plusLockHint || '미배정 요원 1명을 생산요원으로 배정'),
        stats: b1Open
          ? [
              {
                hideTopIcon: true,
                mainHtml: `${ozIcon('res-wood', 14, 'icon-wood')}<span>+${fmtPopDec(prodWoodPreview)}</span><span class="pop-stat-sep">·</span>${ozIcon('res-scrap', 14, 'icon-scrap')}<span>+${fmtPopDec(prodScrapPreview)}</span>`,
                sub: `1인당 목재 +${fmtPopDec(prodRates.woodPerWorker)} · 고철 +${fmtPopDec(prodRates.scrapPerWorker)} · 식량 +${fmtPopDec(prodFoodPerW)} · 탄환 +${fmtPopDec(prodAmmoPerW)}`
              },
              {
                icon: 'b1-dig',
                cls: 'icon-ap',
                main: `+${fmtPopDec(digGainPreview)} AP / 일`,
                sub: `지하 굴착 · 1인당 +${fmtPopDec(digPerProd)} AP`
              }
            ]
          : [
              {
                hideTopIcon: true,
                mainHtml: `${ozIcon('res-wood', 14, 'icon-wood')}<span>+${fmtPopDec(prodWoodPreview)}</span><span class="pop-stat-sep">·</span>${ozIcon('res-scrap', 14, 'icon-scrap')}<span>+${fmtPopDec(prodScrapPreview)}</span>`,
                sub: `1인당 목재 +${fmtPopDec(prodRates.woodPerWorker)} · 고철 +${fmtPopDec(prodRates.scrapPerWorker)}`
              }
            ]
      }
    ];

    const cardsHtml = roleCards
      .map(
        (rc) => `
        <section class="pop-role-card ${rc.badgeCls}" data-role="${rc.role}">
          <div class="pop-role-bar"></div>
          <header class="pop-role-head">
            <span class="pop-role-title">${escapeHtml(rc.title)}</span>
          </header>
          <div class="pop-role-hero">
            <span class="pop-role-emblem">${ozIcon(rc.iconId, 44, rc.iconCls)}</span>
            <div class="pop-role-count-wrap">
              <strong class="pop-role-count">${rc.count}</strong>
              <span class="pop-role-cap">/ ${rc.cap}자리</span>
            </div>
          </div>
          <div class="pop-role-stats ${rc.stats.length === 1 ? 'single' : ''}">
            ${rc.stats
              .map(
                (sb) => `
              <div class="pop-stat-box">
                ${sb.hideTopIcon ? '' : `<span class="pop-stat-icon">${ozIcon(sb.icon, 16, sb.cls)}</span>`}
                <span class="pop-stat-main">${sb.mainHtml || escapeHtml(sb.main)}</span>
                <span class="pop-stat-sub">${escapeHtml(sb.sub)}</span>
              </div>
            `
              )
              .join('')}
          </div>
          <div class="pop-stepper">
            <button
              type="button"
              class="pop-step-btn minus"
              data-job-role="${rc.role}"
              data-job-delta="-1"
              ${rc.canMinus ? '' : 'disabled'}
              title="${escapeHtml(rc.minusTitle)}"
              aria-label="${escapeHtml(rc.title)} 1명 감원"
            >
              <span>−</span>
            </button>
            <button
              type="button"
              class="pop-step-btn plus${canAddAny ? '' : ' pool-empty'}${rc.atCap ? ' cap-full' : ''}"
              data-job-role="${rc.role}"
              data-job-delta="1"
              ${rc.canPlus ? '' : 'disabled'}
              title="${escapeHtml(rc.plusTitle)}"
              aria-label="${escapeHtml(rc.title)} 1명 배정"
            >
              <span>+</span>
            </button>
          </div>
        </section>
      `
      )
      .join('');

    const starveBannerHtml = st.starving
      ? `<div class="pop-starve-alert">${ozIcon('state-alert', 16, 'icon-danger')}<span>기아 상태: 유인 화력 -25% · 연구/생산 -35% · 안락함 -2티어 · 신규 유입 중단 (식량 보급 시 즉시 해제)</span></div>`
      : '';

    const recruitPct = Math.min(100, Math.max(0, Math.round((st.agentRecruitProgress || 0) * 100)));
    const recruitRate = ZS.Game.getDawnRecruitRate ? ZS.Game.getDawnRecruitRate(st.wave) : 0.75;
    const maxPerDawn = (ZS.DATA && ZS.DATA.RECRUIT_RULES && ZS.DATA.RECRUIT_RULES.maxPerDawn) || 3;
    const isFullBeds = totalAgents >= (st.popCap || 9);
    const recruitStateCls = st.starving ? ' is-starving' : (isFullBeds ? ' is-full' : '');
    const recruitText = st.starving
      ? `기아로 모집 중단 (진행도 ${recruitPct}% 정지)`
      : (isFullBeds
          ? `숙소 만원 · 증설 대기 ${recruitPct}% (일일 +${fmtPopDec(recruitRate)}명 · 상한 ${maxPerDawn}명/일)`
          : `다음 생존자 모집 ${recruitPct}% (일일 +${fmtPopDec(recruitRate)}명 · 상한 ${maxPerDawn}명/일)`);

    const totalCap = combatCap + researchCap + prodCap;
    const presetDefs = [
      { id: 'combat', icon: 'cat-defense', iconCls: 'icon-coin', title: '전투 총동원', desc: '전투 슬롯 최우선 가동' },
      { id: 'balanced', icon: 'res-agent', iconCls: 'icon-heal', title: '균형 배치', desc: '초소 유지 · 내정 균등 분배' },
      { id: 'economy', icon: 'res-rp', iconCls: 'icon-rp', title: '연구·내정 집중', desc: '연구·생산 슬롯 최대 가동' }
    ];
    const presetButtonsHtml = presetDefs
      .map((p) => {
        const tgt = ZS.Game.computeJobPresetTargets
          ? ZS.Game.computeJobPresetTargets(p.id)
          : { combat: jobs.combat || 0, research: jobs.research || 0, prod: jobs.prod || 0 };
        const isActive =
          (jobs.combat || 0) === tgt.combat &&
          (jobs.research || 0) === tgt.research &&
          (jobs.prod || 0) === tgt.prod;
        return `
          <button
            type="button"
            class="pop-preset-btn${isActive ? ' is-active' : ''}"
            data-job-preset="${p.id}"
            ${isGameOver ? 'disabled' : ''}
          >
            <div class="pop-preset-top">
              ${ozIcon(p.icon, 16, p.iconCls)}
              <strong class="pop-preset-title">${escapeHtml(p.title)}</strong>
              ${isActive ? '<span class="pop-preset-badge">적용 중</span>' : ''}
            </div>
            <div class="pop-preset-preview">전투 ${tgt.combat} · 연구 ${tgt.research} · 생산 ${tgt.prod}</div>
            <div class="pop-preset-desc">${escapeHtml(p.desc)}</div>
          </button>
        `;
      })
      .join('');

    const tutGoalHtml = U.getPopTutorialGoalHtml ? U.getPopTutorialGoalHtml() : '';

    body.innerHTML = `
      ${tutGoalHtml}
      ${starveBannerHtml}
      <div class="pop-pool-banner${unassigned > 0 ? ' has-free' : ' all-assigned'}">
        <div class="pop-pool-top">
          <div class="pop-pool-count-wrap">
            <span class="pop-pool-label">미배정 대기 인원</span>
            <strong class="pop-pool-num">${unassigned}명</strong>
            <span class="pop-pool-ratio">(${assigned}/${totalAgents} 배치 중)</span>
          </div>
          <div class="pop-agent-pips" aria-hidden="true">${pipsHtml}</div>
        </div>
        <div class="pop-pool-notice">
          ${
            unassigned === 0
              ? `${ozIcon('stat-check', 15, 'icon-heal')}<span>전원 자동 배치 완료 — 아래 <b>원클릭 프리셋</b>으로 즉시 전환하거나 <b>(−)/(+)</b>로 미세 조정하세요.</span>`
              : assigned >= totalCap
              ? `${ozIcon('state-alert', 15, 'icon-coin')}<span>대기 인원 <b>${unassigned}명</b> — 현재 모든 직무 슬롯(${totalCap}자리)이 만원입니다. 초소·연구소·보급소 증설 시 자동 배치됩니다.</span>`
              : `${ozIcon('stat-check', 15, 'icon-heal')}<span>대기 인원 <b>${unassigned}명</b> 배정 가능 — 아래 <b>원클릭 프리셋</b> 또는 <b>(+)</b> 버튼으로 배치하세요.</span>`
          }
        </div>
        <div class="pop-recruit-row${recruitStateCls}">
          <div class="pop-recruit-meta">
            <span>${ozIcon('res-agent', 14, st.starving ? 'icon-danger' : 'icon-coin')} ${escapeHtml(recruitText)}</span>
            <strong>${recruitPct}%</strong>
          </div>
          <div class="pop-recruit-track" role="progressbar" aria-valuenow="${recruitPct}" aria-valuemin="0" aria-valuemax="100">
            <div class="pop-recruit-fill" style="width:${recruitPct}%"></div>
          </div>
        </div>
      </div>

      <div class="pop-preset-bar" role="group" aria-label="직무 배치 원클릭 프리셋">
        ${presetButtonsHtml}
      </div>

      <div class="pop-roles-grid">${cardsHtml}</div>
    `;

    body.querySelectorAll('.pop-preset-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const preset = btn.getAttribute('data-job-preset');
        if (ZS.Game.applyJobPreset) ZS.Game.applyJobPreset(preset);
        if (U.onTutorialStateChanged) U.onTutorialStateChanged();
      });
    });

    body.querySelectorAll('.pop-step-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const role = btn.getAttribute('data-job-role');
        const delta = Number(btn.getAttribute('data-job-delta'));
        if (ZS.Game.adjustJob) ZS.Game.adjustJob(role, delta);
        if (U.onTutorialStateChanged) U.onTutorialStateChanged();
      });
    });
  }

  function evaluateNodeStatus(st, t) {
    const tree = (ZS.DATA && ZS.DATA.TECH_TREE) || {};
    const curLv = ZS.Game.getTechLevel ? ZS.Game.getTechLevel(t.id) : 0;
    const maxLv = t.maxLv || 1;
    const isMax = curLv >= maxLv;
    const check = ZS.Game.canResearchTech ? ZS.Game.canResearchTech(t.id) : { ok: false };
    const costRp = ZS.Game.getTechCost ? ZS.Game.getTechCost(t.id) : t.costRp;
    const reqHq = t.reqHqLevel || 1;
    const reqWave = ZS.Game.getHqUnlockWave ? ZS.Game.getHqUnlockWave(reqHq) : ([1, 10, 20, 35, 50][reqHq - 1] || 1);

    let stateCls = 'state-locked';
    let stateLabel = '잠김';
    if (isMax) {
      stateCls = 'state-done';
      stateLabel = maxLv > 1 ? `Lv.${curLv}/${maxLv} 완료` : '연구 완료';
    } else if (check.ok) {
      stateCls = 'state-ready';
      stateLabel = '연구 가능';
    } else if (check.lockedByHq || check.missingReq) {
      stateCls = 'state-locked';
      stateLabel = '잠김';
    } else if (check.shortRp) {
      stateCls = 'state-short';
      stateLabel = 'RP 부족';
    }

    return { curLv, maxLv, isMax, check, costRp, reqHq, reqWave, stateCls, stateLabel };
  }

  function buildEdgePath(fromNode, toNode, edgeIdx, totalIncoming) {
    const halfW = 26;
    const x1 = fromNode.x + halfW;
    const y1 = fromNode.y;
    const x2 = toNode.x - halfW - 3;

    // Spread multiple converging inputs cleanly on Y so arrowheads never overlap
    let y2 = toNode.y;
    if (totalIncoming === 2) {
      y2 = toNode.y + (edgeIdx === 0 ? -6 : 6);
    } else if (totalIncoming === 3) {
      y2 = toNode.y + (edgeIdx === 0 ? -8 : edgeIdx === 1 ? 0 : 8);
    }

    if (Math.abs(y1 - y2) <= 2) {
      return {
        d: `M ${x1} ${y1} L ${x2} ${y2}`,
        tipX: x2 + 2,
        tipY: y2
      };
    }

    let midX = Math.round((fromNode.x + toNode.x) * 0.5);
    if (fromNode.id === 'inf_workshop' && toNode.x <= 280) {
      midX = 204;
    } else if (fromNode.id === 'inf_workshop' && toNode.x > 280) {
      midX = 295;
    } else if (toNode.id === 'inf_repeat' || toNode.id === 'infra_repeat') {
      midX = 832;
    } else if (toNode.id === 'tur_repeat' && fromNode.id === 'tur_missile_3') {
      midX = 911;
    }

    return {
      d: `M ${x1} ${y1} L ${midX} ${y1} L ${midX} ${y2} L ${x2} ${y2}`,
      tipX: x2 + 2,
      tipY: y2
    };
  }

  function renderTechInspector(st) {
    const bar = document.getElementById('tech-inspector-bar');
    if (!bar) return;

    const tree = (ZS.DATA && ZS.DATA.TECH_TREE) || {};
    const branches = (ZS.DATA && ZS.DATA.TECH_BRANCHES) || [];
    selectedTechId = getDefaultSelectedTechId(st);
    const t = selectedTechId ? tree[selectedTechId] : null;
    if (!t) {
      bar.innerHTML = '';
      return;
    }

    const meta = TECH_GRAPH_META[t.id] || {};
    const branch = branches.find((b) => b.id === t.branch) || { name: '', accent: '#C084FC' };
    const stInfo = evaluateNodeStatus(st, t);

    const chips = Array.isArray(meta.chips) ? meta.chips.slice(0, 3) : [];
    const chipsHtml = chips
      .map(
        (c) => `
        <span class="tech-stat-chip tone-${escapeHtml(c.tone || 'muted')}">
          ${ozIcon(c.icon || 'stat-dmg', 15)}
          <span>${escapeHtml(c.text)}</span>
        </span>
      `
      )
      .join('');

    let btnIcon = ozIcon('res-rp', 16, stInfo.check.ok ? 'icon-rp' : '');
    let btnLabel = '연구 불가';
    if (stInfo.isMax) {
      btnIcon = ozIcon('stat-check', 16);
      btnLabel = '연구 완료';
    } else if (stInfo.check.ok) {
      btnLabel = `연구 진행 · ${stInfo.costRp} RP`;
    } else if (stInfo.check.lockedByHq) {
      btnIcon = ozIcon('state-lock', 15, 'icon-muted');
      btnLabel = `본부 Lv.${stInfo.reqHq} (W${stInfo.reqWave}) 필요 · ${stInfo.costRp} RP`;
    } else if (stInfo.check.missingReq) {
      const reqNames = (t.req || [])
        .filter((rid) => !(ZS.Game.getTechLevel && ZS.Game.getTechLevel(rid) > 0))
        .map((rid) => (TECH_GRAPH_META[rid] ? TECH_GRAPH_META[rid].shortLabel : rid));
      btnIcon = ozIcon('state-lock', 15, 'icon-muted');
      btnLabel = reqNames.length > 0 ? `선행 [${reqNames.join(' + ')}] 필요 · ${stInfo.costRp} RP` : `선행 연구 필요 · ${stInfo.costRp} RP`;
    } else if (stInfo.check.shortRp) {
      btnLabel = `RP 부족 (필요 ${stInfo.costRp} RP)`;
    }

    bar.style.setProperty('--branch-accent', branch.accent || '#C084FC');
    bar.innerHTML = `
      <div class="tech-insp-left">
        <div class="tech-insp-icon-tile ${stInfo.stateCls}">
          ${ozIcon(meta.icon || 'res-rp', 28)}
        </div>
        <div class="tech-insp-copy">
          <div class="tech-insp-title-row">
            <strong class="tech-insp-title">${escapeHtml(t.name)}</strong>
            <span class="tech-insp-badge ${stInfo.stateCls}">${escapeHtml(stInfo.stateLabel)}</span>
          </div>
        </div>
      </div>

      <div class="tech-insp-chips">${chipsHtml}</div>

      <div class="tech-insp-act">
        <button
          id="btn-tech-research-exec"
          type="button"
          class="tech-exec-btn${stInfo.check.ok ? ' is-ready' : ''}${stInfo.isMax ? ' is-done' : ''}"
          ${stInfo.check.ok ? '' : 'disabled'}
        >
          ${btnIcon}
          <span>${escapeHtml(btnLabel)}</span>
        </button>
      </div>
    `;

    const execBtn = document.getElementById('btn-tech-research-exec');
    if (execBtn) {
      execBtn.addEventListener('click', () => {
        if (selectedTechId && ZS.Game.researchTech) {
          const ok = ZS.Game.researchTech(selectedTechId);
          if (ok && U.onTutorialStateChanged) U.onTutorialStateChanged();
        }
      });
    }
  }

  function renderTechModal() {
    const wrap = document.getElementById('tech-graph-wrap');
    const st = ZS.Game.state;
    if (!wrap || !st) return;

    const rpGainPreview = getDailyRpPreview(st);
    const rpBadge = document.getElementById('tech-modal-rp-badge');
    if (rpBadge) {
      rpBadge.innerHTML = `${ozIcon('res-rp', 15, 'icon-rp')}<span>${Math.floor(st.rp || 0)} RP (+${rpGainPreview}/일)</span>`;
    }
    const hqBadge = document.getElementById('tech-modal-hq-badge');
    if (hqBadge) {
      hqBadge.innerHTML = `${ozIcon('hud-hq', 14, 'icon-coin')}<span>본부 Lv.${st.hqLevel || 1}</span>`;
    }

    const branches = (ZS.DATA && ZS.DATA.TECH_BRANCHES) || [];
    const tree = (ZS.DATA && ZS.DATA.TECH_TREE) || {};
    const order = (ZS.DATA && ZS.DATA.TECH_ORDER) || Object.keys(tree);
    selectedTechId = getDefaultSelectedTechId(st);

    const hqLv = st.hqLevel || 1;
    const hqTiers = [1, 2, 3, 4, 5].map((lv) => {
      const wave = ZS.Game.getHqUnlockWave ? ZS.Game.getHqUnlockWave(lv) : ([1, 10, 20, 35, 50][lv - 1] || 50);
      return { lv, wave, locked: hqLv < lv };
    });

    const tierHeadsHtml = hqTiers
      .map(
        (col) => `
        <div class="tech-tier-head${col.locked ? ' locked' : ''}">
          <span>${col.lv === 1 ? '본부 Lv.1' : `본부 Lv.${col.lv} · W${col.wave}`}</span>
          ${col.locked ? ozIcon('state-lock', 13, 'icon-muted') : ''}
        </div>
      `
      )
      .join('');

    const colBgsHtml = hqTiers
      .map((col, idx) => `<div class="tech-col-bg${col.locked ? ' locked' : ''}" data-tier="${idx + 1}"></div>`)
      .join('');

    // Count branch progress
    const branchStats = {};
    for (let i = 0; i < branches.length; i++) {
      branchStats[branches[i].id] = { done: 0, total: 0 };
    }
    for (let i = 0; i < order.length; i++) {
      const t = tree[order[i]];
      if (!t || !branchStats[t.branch]) continue;
      branchStats[t.branch].total += 1;
      const curLv = ZS.Game.getTechLevel ? ZS.Game.getTechLevel(t.id) : 0;
      const maxLv = t.maxLv || 1;
      if (curLv > 0 && (maxLv === 1 || curLv >= maxLv)) {
        branchStats[t.branch].done += 1;
      }
    }

    const tracksHtml = branches
      .map((br) => {
        const yPct = (((TRACK_Y_POS[br.id] || 38) / TECH_VIEW_H) * 100).toFixed(2);
        const stat = branchStats[br.id] || { done: 0, total: 0 };
        const shortName = br.name;
        return `
          <div class="tech-track-label" style="top:${yPct}%;--branch-accent:${escapeHtml(br.accent || '#C084FC')};">
            <div class="tech-track-top">
              <span class="tech-branch-dot" aria-hidden="true"></span>
              <span class="tech-track-name">${escapeHtml(shortName)}</span>
            </div>
            <span class="tech-branch-prog">${stat.done}/${stat.total}</span>
          </div>
        `;
      })
      .join('');

    // Track horizontal dividers + SVG edges
    let edgesSvg = TECH_TRACK_DIVIDERS
      .map((dy) => `<line x1="0" y1="${dy}" x2="1000" y2="${dy}" stroke="rgba(146,154,134,0.16)" stroke-width="1"/>`)
      .join('');
    for (let i = 0; i < order.length; i++) {
      const tid = order[i];
      const t = tree[tid];
      const toMeta = TECH_GRAPH_META[tid];
      if (!t || !toMeta || !Array.isArray(t.req) || t.req.length === 0) continue;
      const br = branches.find((b) => b.id === t.branch) || { accent: '#C084FC' };
      const toStatus = evaluateNodeStatus(st, t);

      const orderedReqs = t.req.slice().sort((a, b) => {
        const ay = TECH_GRAPH_META[a] ? TECH_GRAPH_META[a].y : 0;
        const by = TECH_GRAPH_META[b] ? TECH_GRAPH_META[b].y : 0;
        return ay - by;
      });
      for (let j = 0; j < orderedReqs.length; j++) {
        const rid = orderedReqs[j];
        const fromMeta = TECH_GRAPH_META[rid];
        const fromTech = tree[rid];
        if (!fromMeta || !fromTech) continue;
        const fromLv = ZS.Game.getTechLevel ? ZS.Game.getTechLevel(rid) : 0;
        const fromDone = fromLv > 0;
        const geom = buildEdgePath(
          { id: rid, x: fromMeta.x, y: fromMeta.y },
          { id: tid, x: toMeta.x, y: toMeta.y },
          j,
          orderedReqs.length
        );

        let edgeState = 'locked';
        if (toStatus.isMax || (fromDone && toStatus.curLv > 0)) {
          edgeState = 'done';
        } else if (fromDone && (toStatus.check.ok || toStatus.check.shortRp)) {
          edgeState = 'ready';
        }
        const isConnSelected = selectedTechId === tid || selectedTechId === rid;

        const strokeCol = edgeState === 'locked' && !isConnSelected ? '#4B5248' : br.accent || '#C084FC';
        const strokeOp = edgeState === 'done' ? '0.92' : edgeState === 'ready' ? '0.88' : isConnSelected ? '0.72' : '0.45';
        const strokeWidth = isConnSelected || edgeState === 'done' ? '2.8' : '2.2';
        const dashAttr = edgeState === 'locked' ? ' stroke-dasharray="5 4"' : '';

        edgesSvg += `<path class="tech-edge ${edgeState}${isConnSelected ? ' selected' : ''}" data-from="${escapeHtml(rid)}" data-to="${escapeHtml(tid)}" data-accent="${escapeHtml(br.accent || '#C084FC')}" data-state="${edgeState}" d="${geom.d}" fill="none" stroke="${strokeCol}" stroke-opacity="${strokeOp}" stroke-width="${strokeWidth}" stroke-linecap="round" stroke-linejoin="round"${dashAttr}/>`;

        // Directional arrowhead triangle
        const tx = geom.tipX;
        const ty = geom.tipY;
        edgesSvg += `<polygon class="tech-edge-arrow" data-from="${escapeHtml(rid)}" data-to="${escapeHtml(tid)}" data-accent="${escapeHtml(br.accent || '#C084FC')}" data-state="${edgeState}" points="${tx},${ty} ${tx - 7},${ty - 4.2} ${tx - 7},${ty + 4.2}" fill="${strokeCol}" fill-opacity="${strokeOp}"/>`;
      }
    }

    // Node tiles
    const nodesHtml = order
      .map((tid) => {
        const t = tree[tid];
        const meta = TECH_GRAPH_META[tid];
        if (!t || !meta) return '';
        const br = branches.find((b) => b.id === t.branch) || { accent: '#C084FC' };
        const info = evaluateNodeStatus(st, t);
        const leftPct = (meta.x / 10).toFixed(2);
        const topPct = ((meta.y / TECH_VIEW_H) * 100).toFixed(2);
        const isSel = selectedTechId === tid;

        let topBadge = '';
        if (info.isMax) {
          topBadge = `<span class="node-corner-badge done">${ozIcon('stat-check', 13)}</span>`;
        } else if (info.check.lockedByHq || info.check.missingReq) {
          topBadge = `<span class="node-corner-badge lock">${ozIcon('state-lock', 12)}</span>`;
        } else if (info.maxLv > 1) {
          topBadge = `<span class="node-corner-lv">Lv.${info.curLv}/${info.maxLv}</span>`;
        }

        const chipLabel = info.isMax ? (info.maxLv > 1 ? 'MAX' : '완료') : `${info.costRp} RP`;
        const chipCls = info.isMax ? 'done' : info.check.shortRp && !info.check.lockedByHq && !info.check.missingReq ? 'short' : '';

        return `
          <button
            type="button"
            class="tech-graph-node ${info.stateCls}${isSel ? ' is-selected' : ''}"
            data-tech-id="${escapeHtml(t.id)}"
            style="left:${leftPct}%;top:${topPct}%;--branch-accent:${escapeHtml(br.accent || '#C084FC')};"
            title="${escapeHtml(`${t.name} (${info.stateLabel} · ${chipLabel})`)} — 클릭: 상세 확인 / 더블클릭: 즉시 연구"
          >
            ${topBadge}
            <span class="tech-node-icon">${ozIcon(meta.icon || 'res-rp', 20)}</span>
            <span class="tech-node-cost ${chipCls}">${escapeHtml(chipLabel)}</span>
          </button>
        `;
      })
      .join('');

    wrap.innerHTML = `
      <div class="tech-tier-header-row">
        <div class="tech-rail-head">연구트랙</div>
        <div class="tech-tier-cols-head">${tierHeadsHtml}</div>
      </div>
      <div class="tech-graph-stage">
        <div class="tech-stage-cols">${colBgsHtml}</div>
        <div class="tech-tracks-rail">${tracksHtml}</div>
        <svg class="tech-graph-edges" viewBox="0 0 1000 ${TECH_VIEW_H}" preserveAspectRatio="none" aria-hidden="true">${edgesSvg}</svg>
        <div class="tech-nodes-layer">${nodesHtml}</div>
      </div>
    `;

    wrap.querySelectorAll('.tech-graph-node').forEach((btn) => {
      btn.addEventListener('click', () => {
        const tid = btn.getAttribute('data-tech-id');
        if (!tid) return;
        selectedTechId = tid;
        wrap.querySelectorAll('.tech-graph-node').forEach((n) => {
          n.classList.toggle('is-selected', n.getAttribute('data-tech-id') === tid);
        });
        wrap.querySelectorAll('.tech-edge').forEach((edgeEl) => {
          const fromId = edgeEl.getAttribute('data-from');
          const toId = edgeEl.getAttribute('data-to');
          const state = edgeEl.getAttribute('data-state') || 'locked';
          const accent = edgeEl.getAttribute('data-accent') || '#C084FC';
          const isConn = tid === fromId || tid === toId;
          const col = state === 'locked' && !isConn ? '#4B5248' : accent;
          const op = state === 'done' ? '0.92' : state === 'ready' ? '0.88' : isConn ? '0.72' : '0.45';
          const w = isConn || state === 'done' ? '2.8' : '2.2';
          edgeEl.classList.toggle('selected', isConn);
          edgeEl.setAttribute('stroke', col);
          edgeEl.setAttribute('stroke-opacity', op);
          edgeEl.setAttribute('stroke-width', w);
        });
        wrap.querySelectorAll('.tech-edge-arrow').forEach((arrEl) => {
          const fromId = arrEl.getAttribute('data-from');
          const toId = arrEl.getAttribute('data-to');
          const state = arrEl.getAttribute('data-state') || 'locked';
          const accent = arrEl.getAttribute('data-accent') || '#C084FC';
          const isConn = tid === fromId || tid === toId;
          const col = state === 'locked' && !isConn ? '#4B5248' : accent;
          const op = state === 'done' ? '0.92' : state === 'ready' ? '0.88' : isConn ? '0.72' : '0.45';
          arrEl.setAttribute('fill', col);
          arrEl.setAttribute('fill-opacity', op);
        });
        renderTechInspector(ZS.Game.state);
        if (U.refreshBriefingCallout) U.refreshBriefingCallout();
      });
      btn.addEventListener('dblclick', () => {
        const tid = btn.getAttribute('data-tech-id');
        if (tid && ZS.Game.researchTech) {
          const ok = ZS.Game.researchTech(tid);
          if (ok && U.onTutorialStateChanged) U.onTutorialStateChanged();
        }
      });
    });

    renderTechInspector(st);
  }

  Object.assign(U, {
    isPopModalOpen,
    isTechModalOpen,
    getSelectedTechId: function () {
      return selectedTechId;
    },
    isAnyPopTechModalOpen,
    openPopModal,
    closePopModal,
    togglePopModal,
    openTechModal,
    closeTechModal,
    toggleTechModal,
    closeAllPopTechModals,
    renderPopModal,
    renderTechModal,
    renderOpenPopTechModals,
    // Backward compatibility aliases
    isTechPopModalOpen: isAnyPopTechModalOpen,
    openTechPopModal: function (focusArea) {
      if (focusArea === 'pop') openPopModal();
      else openTechModal();
    },
    closeTechPopModal: closeAllPopTechModals,
    toggleTechPopModal: function (focusArea) {
      if (focusArea === 'pop') return togglePopModal();
      return toggleTechModal();
    },
    renderTechPopModal: renderOpenPopTechModals
  });
})();
