#!/usr/bin/env python3
"""
FHD_SafeUninstall (Frame-Bound Standard, Slot 3 = FHD_Artifacts).
100% aligned with canonical FHD_SafeUninstall (FHD_MasterTools / FHD_Nanotech / FHD_LOTOStations):
- Embeds inside vanilla ML.CfgSettings.Panel[0].Panel[2..6] (after 2 empty placeholders)
  for 100% compatibility with 1024x768..4K and FHD_GameScale2 (100%..200%).
- Uses canonical 'btn' parameter in OnPressCode:
  ExecuteCodeFromString(GenerateCodeStringFromBlock('FHD_SafeUninstall.CodeV2.RunButton'),'btn',i);
- Uses canonical FHD_SU_PageState label for page state.
- Keeps every CodeV2.* block compact (<= 24 lines) so it NEVER overhangs any other FHD mod's
  CodeV2.* sorted block when mods merge in any load order.
- Registers Slot 3 with canonical parameter Code=FHD_SafeUninstall.Mods.3.Run + block Run ^{...},
  while CodeV2.RunButton supports BOTH Code=<BlockPath> and BlockExist(Code) fallback.
"""

from typing import List


FHD_ARTIFACT_NAMES = (
    "FHDAllScan",
    "FHDArmorConverter",
    "FHDArtefactov",
    "FHDComputer",
    "FHDCreator",
    "FHDDarkContract",
    "FHDDiplomaticMask",
    "FHDEMPParasite",
    "FHDGravityColossus",
    "FHDHyperCache",
    "FHDKamikaze",
    "FHDMicroExtractor",
    "FHDOverloadReactor",
    "FHDPirateContract",
    "FHDRocketMirror",
    "FHDSmartMagnet",
    "FHDSpacePredator",
    "FHDTimeStone",
    "FHDTradeOracle",
    "FHDUltraShield",
)

FHD_CUSTOM_INFOS = (
    "FHDAF_Manager0813",
    "FHDAF_Overflow0816",
    "FHDART_ALLSCAN_UI",
    "FHDART_DM_ACTIVE_V1",
    "FHDART_DM_TRUCE_HOOK_V1",
    "FHDART_EMP_COUNT_V1",
    "FHDART_EMP_LOCK_A_V1",
    "FHDART_EMP_LOCK_B_V1",
    "FHDART_GIFT_FHDAllScan_V1",
    "FHDART_GIFT_FHDArmorConverter_V1",
    "FHDART_GIFT_FHDCreator_V1",
    "FHDART_GIFT_FHDDarkContract_V1",
    "FHDART_GIFT_FHDDiplomaticMask_V1",
    "FHDART_GIFT_FHDEMPParasite_V1",
    "FHDART_GIFT_FHDGravityColossus_V1",
    "FHDART_GIFT_FHDHyperCache_V1",
    "FHDART_GIFT_FHDKamikaze_V1",
    "FHDART_GIFT_FHDMicroExtractor_V1",
    "FHDART_GIFT_FHDOverloadReactor_V1",
    "FHDART_GIFT_FHDPirateContract_V1",
    "FHDART_GIFT_FHDRocketMirror_V1",
    "FHDART_GIFT_FHDSmartMagnet_V1",
    "FHDART_GIFT_FHDSpacePredator_V1",
    "FHDART_GIFT_FHDTimeStone_V1",
    "FHDART_GIFT_FHDTradeOracle_V1",
    "FHDART_GIFT_FHDUltraShield_V1",
    "FHDART_RM_DELAY_STEP_V1",
    "FHDART_RM_SHOT_HOOK_V1",
    "FHDART_RM_SLOT_V2_1",
    "FHDART_RM_SLOT_V2_2",
    "FHDART_RM_SLOT_V2_3",
    "FHDART_RM_SLOT_V2_4",
    "FHDART_RM_SLOT_V2_5",
    "FHDART_RM_SLOT_V2_6",
    "FHDART_RM_SLOT_V2_7",
    "FHDART_RM_SLOT_V2_8",
    "FHDART_RM_SLOT_V2_9",
    "FHDART_RM_SLOT_V2_10",
    "FHDART_RM_SLOT_V2_11",
    "FHDART_RM_SLOT_V2_12",
    "FHDART_RM_SLOT_V2_13",
    "FHDART_RM_SLOT_V2_14",
    "FHDART_RM_SLOT_V2_15",
    "FHDART_RM_SLOT_V2_16",
    "FHDAS_Service125",
    "FHDDM_Charm086",
    "FHDKM_Scan084",
    "FHDKM_Slots084",
    "FHDME_Manager0825",
    "FHDME_Slot0825_1",
    "FHDME_Slot0825_2",
    "FHDME_Slot0825_3",
    "FHDME_Slot0825_4",
    "FHDME_Slot0825_5",
    "FHDME_Slot0825_6",
    "FHDME_Slot0825_7",
    "FHDME_Slot0825_8",
    "FHDME_Slot0825_9",
    "FHDME_Slot0825_10",
    "FHDME_Slot0825_11",
    "FHDME_Slot0825_12",
    "FHDOR_Droid084",
    "FHDOR_Manager083",
    "FHDOR_Manager086",
    "FHDOR_Weapon083_1",
    "FHDOR_Weapon083_2",
    "FHDOR_Weapon083_3",
    "FHDOR_Weapon083_4",
    "FHDOR_Weapon083_5",
    "FHDUS_Generator085",
    "FHDUS_Manager085",
)


def _fmt_code_lines(lines: List[str], indent: str) -> str:
    return "\n".join(f"{indent}{i:04d}={ln}" for i, ln in enumerate(lines))


def build_ml_cfgsettings_block() -> str:
    """Build canonical ML.CfgSettings block with 2 empty placeholders + Panel[2..6]."""
    rows = []
    for i in range(1, 26):
        ly = 56 + (i - 1) * 35
        by = 52 + (i - 1) * 35
        rows.append(
            f"                    Label ~{{\n"
            f"                        Active=False\n"
            f"                        Color=255,255,255\n"
            f"                        Font=Font.2Small\n"
            f"                        Name=FHD_SU_ModLbl{i}\n"
            f"                        Pos=18,{ly},-2\n"
            f"                        Size=224,20\n"
            f"                        Text=\n"
            f"                    }}\n"
            f"                    GraphButton ~{{\n"
            f"                        Active=False\n"
            f"                        Caption=FHD_SafeUninstall.UI.BtnCaption\n"
            f"                        ColorA=255,255,255\n"
            f"                        ColorD=255,255,255\n"
            f"                        ColorN=210,235,255\n"
            f"                        Font=Font.2Ranger\n"
            f"                        ImageA=GI,Bm.FormOptions2.2PageA\n"
            f"                        ImageD=GI,Bm.FormOptions2.2PageD\n"
            f"                        ImageN=GI,Bm.FormOptions2.2PageN\n"
            f"                        Name=FHD_SU_Mod{i}\n"
            f"                        OnPressCode ^{{\n"
            f"                            0000=ExecuteCodeFromString(GenerateCodeStringFromBlock('FHD_SafeUninstall.CodeV2.RunButton'),'btn',{i});\n"
            f"                        }}\n"
            f"                        Pos=252,{by},-2\n"
            f"                        Size=124,25\n"
            f"                    }}"
        )
    rows_txt = "\n".join(rows)

    prev_code = _fmt_code_lines(
        [
            "int fsu_p=0;str fsu_ps=InterfaceText('CfgSettings','FHD_SU_PageState');if(fsu_ps!='') fsu_p=0+fsu_ps;",
            "if(fsu_p>0) fsu_p=fsu_p-1;InterfaceText('CfgSettings','FHD_SU_PageState',''+fsu_p);",
            "ExecuteCodeFromString(GenerateCodeStringFromBlock('FHD_SafeUninstall.CodeV2.RenderPage'));",
        ],
        "                            ",
    )
    next_code = _fmt_code_lines(
        [
            "int fsu_p=0;str fsu_ps=InterfaceText('CfgSettings','FHD_SU_PageState');if(fsu_ps!='') fsu_p=0+fsu_ps;",
            "fsu_p=fsu_p+1;InterfaceText('CfgSettings','FHD_SU_PageState',''+fsu_p);",
            "ExecuteCodeFromString(GenerateCodeStringFromBlock('FHD_SafeUninstall.CodeV2.RenderPage'));",
        ],
        "                            ",
    )

    return (
        "    CfgSettings ~{\n"
        "        OnEnterCode ^{\n"
        "            0000=ExecuteCodeFromString(GenerateCodeStringFromBlock('FHD_SafeUninstall.CodeV2.PositionTab'));\n"
        "        }\n"
        "        Panel ~{\n"
        "            Panel ~{\n"
        "                Panel ~{\n"
        "                }\n"
        "                Panel ~{\n"
        "                }\n"
        "                Panel ~{\n"
        "                    Active=False\n"
        "                    MouseBlocking=False\n"
        "                    Name=FHD_SU_Panel\n"
        "                    Pos=237,107,-15\n"
        "                    Size=430,1200\n"
        "                    Label ~{\n"
        "                        Color=255,220,120\n"
        "                        Font=Font.2Ranger\n"
        "                        Name=FHD_SU_Title\n"
        "                        Pos=18,6,-2\n"
        "                        Size=390,22\n"
        "                        Text=FHD_SafeUninstall.UI.Title\n"
        "                    }\n"
        "                    Label ~{\n"
        "                        Color=190,215,235\n"
        "                        Font=Font.2Small\n"
        "                        Name=FHD_SU_Hint\n"
        "                        Pos=18,28,-2\n"
        "                        Size=390,20\n"
        "                        Text=FHD_SafeUninstall.UI.ReadyHint\n"
        "                    }\n"
        "                    Label ~{\n"
        "                        Active=False\n"
        "                        Color=255,255,255\n"
        "                        Font=Font.2Small\n"
        "                        Name=FHD_SU_PageState\n"
        "                        Pos=0,0,-1\n"
        "                        Size=1,1\n"
        "                        Text=0\n"
        "                    }\n"
        f"{rows_txt}\n"
        "                }\n"
        "                Panel ~{\n"
        "                    Active=True\n"
        "                    MouseBlocking=False\n"
        "                    Name=FHD_SU_TabBar\n"
        "                    Pos=69,581,-12\n"
        "                    PosAutoCorrection=True\n"
        "                    PosAutoCorrectionXCoef=0.0\n"
        "                    PosAutoCorrectionYCoef=1.0\n"
        "                    Size=124,25\n"
        "                    GraphButton ~{\n"
        "                        Caption=FHD_SafeUninstall.UI.TabCaption\n"
        "                        ColorA=255,255,255\n"
        "                        ColorD=255,255,255\n"
        "                        ColorN=210,235,255\n"
        "                        Font=Font.2Ranger\n"
        "                        ImageA=GI,Bm.FormOptions2.2PageA\n"
        "                        ImageD=GI,Bm.FormOptions2.2PageD\n"
        "                        ImageN=GI,Bm.FormOptions2.2PageN\n"
        "                        Name=FHD_SU_Tab\n"
        "                        OnPressCode ^{\n"
        "                            0000=ExecuteCodeFromString(GenerateCodeStringFromBlock('FHD_SafeUninstall.CodeV2.OpenPanel'));\n"
        "                        }\n"
        "                        Pos=0,0,-1\n"
        "                        Size=124,25\n"
        "                    }\n"
        "                    Image ~{\n"
        "                        Active=False\n"
        "                        Image=GI,Bm.FormOptions2.2PageD\n"
        "                        Name=FHD_SU_TabActive\n"
        "                        Pos=0,0,-2\n"
        "                        Size=124,25\n"
        "                    }\n"
        "                    Label ~{\n"
        "                        Active=False\n"
        "                        Align=Center\n"
        "                        Color=255,255,255\n"
        "                        Font=Font.2Ranger\n"
        "                        Name=FHD_SU_TabActiveLbl\n"
        "                        Pos=0,3,-3\n"
        "                        Size=124,20\n"
        "                        Text=FHD_SafeUninstall.UI.TabCaption\n"
        "                    }\n"
        "                }\n"
        "                Panel ~{\n"
        "                    Active=False\n"
        "                    MouseBlocking=False\n"
        "                    Name=FHD_SU_Footer\n"
        "                    Pos=237,519,-15\n"
        "                    PosAutoCorrection=True\n"
        "                    PosAutoCorrectionXCoef=0.0\n"
        "                    PosAutoCorrectionYCoef=1.0\n"
        "                    Size=430,100\n"
        "                    GraphButton ~{\n"
        "                        Active=False\n"
        "                        Caption=FHD_SafeUninstall.UI.PrevBtn\n"
        "                        ColorA=255,255,255\n"
        "                        ColorD=255,255,255\n"
        "                        ColorN=210,235,255\n"
        "                        Font=Font.2Ranger\n"
        "                        ImageA=GI,Bm.FormOptions2.2PageA\n"
        "                        ImageD=GI,Bm.FormOptions2.2PageD\n"
        "                        ImageN=GI,Bm.FormOptions2.2PageN\n"
        "                        Name=FHD_SU_Prev\n"
        "                        OnPressCode ^{\n"
        f"{prev_code}\n"
        "                        }\n"
        "                        Pos=18,0,-2\n"
        "                        Size=46,25\n"
        "                    }\n"
        "                    GraphButton ~{\n"
        "                        Active=False\n"
        "                        Caption=FHD_SafeUninstall.UI.NextBtn\n"
        "                        ColorA=255,255,255\n"
        "                        ColorD=255,255,255\n"
        "                        ColorN=210,235,255\n"
        "                        Font=Font.2Ranger\n"
        "                        ImageA=GI,Bm.FormOptions2.2PageA\n"
        "                        ImageD=GI,Bm.FormOptions2.2PageD\n"
        "                        ImageN=GI,Bm.FormOptions2.2PageN\n"
        "                        Name=FHD_SU_Next\n"
        "                        OnPressCode ^{\n"
        f"{next_code}\n"
        "                        }\n"
        "                        Pos=70,0,-2\n"
        "                        Size=46,25\n"
        "                    }\n"
        "                    Label ~{\n"
        "                        Color=170,255,170\n"
        "                        Font=Font.2Small\n"
        "                        Name=FHD_SU_Status\n"
        "                        Pos=18,32,-2\n"
        "                        Size=360,68\n"
        "                        Text=\n"
        "                    }\n"
        "                }\n"
        "                Panel ~{\n"
        "                    Active=False\n"
        "                    MouseBlocking=False\n"
        "                    MouseBlockingTest=True\n"
        "                    Name=FHD_SU_CloseLeft\n"
        "                    OnMouseEnterCode ^{\n"
        "                        0000=ExecuteCodeFromString(GenerateCodeStringFromBlock('FHD_SafeUninstall.CodeV2.ClosePanel'));\n"
        "                    }\n"
        "                    Pos=69,157,-4\n"
        "                    Size=124,270\n"
        "                }\n"
        "                Panel ~{\n"
        "                    Active=False\n"
        "                    MouseBlocking=False\n"
        "                    MouseBlockingTest=True\n"
        "                    Name=FHD_SU_CloseTop\n"
        "                    OnMouseEnterCode ^{\n"
        "                        0000=ExecuteCodeFromString(GenerateCodeStringFromBlock('FHD_SafeUninstall.CodeV2.ClosePanel'));\n"
        "                    }\n"
        "                    Pos=62,5,-4\n"
        "                    Size=620,76\n"
        "                }\n"
        "            }\n"
        "        }\n"
        "    }\n"
    )


def inject_ml_cfgsettings(main_txt: str) -> str:
    """Inject CfgSettings block inside ML { ... } in Main.txt."""
    cfg_blk = build_ml_cfgsettings_block()
    idx = main_txt.find("ML ^{")
    if idx < 0:
        idx = main_txt.find("ML {")
    assert idx >= 0, "ML block not found in Main.txt"
    brace_pos = main_txt.find("{", idx) + 1
    return main_txt[:brace_pos] + "\n" + cfg_blk + main_txt[brace_pos:]


def _build_artifacts_uninstall_code(lang: str) -> List[str]:
    """Complete, lossless SAV cleanup script for FHD_Artifacts (Slot 3).
    All local variables are declared ONCE at function scope (RScript forbids redeclaration
    in nested blocks/loops). All pointer checks are nested (RScript && does NOT short-circuit),
    planet shop/buried item queries are guarded by PlanetOwner,
    and ship shop queries are restricted strictly to stations/ruins."""
    is_ru = (lang == "rus")
    msg_no_save = (
        "Сначала загрузите сохранение, чтобы очистить FHD_Artifacts."
        if is_ru
        else "Load a save game first to clean FHD_Artifacts."
    )
    msg_confirm = (
        "Очистить сохранение от всех 20 артефактов, бонусов и данных FHD_Artifacts?"
        if is_ru
        else "Clean this save of all 20 FHD_Artifacts items, bonuses, and data?"
    )
    msg_done_fmt = (
        "FHD_Artifacts очищен (удалено предметов: '+fhdCnt+', инфо: '+fhdInf+'). Сохраните игру, выйдите в меню и отключите мод."
        if is_ru
        else "FHD_Artifacts cleaned (items removed: '+fhdCnt+', infos: '+fhdInf+'). Save the game, exit to menu, and disable the mod."
    )

    art_check_expr = " || ".join(f"fhdImg=='{n}'" for n in FHD_ARTIFACT_NAMES)

    lines = [
        # Single function-scope declaration block (exact Nanotech/MasterTools convention)
        "dword fhdP=Player();",
        f"if(!fhdP) {{ InterfaceText('CfgSettings','FHD_SU_Status','{msg_no_save}'); MessageBox('{msg_no_save}'); exit; }}",
        f"if(!MessageBoxYesNo('{msg_confirm}')) exit;",
        "int fhdCnt=0;int fhdInf=0;int fhdAi=0;int fhdPi=0;int fhdStI=0;int fhdSi=0;int fhdSc=0;int fhdI=0;",
        "int fhdPli=0;int fhdPlc=0;int fhdShI=0;int fhdBi=0;int fhdShi=0;int fhdShc=0;int fhdNa=0;int fhdNi=0;int fhdRsi=0;int fhdRsl=0;",
        "int fhdHId=0;int fhdHAdd=0;int fhdHMass=0;int fhdOldSz=0;int fhdGMode=0;int fhdGVal=0;int fhdGJmp=0;int fhdGOrig=0;",
        "int fhdAsMm=-1;int fhdTp=0;",
        "dword fhdA=0;dword fhdHull=0;dword fhdGHull=0;dword fhdRm=0;dword fhdIt=0;dword fhdStar=0;dword fhdPl=0;dword fhdSh=0;",
        "str fhdImg='';str fhdStp='';str fhdRtag='';str fhdDone='';",
        # 1. Revert direct CustomArtData bonuses on player artifacts before removing them
        "fhdAi=ShipArts(fhdP)-1;",
        "while(fhdAi>=0) {",
        "fhdA=ShipArts(fhdP,fhdAi);",
        "if(fhdA) {",
        "fhdImg=EquipmentImageName(fhdA);",
        "if(fhdImg=='FHDArmorConverter') {",
        "fhdHId=CustomArtData(fhdA,1);",
        "fhdHAdd=CustomArtData(fhdA,2);",
        "fhdHMass=CustomArtData(fhdA,3);",
        "if(fhdHId>0) {",
        "fhdHull=IdToItem(fhdHId);",
        "if(fhdHull) {",
        "if(fhdHAdd>0) {",
        "fhdOldSz=ItemSize(fhdHull)-fhdHAdd;",
        "if(fhdOldSz<100) fhdOldSz=100;",
        "ItemSize(fhdHull,fhdOldSz);",
        "if(HullHP(fhdHull)>fhdOldSz) HullHP(fhdHull,fhdOldSz);",
        "}",
        "}",
        "if(fhdHMass!=0) ShipSpecialBonuses(fhdP,28,ShipSpecialBonuses(fhdP,28)-fhdHMass);",
        "CustomArtData(fhdA,1,0);",
        "CustomArtData(fhdA,2,0);",
        "CustomArtData(fhdA,3,0);",
        "}",
        "}",
        "else if(fhdImg=='FHDGravityColossus') {",
        "fhdGMode=CustomArtData(fhdA,1);",
        "fhdGVal=CustomArtData(fhdA,2);",
        "fhdGJmp=CustomArtData(fhdA,3);",
        "if(fhdGMode>0) {",
        "fhdGHull=IdToItem(fhdGMode);",
        "if(fhdGHull) {",
        "fhdGOrig=ItemSize(fhdGHull)-1000;",
        "if(fhdGOrig<100) fhdGOrig=100;",
        "ItemSize(fhdGHull,fhdGOrig);",
        "if(HullHP(fhdGHull)>fhdGOrig) HullHP(fhdGHull,fhdGOrig);",
        "}",
        "if(fhdGVal!=0) ShipSpecialBonuses(fhdP,28,ShipSpecialBonuses(fhdP,28)-fhdGVal);",
        "}",
        "if(fhdGJmp!=0) ShipSpecialBonuses(fhdP,3,ShipSpecialBonuses(fhdP,3)-fhdGJmp);",
        "CustomArtData(fhdA,1,0);",
        "CustomArtData(fhdA,2,0);",
        "CustomArtData(fhdA,3,0);",
        "}",
        "else if(fhdImg=='FHDAllScan') {",
        "if(CustomArtData(fhdA,1)==1) { ShipSpecialBonuses(fhdP,4,ShipSpecialBonuses(fhdP,4)+1500); CustomArtData(fhdA,1,0); }",
        "if(CustomArtData(fhdA,2)==1) { ShipSpecialBonuses(fhdP,5,ShipSpecialBonuses(fhdP,5)-125); CustomArtData(fhdA,2,0); }",
        "}",
        "else if(fhdImg=='FHDCreator') {",
        "if(CustomArtData(fhdA,3)==1) { ShipSpecialBonuses(fhdP,8,ShipSpecialBonuses(fhdP,8)-5); CustomArtData(fhdA,3,0); }",
        "}",
        f"if({art_check_expr}) {{",
        "fhdRm=GetArtFromShip(fhdP,fhdA);",
        "if(fhdRm) { FreeItem(fhdRm); fhdCnt=fhdCnt+1; }",
        "}",
        "}",
        "fhdAi=fhdAi-1;",
        "}",
        # 2. Remove FHD* artifacts from player cargo + strip FHDAS999125 MM from any scanner
        "fhdAsMm=FindBonusByNameInCfg('FHDAS999125');",
        "fhdPi=ShipItems(fhdP)-1;",
        "while(fhdPi>=0) {",
        "fhdIt=ShipItems(fhdP,fhdPi);",
        "if(fhdIt) {",
        "fhdTp=ItemType(fhdIt);",
        "if(fhdTp==t_Scaner) {",
        "if(fhdAsMm>=0) {",
        "if(EqModule(fhdIt)==fhdAsMm) EqModule(fhdIt,-1);",
        "}",
        "}",
        "if(fhdTp==t_Artefact || fhdTp==t_Artefact2) {",
        "fhdImg=EquipmentImageName(fhdIt);",
        f"if({art_check_expr}) {{",
        "fhdRm=GetItemFromShip(fhdP,fhdIt);",
        "if(fhdRm) { FreeItem(fhdRm); fhdCnt=fhdCnt+1; }",
        "}",
        "}",
        "}",
        "fhdPi=fhdPi-1;",
        "}",
        # 3. Fire all 6 active managers so they cleanly revert slots, weapon dmg, shield, MM boost, charm
        "if(ShipFindCustomShipInfoByType(fhdP,'FHDAF_Manager0813')>=0) CreateActCodeEvent(t_OnNonStandartEqChange,'FHDAF_Manager0813',fhdP);",
        "if(ShipFindCustomShipInfoByType(fhdP,'FHDOR_Manager086')>=0) CreateActCodeEvent(t_OnNonStandartEqChange,'FHDOR_Manager086',fhdP);",
        "if(ShipFindCustomShipInfoByType(fhdP,'FHDUS_Manager085')>=0) CreateActCodeEvent(t_OnNonStandartEqChange,'FHDUS_Manager085',fhdP);",
        "if(ShipFindCustomShipInfoByType(fhdP,'FHDME_Manager0825')>=0) CreateActCodeEvent(t_OnNonStandartEqChange,'FHDME_Manager0825',fhdP);",
        "if(ShipFindCustomShipInfoByType(fhdP,'FHDAS_Service125')>=0) CreateActCodeEvent(t_OnNonStandartEqChange,'FHDAS_Service125',fhdP);",
        "if(ShipFindCustomShipInfoByType(fhdP,'FHDDM_Charm086')>=0) CreateActCodeEvent(t_OnNonStandartEqChange,'FHDDM_Charm086',fhdP);",
        # 4. Clean player global storage
        "fhdStI=StorageItems()-1;",
        "while(fhdStI>=0) {",
        "fhdIt=StorageItems(fhdStI);",
        "if(fhdIt) {",
        "fhdTp=ItemType(fhdIt);",
        "if(fhdTp==t_Artefact || fhdTp==t_Artefact2) {",
        "fhdImg=EquipmentImageName(fhdIt);",
        f"if({art_check_expr}) {{",
        "fhdRm=GetItemFromStorage(fhdStI);",
        "if(fhdRm) { FreeItem(fhdRm); fhdCnt=fhdCnt+1; }",
        "}",
        "}",
        "}",
        "fhdStI=fhdStI-1;",
        "}",
        # 5. Clean entire galaxy: stars (space items, ships, stations, planet shops, uninhabited planets)
        "fhdSi=0;",
        "fhdSc=GalaxyStars();",
        "while(fhdSi<fhdSc) {",
        "fhdStar=GalaxyStar(fhdSi);",
        "if(fhdStar) {",
        # 5a. Space items in star
        "fhdI=StarItems(fhdStar)-1;",
        "while(fhdI>=0) {",
        "fhdIt=StarItems(fhdStar,fhdI);",
        "if(fhdIt) {",
        "fhdTp=ItemType(fhdIt);",
        "if(fhdTp==t_Artefact || fhdTp==t_Artefact2) {",
        "fhdImg=EquipmentImageName(fhdIt);",
        f"if({art_check_expr}) {{",
        "fhdRm=GetItemFromStar(fhdStar,fhdIt);",
        "if(fhdRm) { FreeItem(fhdRm); fhdCnt=fhdCnt+1; }",
        "}",
        "}",
        "}",
        "fhdI=fhdI-1;",
        "}",
        # 5b. Planets: inhabited -> ShopItems; uninhabited -> PlanetItems
        "fhdPli=0;",
        "fhdPlc=StarPlanets(fhdStar);",
        "while(fhdPli<fhdPlc) {",
        "fhdPl=StarPlanets(fhdStar,fhdPli);",
        "if(fhdPl) {",
        "if(PlanetOwner(fhdPl)!=None) {",
        "fhdShI=ShopItems(fhdPl)-1;",
        "while(fhdShI>=0) {",
        "fhdIt=ShopItems(fhdPl,fhdShI);",
        "if(fhdIt) {",
        "fhdTp=ItemType(fhdIt);",
        "if(fhdTp==t_Artefact || fhdTp==t_Artefact2) {",
        "fhdImg=EquipmentImageName(fhdIt);",
        f"if({art_check_expr}) {{",
        "fhdRm=GetItemFromShop(fhdPl,fhdIt);",
        "if(fhdRm) { FreeItem(fhdRm); fhdCnt=fhdCnt+1; }",
        "}",
        "}",
        "}",
        "fhdShI=fhdShI-1;",
        "}",
        "}",
        "else {",
        "fhdBi=PlanetItems(fhdPl)-1;",
        "while(fhdBi>=0) {",
        "fhdIt=PlanetItems(fhdPl,fhdBi);",
        "if(fhdIt) {",
        "fhdTp=ItemType(fhdIt);",
        "if(fhdTp==t_Artefact || fhdTp==t_Artefact2) {",
        "fhdImg=EquipmentImageName(fhdIt);",
        f"if({art_check_expr}) {{",
        "fhdRm=GetItemFromPlanet(fhdPl,fhdBi);",
        "if(fhdRm) { FreeItem(fhdRm); fhdCnt=fhdCnt+1; }",
        "}",
        "}",
        "}",
        "fhdBi=fhdBi-1;",
        "}",
        "}",
        "}",
        "fhdPli=fhdPli+1;",
        "}",
        # 5c. All ships (and stations/ruins) in star: remove FHD* arts + station shop items + NPC CustomShipInfo
        "fhdShi=0;",
        "fhdShc=StarShips(fhdStar);",
        "while(fhdShi<fhdShc) {",
        "fhdSh=StarShips(fhdStar,fhdShi);",
        "if(fhdSh) {",
        "if(fhdSh!=fhdP) {",
        "fhdNa=ShipArts(fhdSh)-1;",
        "while(fhdNa>=0) {",
        "fhdIt=ShipArts(fhdSh,fhdNa);",
        "if(fhdIt) {",
        "fhdImg=EquipmentImageName(fhdIt);",
        f"if({art_check_expr}) {{",
        "fhdRm=GetArtFromShip(fhdSh,fhdIt);",
        "if(fhdRm) { FreeItem(fhdRm); fhdCnt=fhdCnt+1; }",
        "}",
        "}",
        "fhdNa=fhdNa-1;",
        "}",
        "fhdNi=ShipItems(fhdSh)-1;",
        "while(fhdNi>=0) {",
        "fhdIt=ShipItems(fhdSh,fhdNi);",
        "if(fhdIt) {",
        "fhdTp=ItemType(fhdIt);",
        "if(fhdTp==t_Artefact || fhdTp==t_Artefact2) {",
        "fhdImg=EquipmentImageName(fhdIt);",
        f"if({art_check_expr}) {{",
        "fhdRm=GetItemFromShip(fhdSh,fhdIt);",
        "if(fhdRm) { FreeItem(fhdRm); fhdCnt=fhdCnt+1; }",
        "}",
        "}",
        "}",
        "fhdNi=fhdNi-1;",
        "}",
        "fhdStp=ShipType(fhdSh);",
        "if(fhdStp=='RC' || fhdStp=='SB' || fhdStp=='WB' || fhdStp=='BK' || fhdStp=='CB' || fhdStp=='MC' || fhdStp=='PB') {",
        "fhdRsi=ShopItems(fhdSh)-1;",
        "while(fhdRsi>=0) {",
        "fhdIt=ShopItems(fhdSh,fhdRsi);",
        "if(fhdIt) {",
        "fhdTp=ItemType(fhdIt);",
        "if(fhdTp==t_Artefact || fhdTp==t_Artefact2) {",
        "fhdImg=EquipmentImageName(fhdIt);",
        f"if({art_check_expr}) {{",
        "fhdRm=GetItemFromShop(fhdSh,fhdIt);",
        "if(fhdRm) { FreeItem(fhdRm); fhdCnt=fhdCnt+1; }",
        "}",
        "}",
        "}",
        "fhdRsi=fhdRsi-1;",
        "}",
        "}",
        # Clean NPC transient CustomShipInfo from FHD_Artifacts
        "if(ShipFindCustomShipInfoByType(fhdSh,'FHDART_DM_TRUCE_HOOK_V1')>=0) { ShipDeleteCustomShipInfo(fhdSh,'FHDART_DM_TRUCE_HOOK_V1'); fhdInf=fhdInf+1; }",
        "if(ShipFindCustomShipInfoByType(fhdSh,'FHDART_EMP_COUNT_V1')>=0) { ShipDeleteCustomShipInfo(fhdSh,'FHDART_EMP_COUNT_V1'); fhdInf=fhdInf+1; }",
        "if(ShipFindCustomShipInfoByType(fhdSh,'FHDART_EMP_LOCK_A_V1')>=0) { ShipDeleteCustomShipInfo(fhdSh,'FHDART_EMP_LOCK_A_V1'); fhdInf=fhdInf+1; }",
        "if(ShipFindCustomShipInfoByType(fhdSh,'FHDART_EMP_LOCK_B_V1')>=0) { ShipDeleteCustomShipInfo(fhdSh,'FHDART_EMP_LOCK_B_V1'); fhdInf=fhdInf+1; }",
        "if(ShipFindCustomShipInfoByType(fhdSh,'FHDART_RM_DELAY_STEP_V1')>=0) { ShipDeleteCustomShipInfo(fhdSh,'FHDART_RM_DELAY_STEP_V1'); fhdInf=fhdInf+1; }",
        "if(ShipFindCustomShipInfoByType(fhdSh,'FHDART_RM_SHOT_HOOK_V1')>=0) { ShipDeleteCustomShipInfo(fhdSh,'FHDART_RM_SHOT_HOOK_V1'); fhdInf=fhdInf+1; }",
        "fhdRsl=1;",
        "while(fhdRsl<=16) {",
        "fhdRtag='FHDART_RM_SLOT_V2_'+fhdRsl;",
        "if(ShipFindCustomShipInfoByType(fhdSh,fhdRtag)>=0) { ShipDeleteCustomShipInfo(fhdSh,fhdRtag); fhdInf=fhdInf+1; }",
        "fhdRsl=fhdRsl+1;",
        "}",
        "}",
        "}",
        "fhdShi=fhdShi+1;",
        "}",
        "}",
        "fhdSi=fhdSi+1;",
        "}",
    ]

    # 6. Delete ALL 71 FHD_Artifacts CustomShipInfo from Player()
    for ci in FHD_CUSTOM_INFOS:
        lines.append(
            f"if(ShipFindCustomShipInfoByType(fhdP,'{ci}')>=0) {{ ShipDeleteCustomShipInfo(fhdP,'{ci}'); fhdInf=fhdInf+1; }}"
        )

    lines.extend([
        "ShipCalcParam(fhdP);",
        f"fhdDone='{msg_done_fmt}';",
        "InterfaceText('CfgSettings','FHD_SU_Status',fhdDone);",
        "MessageBox(fhdDone);",
    ])
    return lines


def build_lang_safe_uninstall_block(lang: str = "rus") -> str:
    """Build canonical FHD_SafeUninstall block (UI + compact CodeV2 srt=1 + Mods.3 = FHD_Artifacts).
    Every CodeV2.* block is kept compact (<= 22 lines) to prevent sorted-block overhang collisions
    with any other FHD mod (e.g. FHD_MasterTools, FHD_Nanotech, FHD_LOTOStations, FHD_SET)."""
    is_ru = (lang == "rus")
    ui = {
        "TabCaption": "FHD ОТКЛЮЧИТЬ" if is_ru else "FHD Uninstall",
        "Title": "Безопасное отключение модов FHD" if is_ru else "Safe Uninstall for FHD Mods",
        "ReadyHint": (
            "Нажмите «Отключить» напротив мода, затем сохраните игру и выключите мод в меню."
            if is_ru
            else "Click Uninstall next to a mod, then save your game and disable the mod in menu."
        ),
        "BtnCaption": "Отключить" if is_ru else "Uninstall",
        "BtnSuffix": "",
        "NeedSave": (
            "Сохраните игру и отключите мод в меню модов."
            if is_ru
            else "Save your game and disable the mod in Mods menu."
        ),
        "PrevBtn": "<",
        "NextBtn": ">",
    }

    pos_tab_lines = [
        "if(InterfaceState('CfgSettings','FHD_UninstallTabBar')>=0) InterfaceState('CfgSettings','FHD_UninstallTabBar',0);",
        "if(InterfaceState('CfgSettings','FHD_UninstallTab')>=0) InterfaceState('CfgSettings','FHD_UninstallTab',0);",
        "if(InterfaceState('CfgSettings','FHD_UninstallTabBarV2')>=0) InterfaceState('CfgSettings','FHD_UninstallTabBarV2',0);",
        "if(InterfaceState('CfgSettings','FHD_UninstallPanel')>=0) InterfaceState('CfgSettings','FHD_UninstallPanel',0);",
        "if(InterfaceState('CfgSettings','FHD_UninstallFooter')>=0) InterfaceState('CfgSettings','FHD_UninstallFooter',0);",
        "if(InterfaceState('CfgSettings','FHD_SU_Tab')>=0) InterfaceState('CfgSettings','FHD_SU_Tab',3);",
        "if(InterfaceState('CfgSettings','FHD_SU_TabActive')>=0) InterfaceState('CfgSettings','FHD_SU_TabActive',0);",
        "if(InterfaceState('CfgSettings','FHD_SU_TabActiveLbl')>=0) InterfaceState('CfgSettings','FHD_SU_TabActiveLbl',0);",
        "if(InterfaceState('CfgSettings','FHD_SU_Panel')>=0) InterfaceState('CfgSettings','FHD_SU_Panel',0);",
        "if(InterfaceState('CfgSettings','FHD_SU_Footer')>=0) InterfaceState('CfgSettings','FHD_SU_Footer',0);",
        "if(InterfaceState('CfgSettings','FHD_SU_CloseLeft')>=0) InterfaceState('CfgSettings','FHD_SU_CloseLeft',0);",
        "if(InterfaceState('CfgSettings','FHD_SU_CloseTop')>=0) InterfaceState('CfgSettings','FHD_SU_CloseTop',0);",
    ]

    close_lines = [
        "if(InterfaceState('CfgSettings','FHD_SU_Panel')>=0) InterfaceState('CfgSettings','FHD_SU_Panel',0);",
        "if(InterfaceState('CfgSettings','FHD_SU_Footer')>=0) InterfaceState('CfgSettings','FHD_SU_Footer',0);",
        "if(InterfaceState('CfgSettings','FHD_SU_CloseLeft')>=0) InterfaceState('CfgSettings','FHD_SU_CloseLeft',0);",
        "if(InterfaceState('CfgSettings','FHD_SU_CloseTop')>=0) InterfaceState('CfgSettings','FHD_SU_CloseTop',0);",
        "if(InterfaceState('CfgSettings','FHD_SU_TabActive')>=0) InterfaceState('CfgSettings','FHD_SU_TabActive',0);",
        "if(InterfaceState('CfgSettings','FHD_SU_TabActiveLbl')>=0) InterfaceState('CfgSettings','FHD_SU_TabActiveLbl',0);",
        "if(InterfaceState('CfgSettings','FHD_SU_Tab')>=0) InterfaceState('CfgSettings','FHD_SU_Tab',3);",
    ]

    open_lines = [
        "if(InterfaceState('CfgSettings','FHD_SU_PageState')>=0) InterfaceText('CfgSettings','FHD_SU_PageState','0');",
        "if(InterfaceState('CfgSettings','FHD_SU_Panel')>=0) InterfaceState('CfgSettings','FHD_SU_Panel',1);",
        "if(InterfaceState('CfgSettings','FHD_SU_Footer')>=0) InterfaceState('CfgSettings','FHD_SU_Footer',1);",
        "if(InterfaceState('CfgSettings','FHD_SU_CloseLeft')>=0) InterfaceState('CfgSettings','FHD_SU_CloseLeft',1);",
        "if(InterfaceState('CfgSettings','FHD_SU_CloseTop')>=0) InterfaceState('CfgSettings','FHD_SU_CloseTop',1);",
        "if(InterfaceState('CfgSettings','FHD_SU_Tab')>=0) InterfaceState('CfgSettings','FHD_SU_Tab',0);",
        "if(InterfaceState('CfgSettings','FHD_SU_TabActive')>=0) InterfaceState('CfgSettings','FHD_SU_TabActive',1);",
        "if(InterfaceState('CfgSettings','FHD_SU_TabActiveLbl')>=0) InterfaceState('CfgSettings','FHD_SU_TabActiveLbl',1);",
        "if(InterfaceState('CfgSettings','FHD_SU_Status')>=0) InterfaceText('CfgSettings','FHD_SU_Status','');",
        "ExecuteCodeFromString(GenerateCodeStringFromBlock('FHD_SafeUninstall.CodeV2.RenderPage'));",
    ]

    # Compact 20-line RenderPage (zero overhang risk against canonical 24+ line blocks)
    render_lines = [
        "int fsu_top_y=UICheckElement('CfgSettings','FHD_SU_Panel','PosY');",
        "int fsu_bot_y=UICheckElement('CfgSettings','FHD_SU_TabBar','PosY');",
        "int fsu_avail_h=(fsu_bot_y+25)-fsu_top_y;",
        "if(fsu_avail_h<380) fsu_avail_h=499;",
        "int fsu_per_page=((fsu_avail_h-102)-60)/35;",
        "if(fsu_per_page<6) fsu_per_page=6;if(fsu_per_page>25) fsu_per_page=25;",
        "int fsu_total=0;int fsu_s=0;str fsu_nm='';",
        "for(fsu_s=1;fsu_s<=100;fsu_s=fsu_s+1){fsu_nm=CT('FHD_SafeUninstall.Mods.'+fsu_s+'.Name');if(fsu_nm!='') fsu_total=fsu_total+1;}",
        "int fsu_page=0;str fsu_pstr=InterfaceText('CfgSettings','FHD_SU_PageState');if(fsu_pstr!='') fsu_page=0+fsu_pstr;",
        "int fsu_max_p=0;if(fsu_total>0) fsu_max_p=(fsu_total-1)/fsu_per_page;",
        "if(fsu_page<0) fsu_page=0;if(fsu_page>fsu_max_p) fsu_page=fsu_max_p;",
        "InterfaceText('CfgSettings','FHD_SU_PageState',''+fsu_page);",
        "int fsu_start=fsu_page*fsu_per_page;int fsu_end=fsu_start+fsu_per_page;",
        "int fsu_row=1;int fsu_seen=0;",
        "for(fsu_s=1;fsu_s<=100;fsu_s=fsu_s+1){fsu_nm=CT('FHD_SafeUninstall.Mods.'+fsu_s+'.Name');if(fsu_nm=='') continue;",
        "if(fsu_seen>=fsu_start && fsu_seen<fsu_end && fsu_row<=25){InterfaceText('CfgSettings','FHD_SU_ModLbl'+fsu_row,fsu_nm);InterfaceState('CfgSettings','FHD_SU_ModLbl'+fsu_row,1);InterfaceState('CfgSettings','FHD_SU_Mod'+fsu_row,3);fsu_row=fsu_row+1;}",
        "fsu_seen=fsu_seen+1;}",
        "while(fsu_row<=25){InterfaceState('CfgSettings','FHD_SU_ModLbl'+fsu_row,0);InterfaceState('CfgSettings','FHD_SU_Mod'+fsu_row,0);fsu_row=fsu_row+1;}",
        "if(fsu_page>0) InterfaceState('CfgSettings','FHD_SU_Prev',3); else InterfaceState('CfgSettings','FHD_SU_Prev',0);",
        "if(fsu_page<fsu_max_p) InterfaceState('CfgSettings','FHD_SU_Next',3); else InterfaceState('CfgSettings','FHD_SU_Next',0);",
    ]

    # Compact 18-line RunButton (<= 24 lines: zero overhang risk against FHD_MasterTools / FHD_Nanotech)
    run_lines = [
        "if(btn<1 || btn>25) exit;",
        "int fsu_top_y=UICheckElement('CfgSettings','FHD_SU_Panel','PosY');",
        "int fsu_bot_y=UICheckElement('CfgSettings','FHD_SU_TabBar','PosY');",
        "int fsu_avail_h=(fsu_bot_y+25)-fsu_top_y;",
        "if(fsu_avail_h<380) fsu_avail_h=499;",
        "int fsu_per_page=((fsu_avail_h-102)-60)/35;",
        "if(fsu_per_page<6) fsu_per_page=6;if(fsu_per_page>25) fsu_per_page=25;",
        "int fsu_page=0;str fsu_pstr=InterfaceText('CfgSettings','FHD_SU_PageState');if(fsu_pstr!='') fsu_page=0+fsu_pstr;",
        "int fsu_target=fsu_page*fsu_per_page+(btn-1);",
        "int fsu_seen=0;int fsu_s=0;str fsu_nm='';str fsu_code='';str fsu_path='';",
        "for(fsu_s=1;fsu_s<=100;fsu_s=fsu_s+1){",
        "fsu_nm=CT('FHD_SafeUninstall.Mods.'+fsu_s+'.Name');",
        "if(fsu_nm=='') continue;",
        "if(fsu_seen==fsu_target){",
        "fsu_path='FHD_SafeUninstall.Mods.'+fsu_s+'.Code';",
        "fsu_code=CT(fsu_path);",
        "if(fsu_code!=''){if(BlockExist(fsu_code)) ExecuteCodeFromString(GenerateCodeStringFromBlock(fsu_code)); else ExecuteCodeFromString(fsu_code);} else if(BlockExist(fsu_path)) ExecuteCodeFromString(GenerateCodeStringFromBlock(fsu_path));",
        "exit;}fsu_seen=fsu_seen+1;}",
    ]

    mod3_lines = _build_artifacts_uninstall_code(lang)

    return (
        "FHD_SafeUninstall ^{\n"
        "    UI ^{\n"
        f"        BtnCaption={ui['BtnCaption']}\n"
        f"        BtnSuffix={ui['BtnSuffix']}\n"
        f"        NeedSave={ui['NeedSave']}\n"
        f"        NextBtn={ui['NextBtn']}\n"
        f"        PrevBtn={ui['PrevBtn']}\n"
        f"        ReadyHint={ui['ReadyHint']}\n"
        f"        TabCaption={ui['TabCaption']}\n"
        f"        Title={ui['Title']}\n"
        "    }\n"
        "    CodeV2 ^{\n"
        "        ClosePanel ^{\n"
        f"{_fmt_code_lines(close_lines, '            ')}\n"
        "        }\n"
        "        OpenPanel ^{\n"
        f"{_fmt_code_lines(open_lines, '            ')}\n"
        "        }\n"
        "        PositionTab ^{\n"
        f"{_fmt_code_lines(pos_tab_lines, '            ')}\n"
        "        }\n"
        "        RenderPage ^{\n"
        f"{_fmt_code_lines(render_lines, '            ')}\n"
        "        }\n"
        "        RunButton ^{\n"
        f"{_fmt_code_lines(run_lines, '            ')}\n"
        "        }\n"
        "    }\n"
        "    Mods ^{\n"
        "        3 ^{\n"
        "            Code=FHD_SafeUninstall.Mods.3.Run\n"
        "            Name=FHD_Artifacts\n"
        "            Run ^{\n"
        f"{_fmt_code_lines(mod3_lines, '                ')}\n"
        "            }\n"
        "        }\n"
        "    }\n"
        "}\n"
    )
