#!/usr/bin/env python3
"""
Runtime logic & edge-case bugfixes for FHD_Artifacts v0.9:
  1. FHDME_Manager0825 (FHDMicroExtractor): idempotent tracking — never strips & re-adds
     stats on already-boosted equipped items; checks leaving/arriving/forceRestore (-826)
     directly with strict nested null-guards (RScript does NOT short-circuit &&, so
     Id(0)/EquipmentImageName(0)/ItemIsInUse(0) must never be evaluated on 0); never wipes
     slot records when prev==0 during UI events (only on t_OnStep); fixes infinite stat
     multiplication on equip/unequip and mutual ratcheting with FHDUltraShield.
  2. FHDMicroExtractor (t_OnAnotherItem): force-restores target equipment (-826) BEFORE
     ModuleToEquipment(-1, equipment) so MM extraction never corrupts base stats.
  3. FHDUS_Manager085 (FHDUltraShield): same idempotent + cursor-safe tracking with strict
     nested null-guards for DefGenerator, plus leaving check for FHDUltraShield on drop/storage.
  4. FHDGravityColossus: calls ShipCalcParam(ranger) after modifying ShipSpecialBonuses(3)
     before reading ShipJump(ranger) in the 15-parsec cap loop.
  5. FHDDarkContract: adds t_OnItemDeEquip and clears pending kill-XP snapshot when
     unequipped (prevents XP duplication exploit).
  6. FHDArmorConverter: adds t_OnPlayerChangeHull to OnActCodeTypes.
"""

from __future__ import annotations
from typing import List
import durability_patch as dp


FHDME_MANAGER_CODE: List[str] = [
    "dword ranger=Player();",
    "if(!ranger) exit;",
    "int manager=ShipFindCustomShipInfoByType(ranger,'FHDME_Manager0825');",
    "if(manager<0) exit;",
    "if(ShipCustomShipInfoData(ranger,manager,1)>0) exit;",
    "ShipCustomShipInfoData(ranger,manager,1,1);",
    "int changed=0;",
    "int active=ArtefactTypeInUse(ranger,'FHDMicroExtractor');",
    "if(ScriptItemActParam()==-825) {",
    "dword excl=ScriptItemActObject1();",
    "if(excl) { if(ItemIsInUse(excl)) active=active-1; }",
    "}",
    "dword leaving=0;",
    "if(ScriptItemActionType(t_OnItemDeEquip) || ScriptItemActionType(t_OnDropItem) || ScriptItemActionType(t_OnDropItemFixed) || ScriptItemActionType(t_OnMovingItemToStorage)) leaving=ScriptItemActObject1();",
    "if(leaving) {",
    "if(ScriptItemActParam()!=-825) {",
    "if(EquipmentImageName(leaving)=='FHDMicroExtractor') {",
    "if(ItemIsInUse(leaving)) active=active-1;",
    "}",
    "}",
    "}",
    "dword arriving=0;",
    "if(ScriptItemActionType(t_OnItemEquip)) arriving=ScriptItemActObject1();",
    "dword forceRestore=0;",
    "if(ScriptItemActParam()==-826) forceRestore=ScriptItemActObject1();",
    "int isStep=ScriptItemActionType(t_OnStep);",
    "int k=1;",
    "while(k<=12) {",
    "str ks=k;",
    "str sname='FHDME_Slot0825_'+ks;",
    "int sidx=ShipFindCustomShipInfoByType(ranger,sname);",
    "if(sidx>=0) {",
    "int savedId=ShipCustomShipInfoData(ranger,sidx,1);",
    "if(savedId>0) {",
    "dword prev=0;",
    "if(leaving) { if(Id(leaving)==savedId) prev=leaving; }",
    "if(!prev) { if(arriving) { if(Id(arriving)==savedId) prev=arriving; } }",
    "if(!prev) { if(forceRestore) { if(Id(forceRestore)==savedId) prev=forceRestore; } }",
    "if(!prev) {",
    "int pi=1;",
    "while(pi<ShipItems(ranger)) {",
    "dword pit=ShipItems(ranger,pi);",
    "if(pit) { if(Id(pit)==savedId) { prev=pit; break; } }",
    "pi=pi+1;",
    "}",
    "}",
    "if(!prev) prev=IdToItem(savedId);",
    "int keep=0;",
    "if(active>0) {",
    "if(prev) {",
    "if(prev!=leaving && prev!=forceRestore) {",
    "int inUsePrev=ItemIsInUse(prev);",
    "if(inUsePrev || prev==arriving) {",
    "if(EqModule(prev)>=0) keep=1;",
    "}",
    "}",
    "}",
    "}",
    "if(!keep) {",
    "if(prev) {",
    "int d0=ShipCustomShipInfoData(ranger,sidx,2);",
    "int d1=ShipCustomShipInfoData(ranger,sidx,3);",
    "if(d0>0) { int cur0=GetEquipmentStats(prev,0)-d0; if(cur0<1) cur0=1; SetEquipmentStats(prev,cur0,0); changed=1; }",
    "if(d1>0) { int cur1=GetEquipmentStats(prev,1)-d1; if(cur1<1) cur1=1; SetEquipmentStats(prev,cur1,1); changed=1; }",
    "ShipCustomShipInfoData(ranger,sidx,1,0);",
    "ShipCustomShipInfoData(ranger,sidx,2,0);",
    "ShipCustomShipInfoData(ranger,sidx,3,0);",
    "} else if(isStep) {",
    "ShipCustomShipInfoData(ranger,sidx,1,0);",
    "ShipCustomShipInfoData(ranger,sidx,2,0);",
    "ShipCustomShipInfoData(ranger,sidx,3,0);",
    "}",
    "}",
    "}",
    "}",
    "k=k+1;",
    "}",
    "if(active>0 && !forceRestore) {",
    "unknown eqList=newarray(13);",
    "eqList[0]=ShipEqInSlot(ranger,t_FuelTanks);",
    "eqList[1]=ShipEqInSlot(ranger,t_Engine);",
    "eqList[2]=ShipEqInSlot(ranger,t_Radar);",
    "eqList[3]=ShipEqInSlot(ranger,t_Scaner);",
    "eqList[4]=ShipEqInSlot(ranger,t_RepairRobot);",
    "eqList[5]=ShipEqInSlot(ranger,t_CargoHook);",
    "eqList[6]=ShipEqInSlot(ranger,t_DefGenerator);",
    "eqList[7]=ShipWeapon(ranger,1);",
    "eqList[8]=ShipWeapon(ranger,2);",
    "eqList[9]=ShipWeapon(ranger,3);",
    "eqList[10]=ShipWeapon(ranger,4);",
    "eqList[11]=ShipWeapon(ranger,5);",
    "eqList[12]=arriving;",
    "int ei=0;",
    "while(ei<13) {",
    "dword eq=eqList[ei];",
    "if(eq) {",
    "if(eq!=leaving) {",
    "int inUseEq=ItemIsInUse(eq);",
    "if(inUseEq || eq==arriving) {",
    "if(EqModule(eq)>=0) {",
    "int etype=ItemType(eq);",
    "int validType=0;",
    "if((etype>=t_FuelTanks && etype<=t_DefGenerator) || (etype>=t_Weapon1 && etype<=t_CustomWeapon)) validType=1;",
    "if(validType) {",
    "int eqId=Id(eq);",
    "int already=0;",
    "int freeSlot=0;",
    "int ck=1;",
    "while(ck<=12) {",
    "str cks=ck;",
    "int cidx=ShipFindCustomShipInfoByType(ranger,'FHDME_Slot0825_'+cks);",
    "int cid=0;",
    "if(cidx>=0) cid=ShipCustomShipInfoData(ranger,cidx,1);",
    "if(cid==eqId) { already=1; break; }",
    "if(cid==0 && freeSlot==0) freeSlot=ck;",
    "ck=ck+1;",
    "}",
    "if(!already && freeSlot>0) {",
    "int s0=GetEquipmentStats(eq,0);",
    "int add0=(s0*15+50)/100;",
    "if(s0>0 && add0<1) add0=1;",
    "if(etype==t_DefGenerator) { if(s0+add0>99) add0=99-s0; if(add0<0) add0=0; }",
    "int add1=0;",
    "if(etype==t_Engine || etype==t_CargoHook || (etype>=t_Weapon1 && etype<=t_CustomWeapon)) {",
    "int s1=GetEquipmentStats(eq,1);",
    "add1=(s1*15+50)/100;",
    "if(s1>0 && add1<1) add1=1;",
    "}",
    "if(add0>0 || add1>0) {",
    "if(add0>0) SetEquipmentStats(eq,s0+add0,0);",
    "if(add1>0) SetEquipmentStats(eq,GetEquipmentStats(eq,1)+add1,1);",
    "str sn=freeSlot;",
    "str stag='FHDME_Slot0825_'+sn;",
    "if(ShipFindCustomShipInfoByType(ranger,stag)<0) ShipAddCustomShipInfo(ranger,stag,'NoShow');",
    "int stIdx=ShipFindCustomShipInfoByType(ranger,stag);",
    "ShipCustomShipInfoData(ranger,stIdx,1,eqId);",
    "ShipCustomShipInfoData(ranger,stIdx,2,add0);",
    "ShipCustomShipInfoData(ranger,stIdx,3,add1);",
    "changed=1;",
    "}",
    "}",
    "}",
    "}",
    "}",
    "}",
    "}",
    "ei=ei+1;",
    "}",
    "}",
    "if(changed) ShipCalcParam(ranger);",
    "ShipCustomShipInfoData(ranger,manager,1,0);",
]


FHDUS_MANAGER_CODE: List[str] = [
    "dword ranger=Player();",
    "if(!ranger) exit;",
    "int manager=ShipFindCustomShipInfoByType(ranger,'FHDUS_Manager085');",
    "if(manager<0) exit;",
    "if(ShipCustomShipInfoData(ranger,manager,1)>0) exit;",
    "ShipCustomShipInfoData(ranger,manager,1,1);",
    "int active=ArtefactTypeInUse(ranger,'FHDUltraShield');",
    "if(ScriptItemActParam()==-850) {",
    "dword excluded=ScriptItemActObject1();",
    "if(excluded) { if(ItemIsInUse(excluded)) active=active-1; }",
    "}",
    "dword leaving=0;",
    "if(ScriptItemActionType(t_OnItemDeEquip) || ScriptItemActionType(t_OnDropItem) || ScriptItemActionType(t_OnDropItemFixed) || ScriptItemActionType(t_OnMovingItemToStorage)) leaving=ScriptItemActObject1();",
    "if(leaving) {",
    "if(ScriptItemActParam()!=-850) {",
    "if(EquipmentImageName(leaving)=='FHDUltraShield') {",
    "if(ItemIsInUse(leaving)) active=active-1;",
    "}",
    "}",
    "}",
    "dword arriving=0;",
    "if(ScriptItemActionType(t_OnItemEquip)) arriving=ScriptItemActObject1();",
    "int isStep=ScriptItemActionType(t_OnStep);",
    "int beforeRadar=ShipSpecialBonuses(ranger,13);",
    "int beforeHook=ShipSpecialBonuses(ranger,16);",
    "ShipSpecialBonuses(ranger,13,beforeRadar+ShipCustomShipInfoData(ranger,manager,2));",
    "ShipSpecialBonuses(ranger,16,beforeHook+ShipCustomShipInfoData(ranger,manager,3));",
    "int blockedRadar=0;",
    "int blockedHook=0;",
    "dword hull=ShipItems(ranger,0);",
    "if(active>0 && hull) {",
    "if(ShipSlots(ranger,3)>0) {",
    "blockedRadar=GetEquipmentStats(hull,3)+ShipSpecialBonuses(ranger,13);",
    "if(blockedRadar<0) blockedRadar=0;",
    "ShipSpecialBonuses(ranger,13,ShipSpecialBonuses(ranger,13)-blockedRadar);",
    "}",
    "if(ShipSlots(ranger,6)>0) {",
    "blockedHook=GetEquipmentStats(hull,6)+ShipSpecialBonuses(ranger,16);",
    "if(blockedHook<0) blockedHook=0;",
    "ShipSpecialBonuses(ranger,16,ShipSpecialBonuses(ranger,16)-blockedHook);",
    "}",
    "}",
    "ShipCustomShipInfoData(ranger,manager,2,blockedRadar);",
    "ShipCustomShipInfoData(ranger,manager,3,blockedHook);",
    "int needCalc=0;",
    "if(beforeRadar!=ShipSpecialBonuses(ranger,13) || beforeHook!=ShipSpecialBonuses(ranger,16)) needCalc=1;",
    "int state=ShipFindCustomShipInfoByType(ranger,'FHDUS_Generator085');",
    "if(state<0) { ShipAddCustomShipInfo(ranger,'FHDUS_Generator085','NoShow'); state=ShipFindCustomShipInfoByType(ranger,'FHDUS_Generator085'); }",
    "int savedID=ShipCustomShipInfoData(ranger,state,1);",
    "int kept=0;",
    "if(savedID>0) {",
    "dword previous=0;",
    "if(leaving) { if(Id(leaving)==savedID) previous=leaving; }",
    "if(!previous) { if(arriving) { if(Id(arriving)==savedID) previous=arriving; } }",
    "if(!previous) {",
    "int i=1;",
    "while(i<ShipItems(ranger)) {",
    "dword item=ShipItems(ranger,i);",
    "if(item) { if(Id(item)==savedID) { previous=item; break; } }",
    "i=i+1;",
    "}",
    "}",
    "if(!previous) previous=IdToItem(savedID);",
    "if(active>0) {",
    "if(previous) {",
    "if(previous!=leaving) {",
    "int inUsePrev=ItemIsInUse(previous);",
    "if(inUsePrev || previous==arriving) kept=1;",
    "}",
    "}",
    "}",
    "if(!kept) {",
    "if(previous) {",
    "int original=GetEquipmentStats(previous)-ShipCustomShipInfoData(ranger,state,2);",
    "if(original<0) original=0;",
    "SetEquipmentStats(previous,original);",
    "ShipCustomShipInfoData(ranger,state,1,0);",
    "ShipCustomShipInfoData(ranger,state,2,0);",
    "needCalc=1;",
    "} else if(isStep) {",
    "ShipCustomShipInfoData(ranger,state,1,0);",
    "ShipCustomShipInfoData(ranger,state,2,0);",
    "}",
    "}",
    "}",
    "if(active>0 && !kept && ShipCustomShipInfoData(ranger,state,1)==0) {",
    "dword generator=ShipEqInSlot(ranger,t_DefGenerator);",
    "if(!generator) { if(arriving) { if(ItemType(arriving)==t_DefGenerator) generator=arriving; } }",
    "if(generator) {",
    "if(generator!=leaving) {",
    "int inUseGen=ItemIsInUse(generator);",
    "if(inUseGen || generator==arriving) {",
    "int strength=GetEquipmentStats(generator);",
    "int doubled=strength*2;",
    "if(doubled>99) doubled=99;",
    "if(doubled<strength) doubled=strength;",
    "ShipCustomShipInfoData(ranger,state,1,Id(generator));",
    "ShipCustomShipInfoData(ranger,state,2,doubled-strength);",
    "SetEquipmentStats(generator,doubled);",
    "needCalc=1;",
    "}",
    "}",
    "}",
    "}",
    "if(needCalc) ShipCalcParam(ranger);",
    "ShipCustomShipInfoData(ranger,manager,1,0);",
]


def apply_bugfixes(root, BPNode):
    arts_root = dp._get_child(dp._get_child(root, "Artefacts"), "CustomArtefacts")
    ci_root = dp._get_child(dp._get_child(dp._get_child(root, "ShipInfo"), "AddInfo"), "CustomInfos")

    # 1. Replace FHDME_Manager0825 OnActCode with idempotent, cursor-safe version
    me_mgr = dp._get_child(ci_root, "FHDME_Manager0825")
    assert me_mgr is not None, "FHDME_Manager0825 not found"
    dp._renumber_code_block(BPNode, dp._get_child(me_mgr, "OnActCode"), FHDME_MANAGER_CODE)

    # 2. Replace FHDUS_Manager085 OnActCode with idempotent, cursor-safe version
    us_mgr = dp._get_child(ci_root, "FHDUS_Manager085")
    assert us_mgr is not None, "FHDUS_Manager085 not found"
    dp._renumber_code_block(BPNode, dp._get_child(us_mgr, "OnActCode"), FHDUS_MANAGER_CODE)

    # 3. FHDMicroExtractor: force-restore equipment (-826) BEFORE ModuleToEquipment(-1, equipment)
    me_art = dp._get_child(arts_root, "FHDMicroExtractor")
    me_act = dp._get_child(me_art, "OnActCode")
    me_lines = dp._get_code_lines(me_act)
    me_out = []
    injected_pre = False
    for ln in me_lines:
        if ln.strip() == "ModuleToEquipment(-1,equipment);":
            me_out.append("if(ShipFindCustomShipInfoByType(ship,'FHDME_Manager0825')>=0) CreateActCodeEvent(t_OnNonStandartEqChange,'FHDME_Manager0825',ship,equipment,0,-826);")
            injected_pre = True
        me_out.append(ln)
    assert injected_pre, "ModuleToEquipment(-1,equipment) not found in FHDMicroExtractor"
    dp._renumber_code_block(BPNode, me_act, me_out)

    # 4. FHDGravityColossus: add ShipCalcParam(ranger) before reading ShipJump(ranger)
    gc_art = dp._get_child(arts_root, "FHDGravityColossus")
    gc_act = dp._get_child(gc_art, "OnActCode")
    gc_lines = dp._get_code_lines(gc_act)
    gc_out = []
    gc_hits = 0
    for ln in gc_lines:
        gc_out.append(ln)
        if ln.strip() in (
            "if(currentJumpBonus!=0) ShipSpecialBonuses(ranger,3,ShipSpecialBonuses(ranger,3)-currentJumpBonus);",
            "ShipSpecialBonuses(ranger,3,ShipSpecialBonuses(ranger,3)+freshJumpBonus);",
            "ShipSpecialBonuses(ranger,3,ShipSpecialBonuses(ranger,3)-1);",
        ):
            gc_out.append("ShipCalcParam(ranger);")
            gc_hits += 1
    assert gc_hits == 3, f"Expected 3 ShipJump calc insertions in FHDGravityColossus, got {gc_hits}"
    dp._renumber_code_block(BPNode, gc_act, gc_out)

    # 5. FHDDarkContract: prevent XP dupe when unequipped before t_OnStep
    dc_art = dp._get_child(arts_root, "FHDDarkContract")
    dp._ensure_event_type(BPNode, dc_art, "t_OnItemDeEquip")
    dc_act = dp._get_child(dc_art, "OnActCode")
    dc_lines = dp._get_code_lines(dc_act)
    dc_out = []
    dc_fixed = False
    for ln in dc_lines:
        if ln.strip() == "if(!contract || !ranger || !ItemIsInUse(contract)) exit;":
            dc_out.append("if(!contract || !ranger) exit;")
            dc_out.append("if(ScriptItemActionType(t_OnItemDeEquip) || !ItemIsInUse(contract)) { CustomArtData(contract,1,0); CustomArtData(contract,2,0); CustomArtData(contract,3,0); exit; }")
            dc_fixed = True
        else:
            dc_out.append(ln)
    assert dc_fixed, "FHDDarkContract guard line not found"
    dp._renumber_code_block(BPNode, dc_act, dc_out)

    # 6. FHDArmorConverter: add t_OnPlayerChangeHull to OnActCodeTypes
    ac_art = dp._get_child(arts_root, "FHDArmorConverter")
    dp._ensure_event_type(BPNode, ac_art, "t_OnPlayerChangeHull")
