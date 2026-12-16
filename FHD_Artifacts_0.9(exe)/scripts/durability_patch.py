#!/usr/bin/env python3
"""
Race-dependent durability & wear system for all 20 FHD_Artifacts (v0.8.25.1).

Follows native Space Rangers HD mechanics:
  1. Removes NoWear=1 from all 20 CustomArtefacts so Rangers.exe creates them
     as standard wearable ItemType=8 artifacts (native 0..100% durability bar,
     native battle damage by ItemOwner race + Tech skill + difficulty, native
     SB/PB repair, native ArtefactTypeInUse()==0 when broken).
  2. Adds localized Broken, BrokenInBattle, and BrokenInUse strings (Rus + Eng).
  3. Adds race-dependent usage wear via ItemOwner(art):
       0 (Maloc)         -> lowest reliability  (50% step wear / 3 active wear)
       1 (Peleng)        -> below average       (42% step wear / 2 active wear)
       2 (People), 5 (Kling) -> baseline        (35% step wear / 2 active wear)
       3 (Fei)           -> above average       (28% step wear / 1 active wear)
       4 (Gaal), 6 (None)-> highest reliability (20% step wear / 1 active wear)
     (For FHDTimeStone which saves from death: 15 / 12 / 10 / 8 / 6 per trigger.)
  4. Adds ItemIsBroken guards to all 20 artifacts, OnUseCode blocks,
     FHDAF_Manager0813, and Main.dat hooks so broken artifacts stop working
     and cleanly roll back their bonuses until repaired.
"""

from __future__ import annotations
from typing import Dict, List, Tuple

# (rus_name_genitive_or_nom, rus_battle, rus_use, eng_battle, eng_use)
BROKEN_TEXTS: Dict[str, Tuple[str, str, str, str]] = {
    "FHDAllScan": (
        "Вражеское попадание повредило сканирующую матрицу <color=255,240,100>Всесканера</color>. Требуется ремонт на научной или пиратской базе.",
        "Сенсорные контуры <color=255,240,100>Всесканера</color> износились от длительной работы. Требуется ремонт.",
        "Enemy fire damaged the sensor array of <color=255,240,100>All-Scanner</color>. Repair at a Science or Pirate Base is required.",
        "The sensor circuits of <color=255,240,100>All-Scanner</color> have worn out from prolonged use. Repair is required.",
    ),
    "FHDArmorConverter": (
        "Боевое повреждение нарушило целостность поля <color=255,240,100>Броневого преобразователя</color>. Артефакт отключён до ремонта.",
        "Силовые катушки <color=255,240,100>Броневого преобразователя</color> исчерпали ресурс. Требуется ремонт.",
        "Combat damage disrupted the field of <color=255,240,100>Armor Converter</color>. Disabled until repaired.",
        "The field coils of <color=255,240,100>Armor Converter</color> have worn out. Repair is required.",
    ),
    "FHDArtefactov": (
        "Удар по корпусу вывел из строя слотовые шины <color=255,240,100>Артефактория</color>. Требуется ремонт.",
        "Коммутационные узлы <color=255,240,100>Артефактория</color> износились и отключились. Требуется ремонт.",
        "A hull hit disabled the slot buses of <color=255,240,100>Artefactorium</color>. Repair is required.",
        "The switching nodes of <color=255,240,100>Artefactorium</color> have worn out. Repair is required.",
    ),
    "FHDComputer": (
        "Попадание вызвало сбой квантовых регистров <color=255,240,100>Вычислителя</color>. Требуется ремонт.",
        "Вычислительный блок <color=255,240,100>Вычислителя</color> исчерпал рабочий ресурс. Требуется ремонт.",
        "A combat hit corrupted the quantum registers of <color=255,240,100>Computer</color>. Repair is required.",
        "The processing core of <color=255,240,100>Computer</color> has worn out. Repair is required.",
    ),
    "FHDCreator": (
        "Вражеский огонь повредил матрицу синтеза <color=255,240,100>Создателя</color>. Требуется ремонт.",
        "Энергетические контуры <color=255,240,100>Создателя</color> износились от нагрузок. Требуется ремонт.",
        "Enemy fire damaged the synthesis matrix of <color=255,240,100>Creator</color>. Repair is required.",
        "The power circuits of <color=255,240,100>Creator</color> have worn out. Repair is required.",
    ),
    "FHDDarkContract": (
        "Боевые повреждения нарушили канал связи <color=255,240,100>Тёмного контракта</color>. Требуется ремонт.",
        "Шифровальный модуль <color=255,240,100>Тёмного контракта</color> вышел из строя от износа. Требуется ремонт.",
        "Combat damage severed the link of <color=255,240,100>Dark Contract</color>. Repair is required.",
        "The cipher module of <color=255,240,100>Dark Contract</color> has worn out. Repair is required.",
    ),
    "FHDDiplomaticMask": (
        "Попадание вывело из строя передатчик <color=255,240,100>Дипломатической маски</color>. Требуется ремонт.",
        "Излучатель <color=255,240,100>Дипломатической маски</color> полностью износился. Требуется ремонт.",
        "Enemy fire disabled the emitter of <color=255,240,100>Diplomatic Mask</color>. Repair is required.",
        "The transceiver of <color=255,240,100>Diplomatic Mask</color> has worn out. Repair is required.",
    ),
    "FHDEMPParasite": (
        "Вражеский выстрел повредил разрядник <color=255,240,100>Электромагнитного паразита</color>. Требуется ремонт.",
        "Конденсаторы <color=255,240,100>Электромагнитного паразита</color> выгорели от частых разрядов. Требуется ремонт.",
        "Enemy fire damaged the discharger of <color=255,240,100>EMP Parasite</color>. Repair is required.",
        "The capacitors of <color=255,240,100>EMP Parasite</color> burned out from repeated surges. Repair is required.",
    ),
    "FHDGravityColossus": (
        "Попадание нарушило гравитационное поле <color=255,240,100>Гравитационного колосса</color>. Трюм вернулся к исходному объёму до ремонта.",
        "Гравистабилизаторы <color=255,240,100>Гравитационного колосса</color> исчерпали ресурс. Требуется ремонт.",
        "Combat damage collapsed the gravity field of <color=255,240,100>Gravity Colossus</color>. Cargo capacity reverted until repaired.",
        "The grav-stabilizers of <color=255,240,100>Gravity Colossus</color> have worn out. Repair is required.",
    ),
    "FHDHyperCache": (
        "Боевой удар сбил пространственный якорь <color=255,240,100>Гиперпространственного тайника</color>. Требуется ремонт.",
        "Стабилизатор <color=255,240,100>Гиперпространственного тайника</color> износился. Требуется ремонт.",
        "A combat hit disrupted the spatial anchor of <color=255,240,100>Hyper Cache</color>. Repair is required.",
        "The stabilizer of <color=255,240,100>Hyper Cache</color> has worn out. Repair is required.",
    ),
    "FHDKamikaze": (
        "Вражеский огонь повредил боевой контур <color=255,240,100>Камикадзе</color>. Требуется ремонт.",
        "Системы перегрузки <color=255,240,100>Камикадзе</color> износились и отключились. Требуется ремонт.",
        "Enemy fire damaged the combat circuit of <color=255,240,100>Kamikaze</color>. Repair is required.",
        "The overload systems of <color=255,240,100>Kamikaze</color> have worn out. Repair is required.",
    ),
    "FHDMicroExtractor": (
        "Попадание вывело из строя манипулятор <color=255,240,100>Микромодульного экстрактора</color>. Требуется ремонт.",
        "Усилитель <color=255,240,100>Микромодульного экстрактора</color> исчерпал рабочий ресурс. Требуется ремонт.",
        "Enemy fire disabled the manipulator of <color=255,240,100>Micromodule Extractor</color>. Repair is required.",
        "The booster core of <color=255,240,100>Micromodule Extractor</color> has worn out. Repair is required.",
    ),
    "FHDOverloadReactor": (
        "Боевое попадание повредило охладитель <color=255,240,100>Реактора перегрузки</color>. Требуется ремонт.",
        "Активная зона <color=255,240,100>Реактора перегрузки</color> износилась и отключилась. Требуется ремонт.",
        "Combat fire damaged the cooler of <color=255,240,100>Overload Reactor</color>. Repair is required.",
        "The core of <color=255,240,100>Overload Reactor</color> has worn out. Repair is required.",
    ),
    "FHDPirateContract": (
        "Вражеский удар повредил транспондер <color=255,240,100>Пиратского контрактора</color>. Требуется ремонт.",
        "Блок верификации <color=255,240,100>Пиратского контрактора</color> износился от частых выплат. Требуется ремонт.",
        "Enemy fire damaged the transponder of <color=255,240,100>Pirate Contractor</color>. Repair is required.",
        "The verification module of <color=255,240,100>Pirate Contractor</color> has worn out. Repair is required.",
    ),
    "FHDRocketMirror": (
        "Попадание сбило отражающие контуры <color=255,240,100>Ракетного отражателя</color>. Требуется ремонт.",
        "Рефлекторные пластины <color=255,240,100>Ракетного отражателя</color> износились. Требуется ремонт.",
        "Enemy fire disrupted the deflector array of <color=255,240,100>Rocket Mirror</color>. Repair is required.",
        "The reflector plates of <color=255,240,100>Rocket Mirror</color> have worn out. Repair is required.",
    ),
    "FHDSmartMagnet": (
        "Вражеский огонь повредил гравизахват <color=255,240,100>Умного магнита</color>. Требуется ремонт.",
        "Катушки наведения <color=255,240,100>Умного магнита</color> исчерпали ресурс. Требуется ремонт.",
        "Enemy fire damaged the grav-coils of <color=255,240,100>Smart Magnet</color>. Repair is required.",
        "The guidance coils of <color=255,240,100>Smart Magnet</color> have worn out. Repair is required.",
    ),
    "FHDSpacePredator": (
        "Попадание вывело из строя притягивающий луч <color=255,240,100>Пространственного хищника</color>. Требуется ремонт.",
        "Эмиттер <color=255,240,100>Пространственного хищника</color> выгорел от перегрузок. Требуется ремонт.",
        "Enemy fire disabled the tractor beam of <color=255,240,100>Space Predator</color>. Repair is required.",
        "The emitter of <color=255,240,100>Space Predator</color> burned out from overload. Repair is required.",
    ),
    "FHDTimeStone": (
        "Сильный удар нарушил темпоральную решётку <color=255,240,100>Осколка вечности</color>. Требуется ремонт.",
        "Темпоральный заряд <color=255,240,100>Осколка вечности</color> истощён после спасения корабля. Требуется ремонт.",
        "A heavy hit fractured the temporal lattice of <color=255,240,100>Time Stone</color>. Repair is required.",
        "The temporal lattice of <color=255,240,100>Time Stone</color> collapsed after saving the ship. Repair is required.",
    ),
    "FHDTradeOracle": (
        "Вражеский огонь повредил аналитический блок <color=255,240,100>Торгового оракула</color>. Требуется ремонт.",
        "Аналитическая матрица <color=255,240,100>Торгового оракула</color> износилась от частых запросов. Требуется ремонт.",
        "Enemy fire damaged the analytics core of <color=255,240,100>Trade Oracle</color>. Repair is required.",
        "The analytics matrix of <color=255,240,100>Trade Oracle</color> has worn out. Repair is required.",
    ),
    "FHDUltraShield": (
        "Попадание перегрузило контур <color=255,240,100>Ультращита</color>. Бонус ГЗП отключён до ремонта.",
        "Резонатор <color=255,240,100>Ультращита</color> исчерпал ресурс. Требуется ремонт.",
        "Enemy fire overloaded <color=255,240,100>Ultra Shield</color>. Shield bonus disabled until repaired.",
        "The resonator of <color=255,240,100>Ultra Shield</color> has worn out. Repair is required.",
    ),
}

# Artifacts that wear passively each turn in space when equipped (t_OnStep)
NO_WEAR_EXEMPT = {
    "FHDDarkContract",
    "FHDDiplomaticMask",
    "FHDPirateContract",
    "FHDTimeStone",
}

PASSIVE_STEP_WEAR_ARTS = {
    "FHDAllScan",
    "FHDArmorConverter",
    "FHDArtefactov",
    "FHDComputer",
    "FHDCreator",
    "FHDDarkContract",
    "FHDDiplomaticMask",
    "FHDGravityColossus",
    "FHDHyperCache",
    "FHDKamikaze",
    "FHDMicroExtractor",
    "FHDOverloadReactor",
    "FHDRocketMirror",
    "FHDSmartMagnet",
    "FHDUltraShield",
}

# Artifacts that wear on trigger / active use
TRIGGER_WEAR_ARTS = {
    # Base % chance of -1 durability per actual work/trigger (divided by 1 + 0.2*TechSkill, min 2%)
    "FHDAllScan": (40, 32, 24, 18, 12),
    "FHDArmorConverter": (25, 20, 15, 11, 8),
    "FHDArtefactov": (35, 28, 21, 15, 10),
    "FHDComputer": (20, 16, 12, 9, 6),
    "FHDCreator": (30, 24, 18, 13, 9),
    "FHDEMPParasite": (40, 32, 24, 18, 12),
    "FHDGravityColossus": (35, 28, 21, 15, 10),
    "FHDHyperCache": (40, 32, 24, 18, 12),
    "FHDKamikaze": (25, 20, 15, 11, 8),
    "FHDMicroExtractor": (30, 24, 18, 13, 9),
    "FHDOverloadReactor": (20, 16, 12, 9, 6),
    "FHDRocketMirror": (30, 24, 18, 13, 9),
    "FHDSmartMagnet": (25, 20, 15, 11, 8),
    "FHDSpacePredator": (40, 32, 24, 18, 12),
    "FHDTradeOracle": (40, 32, 24, 18, 12),
    "FHDUltraShield": (25, 20, 15, 11, 8),
}


def step_wear_lines(art_name: str, art_var: str = "wearArt", ship_var: str = "wearShip") -> List[str]:
    """Pure native Rangers.exe wear (ItemType=8 without NoWear=1): no extra scripted step wear."""
    return []


def trigger_wear_lines(
    art_name: str,
    art_var: str,
    chances: Tuple[int, int, int, int, int],
    ship_var: str = "Player()",
) -> List[str]:
    """Race + Tech-skill scaled -1 wear chance on actual artifact work/trigger."""
    m, p, h, f, g = chances
    return [
        f"if({art_var} && !ItemIsBroken({art_var})) {{",
        f"int fhdWearRace=ItemOwner({art_var});",
        f"int fhdWearCh={h};",
        f"if(fhdWearRace==0) fhdWearCh={m};",
        f"else if(fhdWearRace==1) fhdWearCh={p};",
        f"else if(fhdWearRace==3) fhdWearCh={f};",
        f"else if(fhdWearRace==4 || fhdWearRace==6) fhdWearCh={g};",
        f"int fhdWearTech=ShipSkill({ship_var},2);",
        "if(fhdWearTech>0) fhdWearCh=(fhdWearCh*10)/(10+fhdWearTech*2);",
        "if(fhdWearCh<2) fhdWearCh=2;",
        "if(Rnd(1,100)<=fhdWearCh) {",
        f"int fhdNewDur=ItemDurability({art_var})-1;",
        "if(fhdNewDur<0) fhdNewDur=0;",
        f"ItemDurability({art_var},fhdNewDur);",
        f"if(ItemIsBroken({art_var})) Ether(8,'',CT('Artefacts.CustomArtefacts.{art_name}.BrokenInUse'));",
        "}",
        "}",
    ]


def jump_wear_lines(art_name: str, art_var: str, ship_var: str) -> List[str]:
    """Roll -1 trigger wear once per hyperjump between star systems (uses invisible CustomArtTextData slot 2)."""
    return [
        f"if(ScriptItemActionType(t_OnStep) && {art_var} && ItemIsInUse({art_var}) && !ItemIsBroken({art_var})) {{",
        f"dword fhdJwStar=ShipStar({ship_var});",
        "if(fhdJwStar) {",
        "str fhdJwCur=StarName(fhdJwStar);",
        f"str fhdJwPrev=CustomArtTextData({art_var},2);",
        f"if(fhdJwPrev=='') CustomArtTextData({art_var},2,fhdJwCur);",
        "else if(fhdJwPrev!=fhdJwCur) {",
        f"CustomArtTextData({art_var},2,fhdJwCur);",
    ] + trigger_wear_lines(art_name, art_var, TRIGGER_WEAR_ARTS[art_name], ship_var) + [
        "}",
        "}",
        "}",
    ]


def event_wear_lines(art_name: str, ev_type: str, art_var: str, ship_var: str) -> List[str]:
    """Roll -1 trigger wear on a specific combat event (t_OnWeaponShot / t_OnTakingDamage) and exit."""
    return [
        f"if(ScriptItemActionType({ev_type})) {{",
        f"if({art_var} && ItemIsInUse({art_var}) && !ItemIsBroken({art_var})) {{",
    ] + trigger_wear_lines(art_name, art_var, TRIGGER_WEAR_ARTS[art_name], ship_var) + [
        "}",
        "exit;",
        "}",
    ]


def _get_child(node, name: str):
    for c in node.children:
        if c.name == name:
            return c
    return None


def _set_param(BPNode, parent, name: str, value: str):
    c = _get_child(parent, name)
    if c is not None:
        c.value = value
    else:
        parent.children.append(BPNode(name=name, is_block=False, value=value))


def _remove_child(parent, name: str):
    parent.children = [c for c in parent.children if c.name != name]


def _renumber_code_block(BPNode, blk, lines: List[str]):
    width = 3 if len(lines) >= 100 else 2
    # Keep 3-digit width for consistency with FHD_Artifacts
    width = 3
    blk.children = [
        BPNode(name=f"{i:0{width}d}", is_block=False, value=ln)
        for i, ln in enumerate(lines, 1)
    ]


def _get_code_lines(blk) -> List[str]:
    return [c.value for c in blk.children if not c.is_block]


def _ensure_event_type(BPNode, art_node, ev: str):
    p = _get_child(art_node, "OnActCodeTypes")
    if p is None:
        art_node.children.append(BPNode(name="OnActCodeTypes", is_block=False, value=ev))
    else:
        parts = [x.strip() for x in p.value.split(",") if x.strip()]
        if ev not in parts:
            parts.append(ev)
            p.value = ",".join(parts)


def apply_main_durability_guards(main_txt: str) -> str:
    """Add !ItemIsBroken checks to Main.dat hooks."""
    main_txt = main_txt.replace(
        "if(a && ItemIsInUse(a) && EquipmentImageName(a)=='FHDHyperCache'",
        "if(a && ItemIsInUse(a) && !ItemIsBroken(a) && EquipmentImageName(a)=='FHDHyperCache'",
    )
    main_txt = main_txt.replace(
        "if(candidate && ItemIsInUse(candidate) && EquipmentImageName(candidate)=='FHDAllScan')",
        "if(candidate && ItemIsInUse(candidate) && !ItemIsBroken(candidate) && EquipmentImageName(candidate)=='FHDAllScan')",
    )
    return main_txt


def apply_lang_durability_system(root, BPNode, lang: str = "rus"):
    """Mutate parsed Lang BPNode tree in-place to enable race-dependent durability for all 20 artifacts."""
    arts_blk = _get_child(_get_child(root, "Artefacts"), "CustomArtefacts")
    assert arts_blk is not None, "CustomArtefacts block missing"

    broken_label = "(сломан)" if lang == "rus" else "(broken)"
    broken_msg_use = (
        "Артефакт сломан и требует ремонта на научной или пиратской базе."
        if lang == "rus"
        else "This artifact is broken and requires repair at a Science or Pirate Base."
    )

    for art in arts_blk.children:
        name = art.name
        if name not in BROKEN_TEXTS or name in NO_WEAR_EXEMPT:
            continue

        # 1. Remove NoWear=1 so Rangers.exe makes it ItemType=8 (native wearable artifact)
        _remove_child(art, "NoWear")

        # 2. Add Broken, BrokenInBattle, BrokenInUse
        ru_b, ru_u, en_b, en_u = BROKEN_TEXTS[name]
        _set_param(BPNode, art, "Broken", broken_label)
        _set_param(BPNode, art, "BrokenInBattle", ru_b if lang == "rus" else en_b)
        _set_param(BPNode, art, "BrokenInUse", ru_u if lang == "rus" else en_u)

        # 3. Guard OnUseCode if present
        use_blk = _get_child(art, "OnUseCode")
        if use_blk is not None:
            ulines = _get_code_lines(use_blk)
            if name == "FHDTradeOracle":
                # Guard broken + apply race wear when oracle is used
                guard = [
                    "dword fhdOracleArt=CurItem();",
                    f"if(fhdOracleArt && ItemIsBroken(fhdOracleArt)) {{ MessageBox('{broken_msg_use}'); exit; }}",
                ]
                # Insert wear right after ItemIsInUse check (line 3) so only valid use wears it
                new_ulines = []
                inserted_wear = False
                for ln in ulines:
                    new_ulines.append(ln)
                    if not inserted_wear and "ItemIsInUse(CurItem())" in ln:
                        new_ulines.extend(trigger_wear_lines(name, "fhdOracleArt", TRIGGER_WEAR_ARTS[name]))
                        inserted_wear = True
                _renumber_code_block(BPNode, use_blk, guard + new_ulines)
            elif name == "FHDAllScan":
                guard = [
                    "dword fhdUseArt=CurItem();",
                    f"if(fhdUseArt && ItemIsBroken(fhdUseArt)) {{ MessageBox('{broken_msg_use}'); exit; }}",
                ]
                # Append wear at end of OnUseCode (only reached when scan actually finds stations)
                _renumber_code_block(BPNode, use_blk, guard + ulines + trigger_wear_lines(name, "fhdUseArt", TRIGGER_WEAR_ARTS[name]))
            else:
                guard = [
                    "dword fhdUseArt=CurItem();",
                    f"if(fhdUseArt && ItemIsBroken(fhdUseArt)) {{ MessageBox('{broken_msg_use}'); exit; }}",
                ]
                _renumber_code_block(BPNode, use_blk, guard + ulines)

        # 4. Patch OnActCode per artifact
        act_blk = _get_child(art, "OnActCode")

        if name == "FHDComputer":
            _ensure_event_type(BPNode, art, "t_OnWeaponShot")
            if act_blk is None:
                act_blk = BPNode(name="OnActCode", is_block=True, sorted_flag=True)
                art.children.append(act_blk)
            comp_lines = [
                "dword fhdCompArt=CurItem();",
                "dword fhdCompShip=Player();",
                "if(!fhdCompArt || !fhdCompShip) exit;",
                "if(ScriptItemActShip() && ScriptItemActShip()!=fhdCompShip) exit;",
            ] + event_wear_lines(name, "t_OnWeaponShot", "fhdCompArt", "fhdCompShip")
            _renumber_code_block(BPNode, act_blk, comp_lines)
            continue

        if act_blk is None:
            continue

        lines = _get_code_lines(act_blk)

        if name == "FHDAllScan":
            # Add step wear before installed check, and treat broken as uninstalled
            out = []
            for ln in lines:
                if ln.startswith("int installed=ItemIsInUse(art);"):
                    out.extend(step_wear_lines(name, "art", "player"))
                    out.append(ln)
                elif ln.startswith("int ending=0;"):
                    out.append(ln)
                    out.append("if(ItemIsBroken(art)) { installed=0; ending=1; }")
                else:
                    out.append(ln)
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDArmorConverter":
            _ensure_event_type(BPNode, art, "t_OnTakingDamage")
            out = []
            for ln in lines:
                if ln.startswith("int enabled=ItemIsInUse(artifact);"):
                    ev_lns = event_wear_lines(name, "t_OnTakingDamage", "artifact", "ranger")
                    ev_lns[-2] = "if(!ItemIsBroken(artifact)) exit;"
                    out.extend(ev_lns)
                    out.append(ln)
                    out.append("if(ItemIsBroken(artifact)) enabled=0;")
                else:
                    out.append(ln)
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDArtefactov":
            _ensure_event_type(BPNode, art, "t_OnStep")
            prefix = [
                "dword fhdArfArt=CurItem();",
                "dword fhdArfShip=Player();",
                "if(!fhdArfArt || !fhdArfShip) exit;",
                "if(ScriptItemActShip() && ScriptItemActShip()!=fhdArfShip) exit;",
            ] + jump_wear_lines(name, "fhdArfArt", "fhdArfShip") + [
                "if(ScriptItemActionType(t_OnStep)) {",
                "if(ItemIsBroken(fhdArfArt)) CreateActCodeEvent(t_OnNonStandartEqChange,'FHDAF_Manager0813',fhdArfShip);",
                "exit;",
                "}",
                "if(ScriptItemActionType(t_OnItemEquip) && ItemIsBroken(fhdArfArt)) exit;",
            ]
            _renumber_code_block(BPNode, act_blk, prefix + lines)

        elif name == "FHDCreator":
            out = []
            for ln in lines:
                if ln.startswith("int active=ItemIsInUse(art);"):
                    out.extend(jump_wear_lines(name, "art", "player"))
                    out.append(ln)
                    out.append("if(ItemIsBroken(art)) active=0;")
                else:
                    out.append(ln)
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDDarkContract":
            out = []
            for ln in lines:
                out.append(ln)
                if ln.startswith("if(!contract || !ranger || !ItemIsInUse(contract)) exit;"):
                    out.extend(step_wear_lines(name, "contract", "ranger"))
                    out.append("if(ItemIsBroken(contract)) exit;")
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDDiplomaticMask":
            out = []
            for ln in lines:
                out.append(ln)
                if ln.startswith("if(!charmArt || !charmOwner) exit;"):
                    out.extend(step_wear_lines(name, "charmArt", "charmOwner"))
                elif ln.startswith("if(!ItemIsInUse(a)) cancel=1;"):
                    out.append("if(ItemIsBroken(a)) cancel=1;")
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDEMPParasite":
            out = []
            inserted_guard = False
            for ln in lines:
                out.append(ln)
                if not inserted_guard and ln.startswith("if(!parasite || !ranger || !ItemIsInUse(parasite)) exit;"):
                    out.append("if(ItemIsBroken(parasite)) exit;")
                    inserted_guard = True
            # Append race wear at end of OnActCode (reached only when damage/disable actually fired)
            out.extend(trigger_wear_lines(name, "parasite", TRIGGER_WEAR_ARTS[name]))
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDGravityColossus":
            out = []
            for ln in lines:
                if ln.startswith("int enabled=ItemIsInUse(artifact);"):
                    out.extend(jump_wear_lines(name, "artifact", "ranger"))
                    out.append(ln)
                    out.append("if(ItemIsBroken(artifact)) enabled=0;")
                else:
                    out.append(ln)
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDHyperCache":
            out = []
            for ln in lines:
                out.append(ln)
                if ln.startswith("if(!a || !Player() || !ItemIsInUse(a)) exit;"):
                    out.append("dword fhdHcShip=Player();")
                    out.append("if(ItemIsBroken(a)) exit;")
                elif ln.startswith("if(loot) AddItemToShip(Player(),loot);"):
                    out.append("if(loot) {")
                    out.extend(trigger_wear_lines(name, "a", TRIGGER_WEAR_ARTS[name], "fhdHcShip"))
                    out.append("}")
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDKamikaze":
            _ensure_event_type(BPNode, art, "t_OnWeaponShot")
            out = []
            for ln in lines:
                if ln.startswith("if(ScriptItemActionType(t_OnShowingItemInfo)) {"):
                    out.extend(event_wear_lines(name, "t_OnWeaponShot", "artifact", "ranger"))
                    out.append(ln)
                elif ln.startswith("if(ScriptItemActionType(t_OnItemDeEquip) || ScriptItemActionType(t_OnItemDestroy)) ending=1;"):
                    out.append(ln)
                    out.append("if(ItemIsBroken(artifact)) ending=1;")
                else:
                    out.append(ln)
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDMicroExtractor":
            out = []
            inserted_step = False
            for ln in lines:
                out.append(ln)
                if not inserted_step and ln.startswith("if(!used || !ship) exit;"):
                    out.extend(jump_wear_lines(name, "used", "ship"))
                    out.append("if(ItemIsBroken(used) && !ScriptItemActionType(t_OnAnotherItem)) { CreateActCodeEvent(t_OnNonStandartEqChange,'FHDME_Manager0825',ship,used,0,-825); exit; }")
                    out.append("if(ItemIsBroken(used) && ScriptItemActionType(t_OnAnotherItem)) exit;")
                    inserted_step = True
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDOverloadReactor":
            _ensure_event_type(BPNode, art, "t_OnWeaponShot")
            out = []
            for ln in lines:
                if ln.startswith("if(ScriptItemActionType(t_OnShowingItemInfo)) {"):
                    out.extend(event_wear_lines(name, "t_OnWeaponShot", "artifact", "ranger"))
                    out.append(ln)
                elif ln.startswith("if(ScriptItemActionType(t_OnItemDeEquip) || ScriptItemActionType(t_OnItemDestroy)) ending=1;"):
                    out.append(ln)
                    out.append("if(ItemIsBroken(artifact)) ending=1;")
                else:
                    out.append(ln)
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDPirateContract":
            out = []
            for ln in lines:
                out.append(ln)
                if ln.startswith("if(!contract || !ranger || !ItemIsInUse(contract)) exit;"):
                    out.append("if(ItemIsBroken(contract)) exit;")
            out.extend(trigger_wear_lines(name, "contract", TRIGGER_WEAR_ARTS[name]))
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDRocketMirror":
            out = []
            for ln in lines:
                out.append(ln)
                if ln.startswith("if(!ranger || !a || !ItemIsInUse(a)) exit;"):
                    out.extend(step_wear_lines(name, "a", "ranger"))
                    out.append("if(ItemIsBroken(a)) exit;")
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDSmartMagnet":
            out = []
            for ln in lines:
                out.append(ln)
                if ln.startswith("if(!art || !Player() || !ItemIsInUse(art)) exit;"):
                    out.append("dword fhdMagShip=Player();")
                    out.append("if(ItemIsBroken(art)) exit;")
                elif ln.startswith("dword magnetShip=Player();"):
                    out.append("if(usedMagnet && ItemIsBroken(usedMagnet)) exit;")
            # Roll work wear once per cargo/item picked up on this turn (assigned>0)
            out.append("if(assigned>0) {")
            out.append("int fhdMagW=0;")
            out.append("while(fhdMagW<assigned && !ItemIsBroken(art)) {")
            out.extend(trigger_wear_lines(name, "art", TRIGGER_WEAR_ARTS[name], "fhdMagShip"))
            out.append("fhdMagW=fhdMagW+1;")
            out.append("}")
            out.append("}")
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDSpacePredator":
            out = []
            for ln in lines:
                out.append(ln)
                if ln.startswith("if(!ItemIsInUse(art)) exit;"):
                    out.append("if(ItemIsBroken(art)) exit;")
            out.extend(trigger_wear_lines(name, "art", TRIGGER_WEAR_ARTS[name]))
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDTimeStone":
            out = []
            for ln in lines:
                out.append(ln)
                if ln.startswith("if(!ItemIsInUse(crystal)) exit;"):
                    out.append("if(ItemIsBroken(crystal)) exit;")
            out.extend(trigger_wear_lines(name, "crystal", TRIGGER_WEAR_ARTS[name]))
            _renumber_code_block(BPNode, act_blk, out)

        elif name == "FHDUltraShield":
            _ensure_event_type(BPNode, art, "t_OnTakingDamage")
            out = []
            for ln in lines:
                out.append(ln)
                if ln.startswith("if(!artifact || !ranger) exit;"):
                    ev_lns = event_wear_lines(name, "t_OnTakingDamage", "artifact", "ranger")
                    ev_lns[-2] = "if(ItemIsBroken(artifact)) CreateActCodeEvent(t_OnNonStandartEqChange,'FHDUS_Manager085',ranger,artifact,0,-850); exit;"
                    out.extend(ev_lns)
                    out.append("if(ItemIsBroken(artifact)) { CreateActCodeEvent(t_OnNonStandartEqChange,'FHDUS_Manager085',ranger,artifact,0,-850); exit; }")
            _renumber_code_block(BPNode, act_blk, out)

    # 5. Patch FHDAF_Manager0813 in ShipInfo.AddInfo.CustomInfos to ignore broken FHDArtefactov
    si = _get_child(root, "ShipInfo")
    if si is not None:
        ai = _get_child(si, "AddInfo")
        if ai is not None:
            ci = _get_child(ai, "CustomInfos")
            if ci is not None:
                mgr = _get_child(ci, "FHDAF_Manager0813")
                if mgr is not None:
                    code_blk = _get_child(mgr, "OnActCode")
                    if code_blk is not None:
                        for c in code_blk.children:
                            if not c.is_block and "EquipmentImageName(candidate)=='FHDArtefactov'" in c.value and "!ItemIsBroken(candidate)" not in c.value:
                                c.value = c.value.replace(
                                    "EquipmentImageName(candidate)=='FHDArtefactov'",
                                    "!ItemIsBroken(candidate) && EquipmentImageName(candidate)=='FHDArtefactov'",
                                )
                # 6. Patch FHDART_RM_SHOT_HOOK_V1 to apply work wear when FHDRocketMirror intercepts a missile
                rm_hook = _get_child(ci, "FHDART_RM_SHOT_HOOK_V1")
                if rm_hook is not None:
                    rm_blk = _get_child(rm_hook, "OnActCode")
                    if rm_blk is not None:
                        rm_lines = _get_code_lines(rm_blk)
                        rm_out = []
                        for ln in rm_lines:
                            rm_out.append(ln)
                            if ln.startswith("ShipCustomShipInfoData(shooter,'FHDART_RM_SHOT_HOOK_V1',3,pending+1);"):
                                rm_out.extend([
                                    "int fhdRmI=0;",
                                    "while(fhdRmI<ShipArts(player)) {",
                                    "dword fhdRmArt=ShipArts(player,fhdRmI);",
                                    "if(fhdRmArt && ItemIsInUse(fhdRmArt) && !ItemIsBroken(fhdRmArt) && EquipmentImageName(fhdRmArt)=='FHDRocketMirror') {",
                                ] + trigger_wear_lines("FHDRocketMirror", "fhdRmArt", TRIGGER_WEAR_ARTS["FHDRocketMirror"], "player") + [
                                    "break;",
                                    "}",
                                    "fhdRmI=fhdRmI+1;",
                                    "}",
                                ])
                        _renumber_code_block(BPNode, rm_blk, rm_out)


def serialize_blockpar_text(node, indent: int = 0) -> str:
    """Serialize BPNode back to canonical BlockPar text format."""
    lines = []
    pad = "    " * indent
    for c in node.children:
        if not c.is_block:
            lines.append(f"{pad}{c.name}={c.value}")
        else:
            caret = "^" if c.sorted_flag else ""
            lines.append(f"{pad}{c.name} {caret}{{")
            lines.append(serialize_blockpar_text(c, indent + 1))
            lines.append(f"{pad}}}")
    return "\n".join(lines)
