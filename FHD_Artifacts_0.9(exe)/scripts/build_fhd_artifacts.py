#!/usr/bin/env python3
"""
FHD_Artifacts v0.8.25.0 — Hydrogen Build & Strict Verification Script.
Generates:
  1. artifacts/file_generation/ttl=63d/output/FHD_Artifacts_0.8.25.0(exe).zip
  2. artifacts/file_generation/ttl=63d/output/FHD_Artifacts_0.8.25.0_SOURCE.zip
"""
import hashlib
import os
import re
import shutil
import struct
import sys
import zipfile
import zlib

BASE_DIR = "/working_dir/c_e4957321d0435c5b"
ORIG_MOD_ROOT = os.path.join(BASE_DIR, "tmp_cmp/a2")
ORIG_MOD_DIR = os.path.join(ORIG_MOD_ROOT, "Mods/FHD_MODS/FHD_Artifacts")
DECODED_DIR = os.path.join(BASE_DIR, "tmp_cmp/decoded")
OUT_DIR = os.path.join(BASE_DIR, "artifacts/file_generation/ttl=63d/output")
WORK_DIR = os.path.join(BASE_DIR, "tmp_build/stage")

KEY_BLOCKPAR = 0xB1E8C689

sys.path.insert(0, os.path.join(BASE_DIR, "tmp_cmp/modkit/SRHD-XenoModKit-master"))
import srhd_modkit.rscript_api as rapi


# ---------------------------------------------------------------------------
# 1. BlockPar Text <-> Binary Compiler & Round-Trip Verifier
# ---------------------------------------------------------------------------
class BPNode:
    def __init__(self, name, is_block, sorted_flag=True, value=None, children=None):
        self.name = name
        self.is_block = is_block
        self.sorted_flag = sorted_flag
        self.value = value
        self.children = children if children is not None else []


def parse_blockpar_text(text: str) -> BPNode:
    lines = text.splitlines()
    root = BPNode("", is_block=True, sorted_flag=True)
    stack = [root]
    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]
        s = raw.strip()
        i += 1
        if not s:
            continue
        if s == "}":
            stack.pop()
            continue
        if s.endswith("^{") or s.endswith("~{"):
            sorted_flag = s.endswith("^{")
            name = s[:-2].strip()
            node = BPNode(name, is_block=True, sorted_flag=sorted_flag)
            stack[-1].children.append(node)
            stack.append(node)
            continue
        if "=" in s:
            k, v = s.split("=", 1)
            k = k.strip()
            if v == "<<<":
                ml = []
                while i < n and lines[i].strip() != ">>>":
                    ml.append(lines[i])
                    i += 1
                i += 1  # skip >>>
                v = "\r\n".join(ml)
            stack[-1].children.append(BPNode(k, is_block=False, value=v))
            continue
        raise ValueError(f"Unrecognized BlockPar line {i}: {raw!r}")
    if len(stack) != 1:
        raise ValueError(f"Unclosed BlockPar blocks: {[x.name for x in stack[1:]]}")
    return root


def encode_blockpar_binary(root: BPNode) -> bytes:
    buf = bytearray()

    def write_wstr(s: str):
        buf.extend(s.encode("utf-16le") + b"\x00\x00")

    def write_block(node: BPNode):
        buf.append(1 if node.sorted_flag else 0)
        children = list(node.children)
        if node.sorted_flag:
            # Exact case-sensitive UTF-16 sort required by SRHD BlockPar binary search (verified on original Main.dat/Lang.dat)
            children.sort(key=lambda c: c.name)
        buf.extend(struct.pack("<I", len(children)))
        # Compute (idx, unk) invariant for identical-name runs
        i = 0
        while i < len(children):
            j = i + 1
            while j < len(children) and children[j].name == children[i].name:
                j += 1
            run_len = j - i
            for k in range(run_len):
                ch = children[i + k]
                if node.sorted_flag:
                    idx = k
                    unk = run_len if k == 0 else 0
                    buf.extend(struct.pack("<II", idx, unk))
                if ch.is_block:
                    buf.append(2)
                    write_wstr(ch.name)
                    write_block(ch)
                else:
                    buf.append(1)
                    write_wstr(ch.name)
                    write_wstr(ch.value)
            i = j

    write_block(root)
    return bytes(buf)


def encrypt_dat_unsigned(raw_bp: bytes, key: int = KEY_BLOCKPAR, seed: int = 0x12345678) -> bytes:
    comp = zlib.compress(raw_bp, level=9)
    zl = b"ZL01" + struct.pack("<I", len(raw_bp)) + comp
    crc = zlib.crc32(zl) & 0xFFFFFFFF
    seed_enc = (seed ^ key) & 0xFFFFFFFF
    s = seed if seed < 0x80000000 else seed - 0x100000000
    enc = bytearray(zl)
    for i in range(len(enc)):
        q = int(s / 0x1F31D)
        r = s - q * 0x1F31D
        s = 0x41A7 * r - 0x0B14 * q
        if s <= 0:
            s += 0x7FFFFFFF
        enc[i] ^= ((s - 1) & 0xFF)
    return struct.pack("<II", crc, seed_enc) + bytes(enc)


def verify_dat_roundtrip(dat_bytes: bytes, key: int = KEY_BLOCKPAR) -> int:
    crc_exp, seed_enc = struct.unpack_from("<II", dat_bytes, 0)
    seed = (seed_enc ^ key) & 0xFFFFFFFF
    s = seed if seed < 0x80000000 else seed - 0x100000000
    dec = bytearray(dat_bytes[8:])
    for i in range(len(dec)):
        q = int(s / 0x1F31D)
        r = s - q * 0x1F31D
        s = 0x41A7 * r - 0x0B14 * q
        if s <= 0:
            s += 0x7FFFFFFF
        dec[i] ^= ((s - 1) & 0xFF)
    crc_act = zlib.crc32(dec) & 0xFFFFFFFF
    assert crc_act == crc_exp, f"CRC mismatch: {crc_act:#x} != {crc_exp:#x}"
    assert dec[:4] == b"ZL01", f"Bad ZL01 magic: {dec[:4]!r}"
    raw_len = struct.unpack_from("<I", dec, 4)[0]
    raw = zlib.decompress(bytes(dec[8:]))
    assert len(raw) == raw_len, f"Length mismatch: {len(raw)} != {raw_len}"

    # Full binary parse check
    pos = 0
    n = len(raw)

    def u8():
        nonlocal pos
        v = raw[pos]; pos += 1; return v

    def u32():
        nonlocal pos
        v = struct.unpack_from("<I", raw, pos)[0]; pos += 4; return v

    def wstr():
        nonlocal pos
        st = pos
        while pos + 2 <= n and raw[pos:pos+2] != b"\x00\x00":
            pos += 2
        s_out = raw[st:pos].decode("utf-16le")
        pos += 2
        return s_out

    def walk():
        srt = u8()
        cnt = u32()
        for _ in range(cnt):
            if srt:
                _idx = u32()
                _unk = u32()
            t = u8()
            _name = wstr()
            if t == 1:
                _val = wstr()
            elif t == 2:
                walk()
            else:
                raise ValueError(f"Bad type {t} at {pos}")

    walk()
    assert pos == n, f"Trailing bytes: {pos}/{n}"
    return len(raw)


# ---------------------------------------------------------------------------
# 2. Strict RScript Validator
# ---------------------------------------------------------------------------
def validate_rscript_text(text: str, label: str):
    known = {x.lower() for x in rapi.RSCRIPT_RUNTIME_CALLS}
    known.add("starmapcustomselectionmode")
    known.add("computerinit")
    keywords = {"if", "else", "while", "for", "exit", "break", "continue", "return", "int", "dword", "str", "float", "unknown", "newarray"}

    lines = text.splitlines()
    stack = []
    cur = None
    blocks = []
    for ln, line in enumerate(lines, 1):
        s = line.strip()
        if s.endswith("^{") or s.endswith("~{"):
            name = s[:-2].strip()
            stack.append(name)
            if name in ("OnActCode", "OnUseCode", "OnPressCode") or (len(stack) >= 3 and stack[0] == "BV" and stack[1] in ("OnLoad", "OnStart")):
                cur = (".".join(stack), ln, [])
        elif s == "}":
            if cur and cur[0] == ".".join(stack):
                blocks.append(cur)
                cur = None
            if stack:
                stack.pop()
        elif cur is not None and "=" in s:
            k, v = s.split("=", 1)
            cur[2].append((ln, k.strip(), v))

    errors = []
    for bname, start_ln, clines in blocks:
        dc = dp = 0
        in_str = False
        for ln, k, val in clines:
            for ch in val:
                if ch == "'":
                    in_str = not in_str
                elif not in_str:
                    if ch == "{": dc += 1
                    elif ch == "}":
                        dc -= 1
                        if dc < 0:
                            errors.append(f"{label}:{ln} ({bname}.{k}): unmatched '}}'")
                    elif ch == "(": dp += 1
                    elif ch == ")":
                        dp -= 1
                        if dp < 0:
                            errors.append(f"{label}:{ln} ({bname}.{k}): unmatched ')'")
            code_nostr = re.sub(r"'[^']*'", "''", val)
            for fm in re.finditer(r'\b([A-Za-z_][A-Za-z0-9_]*)\s*\(', code_nostr):
                fn = fm.group(1)
                if fn.lower() not in keywords and fn.lower() not in known:
                    errors.append(f"{label}:{ln} ({bname}.{k}): unknown RScript call '{fn}'")
            for vm in re.finditer(r'\b(?:int|dword|str|float|unknown)\s+([A-Za-z_][A-Za-z0-9_]*)\b', code_nostr):
                vn = vm.group(1)
                if re.fullmatch(r'[0-9a-fA-F]+[hH]', vn) or re.fullmatch(r'[01]+[bB]', vn):
                    errors.append(f"{label}:{ln} ({bname}.{k}): hex/bin literal var name '{vn}'")
        if in_str:
            errors.append(f"{label}:{start_ln} ({bname}): unclosed string")
        if dc != 0:
            errors.append(f"{label}:{start_ln} ({bname}): final brace depth={dc}")
        if dp != 0:
            errors.append(f"{label}:{start_ln} ({bname}): final paren depth={dp}")
    if errors:
        raise RuntimeError(f"RScript validation failed for {label}:\n  " + "\n  ".join(errors))
    print(f"  [OK] {label}: {len(blocks)} code blocks validated (0 errors)")


# ---------------------------------------------------------------------------
# 3. Helper to build numbered RScript lines
# ---------------------------------------------------------------------------
def num_block(lines_list, indent="                ", width=3):
    out = []
    for idx, line in enumerate(lines_list, 1):
        out.append(f"{indent}{idx:0{width}d}={line}")
    return "\n".join(out)


def replace_block(text: str, start_marker: str, end_marker: str, replacement: str) -> str:
    s_idx = text.find(start_marker)
    assert s_idx >= 0, f"Start marker not found: {start_marker!r}"
    e_idx = text.find(end_marker, s_idx + len(start_marker))
    assert e_idx >= 0, f"End marker not found: {end_marker!r}"
    return text[:s_idx] + replacement + text[e_idx:]


# ---------------------------------------------------------------------------
# 4. Patch Main.txt
# ---------------------------------------------------------------------------
def build_main_txt() -> str:
    txt = open(os.path.join(DECODED_DIR, "Main.txt"), encoding="utf-8").read()

    # Language-independent EquipmentImageName checks
    txt = txt.replace(
        "ItemName(a)=='Гиперпространственный тайник'",
        "EquipmentImageName(a)=='FHDHyperCache'",
    )
    txt = txt.replace(
        "ItemName(bootArt)=='Реактор перегрузки' || ItemName(bootArt)=='Камикадзе'",
        "EquipmentImageName(bootArt)=='FHDOverloadReactor' || EquipmentImageName(bootArt)=='FHDKamikaze'",
    )
    txt = txt.replace(
        "ItemName(candidate)=='Всесканер'",
        "EquipmentImageName(candidate)=='FHDAllScan'",
    )

    # Add FHD_MicroExtractor_INIT_0825 into OnLoad and OnStart (right before FHD_Computer_NATIVE_INIT_0811)
    me_init = (
        "        FHD_MicroExtractor_INIT_0825 ^{\n"
        "            001=dword meOwner=Player();\n"
        "            002=if(!meOwner) exit;\n"
        "            003=if(ShipFindCustomShipInfoByType(meOwner,'FHDME_Manager0825')<0) ShipAddCustomShipInfo(meOwner,'FHDME_Manager0825','NoShow');\n"
        "            004=int meInfo=ShipFindCustomShipInfoByType(meOwner,'FHDME_Manager0825');\n"
        "            005=ShipCustomShipInfoData(meOwner,meInfo,1,0);\n"
        "            006=CreateActCodeEvent(t_OnNonStandartEqChange,'FHDME_Manager0825',meOwner);\n"
        "        }\n"
    )
    txt = txt.replace(
        "        FHD_Computer_NATIVE_INIT_0811 ^{",
        me_init + "        FHD_Computer_NATIVE_INIT_0811 ^{",
    )

    # Add ML.GoodsShop right-click hooks for FHDTradeOracle (Tov0..Tov7 + Tov10..Tov17)
    # Verified in Rangers.exe + in-game GoodsShop screenshot:
    # RScript goods indices: 0=Food, 1=Medicine, 2=Technics, 3=Luxury, 4=Minerals, 5=Alcohol, 6=Arms, 7=Narcotics
    # Visual rows Tov0..Tov7 (top-to-bottom): Food(0), Medicine(1), Alcohol(5), Minerals(4), Luxury(3), Technics(2), Arms(6), Narcotics(7)
    UI_ROW_TO_GOOD = [0, 1, 5, 4, 3, 2, 6, 7]

    def _oracle_rclick_btn(good_idx: int, is_cargo: int) -> str:
        # Verified in Rangers.exe (TShip.ShopGoodsPurchasePrice / ShopGoodsSellPrice):
        # GoodsBuyPrice(planet, g)  = price player PAYS to BUY from planet
        # GoodsSellPrice(planet, g) = base price player RECEIVES when SELLING to planet
        # GoodsAdd(planet, g, 0)    = exact planet shop stock count
        base_expr = f"GoodsSellPrice(oCurP,{good_idx})" if is_cargo else f"GoodsBuyPrice(oCurP,{good_idx})"
        rclick_code = num_block([
            "dword oRanger=Player();",
            "if(!oRanger) exit;",
            "if(ArtefactTypeInUse(oRanger,'FHDTradeOracle')<=0) exit;",
            "dword oSys=ShipStar(oRanger);",
            "if(!oSys) exit;",
            "dword oCurP=GetShipPlanet(oRanger);",
            f"str oGood=CT('Artefacts.CustomArtefacts.FHDTradeOracle.GoodName{good_idx}');",
            "int oCount=StarPlanets(oSys);",
            "dword oBestP=0;",
            "int oBestSell=-1;",
            "dword oMinBuyP=0;",
            "int oMinBuy=999999999;",
            "int oMinQty=0;",
            "int oIdx=0;",
            "while(oIdx<oCount) {",
            "dword oPlan=StarPlanets(oSys,oIdx);",
            "if(oPlan) {",
            "int oOwn=PlanetOwner(oPlan);",
            "if(oOwn!=None && oOwn!=Kling && PlanetCustomFaction(oPlan)=='' && PlanetPopulation(oPlan)>0 && GetRelationPlanet(oPlan,oRanger)>=10) {",
            "if(oCurP && oPlan!=oCurP) {",
            f"int oPrice=GoodsSellPrice(oPlan,{good_idx});",
            "if(oPrice>oBestSell) { oBestSell=oPrice; oBestP=oPlan; }",
            "}",
            f"int oQty=GoodsAdd(oPlan,{good_idx},0);",
            "if(oQty>0) {",
            f"int oBp=GoodsBuyPrice(oPlan,{good_idx});",
            "if(oBp>0 && oBp<oMinBuy) { oMinBuy=oBp; oMinBuyP=oPlan; oMinQty=oQty; }",
            "}",
            "}",
            "}",
            "oIdx=oIdx+1;",
            "}",
            "if(oCurP && oBestP) {",
            f"int oBase={base_expr};",
            "int oDiff=oBestSell-oBase;",
            "if(oDiff>0) {",
            "str oPriceS=oBestSell;",
            "str oDiffS=oDiff;",
            "str oMsg=Format(CT('Artefacts.CustomArtefacts.FHDTradeOracle.ShopProfit'),'GOOD',oGood,'STAR',StarName(oSys),'PLANET',PlanetName(oBestP),'PRICE',oPriceS);",
            "oMsg=Format(oMsg,'DIFF',oDiffS);",
            "MessageBox(oMsg);",
            "exit;",
            "}",
            "}",
            "if(oMinBuyP) {",
            "dword oMaxSellP=0;",
            "int oMaxSell=-1;",
            "int oIdx2=0;",
            "while(oIdx2<oCount) {",
            "dword oPlan2=StarPlanets(oSys,oIdx2);",
            "if(oPlan2 && oPlan2!=oMinBuyP) {",
            "int oOwn2=PlanetOwner(oPlan2);",
            "if(oOwn2!=None && oOwn2!=Kling && PlanetCustomFaction(oPlan2)=='' && PlanetPopulation(oPlan2)>0 && GetRelationPlanet(oPlan2,oRanger)>=10) {",
            f"int oSp2=GoodsSellPrice(oPlan2,{good_idx});",
            "if(oSp2>oMaxSell) { oMaxSell=oSp2; oMaxSellP=oPlan2; }",
            "}",
            "}",
            "oIdx2=oIdx2+1;",
            "}",
            "if(oMaxSellP && oMaxSell>oMinBuy) {",
            "int oDiff2=oMaxSell-oMinBuy;",
            "str oBuyS=oMinBuy;",
            "str oSellS=oMaxSell;",
            "str oDiff2S=oDiff2;",
            "str oQtyS=oMinQty;",
            "str oKey='Artefacts.CustomArtefacts.FHDTradeOracle.ShopRecommend';",
            "if(!oCurP) oKey='Artefacts.CustomArtefacts.FHDTradeOracle.ShopRecommendStation';",
            "str oMsg2=Format(CT(oKey),'GOOD',oGood,'STAR',StarName(oSys),'FROM',PlanetName(oMinBuyP),'QTY',oQtyS);",
            "oMsg2=Format(oMsg2,'BUY',oBuyS,'TO',PlanetName(oMaxSellP),'SELL',oSellS,'DIFF',oDiff2S);",
            "MessageBox(oMsg2);",
            "exit;",
            "}",
            "}",
            "MessageBox(Format(CT('Artefacts.CustomArtefacts.FHDTradeOracle.ShopNoProfit'),'GOOD',oGood,'STAR',StarName(oSys)));",
        ], indent="                        ")
        return (
            "                GraphButton ^{\n"
            "                    OnMouseRightClick ^{\n"
            + rclick_code + "\n"
            "                    }\n"
            "                }\n"
        )

    gb_blocks = (
        "".join(_oracle_rclick_btn(g, 0) for g in UI_ROW_TO_GOOD)
        + "".join(_oracle_rclick_btn(g, 1) for g in UI_ROW_TO_GOOD)
    )
    goods_shop_ml = (
        "    GoodsShop ^{\n"
        "        Panel ^{\n"
        "            Panel ^{\n            }\n"
        "            Panel ^{\n            }\n"
        "            Panel ^{\n            }\n"
        "            Panel ^{\n            }\n"
        "            Panel ^{\n"
        + gb_blocks
        + "            }\n"
        "        }\n"
        "    }\n"
    )
    assert "ML ^{\n    StarMap ^{" in txt, "ML.StarMap anchor not found in Main.txt!"
    txt = txt.replace("ML ^{\n    StarMap ^{", "ML ^{\n" + goods_shop_ml + "    StarMap ^{", 1)
    return txt

# ---------------------------------------------------------------------------
# 5. Patch Lang_Rus.txt
# ---------------------------------------------------------------------------
def build_lang_rus_txt() -> str:
    txt = open(os.path.join(DECODED_DIR, "Lang_Rus.txt"), encoding="utf-8").read()

    # --- 1) FHDArtefactov: Rename Артефактор -> Артефакторий & fix typo ньюанс -> нюанс ---
    txt = txt.replace("Name=Артефактор\n", "Name=Артефакторий\n")
    txt = txt.replace("Name=Артефактор — штраф за лишние ячейки\n", "Name=Артефакторий — штраф за лишние ячейки\n")
    txt = txt.replace("Артефактор — выберите режим", "Артефакторий — выберите режим")
    txt = txt.replace("Артефактор: для этого режима", "Артефакторий: для этого режима")
    txt = txt.replace("Артефактор: сначала установите", "Артефакторий: сначала установите")
    txt = txt.replace("Но есть ньюанс !", "Но есть нюанс!")

    # --- 2) FHDCreator: Fix +5% shield bonus leak on DeEquip / Destroy ---
    old_creator = (
        "                016=int active=ItemIsInUse(art);\n"
        "                017=int applied=CustomArtData(art,3);"
    )
    new_creator = (
        "                016=int active=ItemIsInUse(art);\n"
        "                017=if(ScriptItemActionType(t_OnItemDeEquip) || ScriptItemActionType(t_OnItemDestroy)) active=0;\n"
        "                018=int applied=CustomArtData(art,3);"
    )
    assert old_creator in txt, "FHDCreator target not found"
    # Renumber FHDCreator.OnActCode cleanly
    creator_act = num_block([
        "dword ownerCheckArt=CurItem();",
        "dword ownerCheckPlayer=Player();",
        "if(!ownerCheckArt || !ownerCheckPlayer) exit;",
        "if(ScriptItemActShip() && ScriptItemActShip()!=ownerCheckPlayer) exit;",
        "int ownerCheckFound=0;",
        "int ownerCheckIndex=0;",
        "while(ownerCheckIndex<ShipArts(ownerCheckPlayer)) {",
        "if(ShipArts(ownerCheckPlayer,ownerCheckIndex)==ownerCheckArt) ownerCheckFound=1;",
        "ownerCheckIndex=ownerCheckIndex+1;",
        "}",
        "if(!ownerCheckFound) exit;",
        "dword art=CurItem();",
        "dword player=Player();",
        "if(!art || !player) exit;",
        "int active=ItemIsInUse(art);",
        "if(ScriptItemActionType(t_OnItemDeEquip) || ScriptItemActionType(t_OnItemDestroy)) active=0;",
        "int applied=CustomArtData(art,3);",
        "if(active && applied==0) {",
        "int old=ShipSpecialBonuses(player,8);",
        "ShipSpecialBonuses(player,8,old+5);",
        "CustomArtData(art,3,1);",
        "ShipCalcParam(player);",
        "}",
        "if(!active && applied==1) {",
        "int current=ShipSpecialBonuses(player,8);",
        "ShipSpecialBonuses(player,8,current-5);",
        "CustomArtData(art,3,0);",
        "ShipCalcParam(player);",
        "}",
    ])
    txt = replace_block(
        txt,
        "        FHDCreator ^{\n            CanBeABDrop=1\n            CanBeReward=1\n            CanBeTreasure=1\n            Cost=150000\n            Name=Создатель\n            NoWear=1\n            OnActCode ^{\n",
        "\n            }\n            OnActCodeTypes=t_OnItemEquip,t_OnItemDeEquip,t_OnStep,t_OnReEnteringForm,t_OnItemDestroy",
        "        FHDCreator ^{\n            CanBeABDrop=1\n            CanBeReward=1\n            CanBeTreasure=1\n            Cost=150000\n            Name=Создатель\n            NoWear=1\n            OnActCode ^{\n" + creator_act,
    )

    # --- 3) FHDDiplomaticMask: Add t_OnItemDestroy check ---
    old_dm = "                021=if(kind==1 || kind==2 || kind==45) cancel=1;"
    new_dm = "                021=if(kind==1 || kind==2 || kind==45 || ScriptItemActionType(t_OnItemDestroy)) cancel=1;"
    assert old_dm in txt, "FHDDiplomaticMask target not found"
    txt = txt.replace(old_dm, new_dm, 1)

    # --- 4) FHDGravityColossus: +1000 cargo ONLY (via negative artifact ItemSize), zero hull HP change, safe migration ---
    gc_act = num_block([
        "dword artifact=CurItem();",
        "dword ranger=Player();",
        "if(!artifact || !ranger) exit;",
        "if(ScriptItemActShip() && ScriptItemActShip()!=ranger) exit;",
        "int owned=0;",
        "int idx=0;",
        "while(idx<ShipArts(ranger)) {",
        "if(ShipArts(ranger,idx)==artifact) owned=1;",
        "idx=idx+1;",
        "}",
        "if(!owned) exit;",
        "int enabled=ItemIsInUse(artifact);",
        "if(ScriptItemActionType(t_OnItemDeEquip) || ScriptItemActionType(t_OnItemDestroy)) enabled=0;",
        "int stateMode=CustomArtData(artifact,1);",
        "int savedVal=CustomArtData(artifact,2);",
        "int savedJumpBonus=CustomArtData(artifact,3);",
        "int recalculated=0;",
        "if(stateMode>0) {",
        "dword oldHull=IdToItem(stateMode);",
        "if(oldHull && ItemType(oldHull)==t_Hull) {",
        "int oldMax=ItemSize(oldHull);",
        "int restoredMax=oldMax-1000;",
        "if(restoredMax<1) restoredMax=1;",
        "int oldHp=HullHP(oldHull);",
        "ItemSize(oldHull,restoredMax);",
        "if(oldHp>restoredMax) HullHP(oldHull,restoredMax);",
        "}",
        "if(savedVal!=0) ShipSpecialBonuses(ranger,28,ShipSpecialBonuses(ranger,28)-savedVal);",
        "if(savedJumpBonus!=0) ShipSpecialBonuses(ranger,3,ShipSpecialBonuses(ranger,3)-savedJumpBonus);",
        "CustomArtData(artifact,1,0);",
        "CustomArtData(artifact,2,0);",
        "CustomArtData(artifact,3,0);",
        "stateMode=0;",
        "savedVal=0;",
        "savedJumpBonus=0;",
        "recalculated=1;",
        "}",
        "if(!enabled && stateMode==-1000) {",
        "int origSize=savedVal;",
        "if(origSize<=0) origSize=8;",
        "ItemSize(artifact,origSize);",
        "if(savedJumpBonus!=0) ShipSpecialBonuses(ranger,3,ShipSpecialBonuses(ranger,3)-savedJumpBonus);",
        "CustomArtData(artifact,1,0);",
        "CustomArtData(artifact,2,0);",
        "CustomArtData(artifact,3,0);",
        "recalculated=1;",
        "}",
        "if(enabled && stateMode==0) {",
        "int baseSize=ItemSize(artifact);",
        "if(baseSize<=0) baseSize=8;",
        "ItemSize(artifact,-1000);",
        "CustomArtData(artifact,1,-1000);",
        "CustomArtData(artifact,2,baseSize);",
        "recalculated=1;",
        "}",
        "if(enabled && stateMode==-1000 && ItemSize(artifact)!=-1000) {",
        "ItemSize(artifact,-1000);",
        "recalculated=1;",
        "}",
        "if(enabled) {",
        "if(recalculated) ShipCalcParam(ranger);",
        "int currentJumpBonus=CustomArtData(artifact,3);",
        "int currentJumpRange=ShipJump(ranger);",
        "if(currentJumpRange>15 || (currentJumpBonus!=0 && currentJumpRange<15)) {",
        "if(currentJumpBonus!=0) ShipSpecialBonuses(ranger,3,ShipSpecialBonuses(ranger,3)-currentJumpBonus);",
        "int unmodifiedJump=ShipJump(ranger);",
        "int freshJumpBonus=0;",
        "if(unmodifiedJump>15) {",
        "freshJumpBonus=15-unmodifiedJump;",
        "ShipSpecialBonuses(ranger,3,ShipSpecialBonuses(ranger,3)+freshJumpBonus);",
        "int boundedJump=ShipJump(ranger);",
        "int iter=0;",
        "while(boundedJump>15 && iter<50) {",
        "ShipSpecialBonuses(ranger,3,ShipSpecialBonuses(ranger,3)-1);",
        "freshJumpBonus=freshJumpBonus-1;",
        "boundedJump=ShipJump(ranger);",
        "iter=iter+1;",
        "}",
        "}",
        "CustomArtData(artifact,3,freshJumpBonus);",
        "recalculated=1;",
        "}",
        "}",
        "if(recalculated) ShipCalcParam(ranger);",
    ])
    txt = replace_block(
        txt,
        "        FHDGravityColossus ^{\n            CanBeABDrop=1\n            CanBeReward=1\n            CanBeTreasure=1\n            Cost=70000\n            Name=Гравитационный колосс\n            NoWear=1\n            OnActCode ^{\n",
        "\n            }\n            OnActCodeTypes=t_OnItemEquip,t_OnItemDeEquip,t_OnStep,t_OnReEnteringForm,t_OnItemDestroy",
        "        FHDGravityColossus ^{\n            CanBeABDrop=1\n            CanBeReward=1\n            CanBeTreasure=1\n            Cost=70000\n            Name=Гравитационный колосс\n            NoWear=1\n            OnActCode ^{\n" + gc_act,
    )
    txt = txt.replace(
        "Text=Компенсирует массу груза локальными гравитационными полями и увеличивает вместимость трюма на 1000 тонн без снижения скорости. Максимальная дальность прыжка ограничивается 15 парсеками.",
        "Text=Компенсирует массу груза локальными гравитационными полями и увеличивает вместимость трюма на 1000 тонн, не изменяя прочность корпуса и не снижая скорость. Максимальная дальность прыжка ограничивается 15 парсеками.",
    )

    # --- 5) FHDHyperCache: Initialize configuredArts=newarray(1) ---
    old_hc = "                025=unknown configuredArts;"
    new_hc = "                025=unknown configuredArts=newarray(1);"
    assert old_hc in txt, "FHDHyperCache target not found"
    txt = txt.replace(old_hc, new_hc, 1)

    # --- 6) FHDMicroExtractor: Keep extraction + add +15% to equipped items with micromodules ---
    me_act = num_block([
        "dword used=CurItem();",
        "dword ship=Player();",
        "if(!used || !ship) exit;",
        "if(ScriptItemActionType(t_OnAnotherItem)) {",
        "if(ScriptItemActShip()!=ship) exit;",
        "dword equipment=ScriptItemActObject1();",
        "if(!equipment || equipment==used) exit;",
        "if(ItemType(equipment)==t_Artefact || ItemType(equipment)==t_Artefact2) exit;",
        "int module_index=EqModule(equipment);",
        "if(module_index<0) { MessageBox('На выбранном оборудовании нет микромодуля.'); ScriptItemActParam(2); exit; }",
        "int chance=50;",
        "if(ArtefactTypeInUse(ship,'FHDMicroExtractor')>0) chance=100;",
        "int preserved=0;",
        "if(Rnd(1,100)<=chance) preserved=1;",
        "dword recovered=0;",
        "if(preserved) recovered=CreateMM(module_index);",
        "ModuleToEquipment(-1,equipment);",
        "if(recovered) AddItemToShip(ship,recovered);",
        "if(ShipFindCustomShipInfoByType(ship,'FHDME_Manager0825')>=0) CreateActCodeEvent(t_OnNonStandartEqChange,'FHDME_Manager0825',ship);",
        "if(recovered) MessageBox('Микромодуль извлечён и помещён в трюм. Использованный экстрактор разрушен.');",
        "else MessageBox('Микромодуль потерян во время извлечения. Использованный экстрактор разрушен.');",
        "ScriptItemActParam(1);",
        "exit;",
        "}",
        "int owned=0;",
        "int mi=0;",
        "while(mi<ShipArts(ship)) { if(ShipArts(ship,mi)==used) owned=1; mi=mi+1; }",
        "if(!owned) exit;",
        "if(ShipFindCustomShipInfoByType(ship,'FHDME_Manager0825')<0) ShipAddCustomShipInfo(ship,'FHDME_Manager0825','NoShow');",
        "if(ScriptItemActionType(t_OnItemDeEquip) || ScriptItemActionType(t_OnItemDestroy)) CreateActCodeEvent(t_OnNonStandartEqChange,'FHDME_Manager0825',ship,used,0,-825);",
        "else CreateActCodeEvent(t_OnNonStandartEqChange,'FHDME_Manager0825',ship);",
    ])
    me_block = (
        "        FHDMicroExtractor ^{\n"
        "            CanBeABDrop=1\n"
        "            CanBeReward=1\n"
        "            CanBeTreasure=1\n"
        "            Cost=89000\n"
        "            Name=Микромодульный экстрактор\n"
        "            NoWear=1\n"
        "            OnActCode ^{\n"
        + me_act + "\n"
        "            }\n"
        "            OnActCodeTypes=t_OnAnotherItem,t_OnItemEquip,t_OnItemDeEquip,t_OnItemDestroy,t_OnStep,t_OnEnteringForm,t_OnReEnteringForm,t_OnNonStandartEqChange,t_OnPlayerChangeHull,t_OnPlayerUseMM\n"
        "            Size=3\n"
        "            Text=Одноразовый прибор для извлечения микромодулей. Возьмите экстрактор из трюма и нажмите им на оборудование с микромодулем: шанс сохранения 50%. Если второй экстрактор установлен в ячейку артефактов, шанс составляет 100%. Использованный экстрактор исчезает. Пока установлен в ячейку артефактов, усиливает характеристики всего установленного оборудования с микромодулями на 15%.\n"
        "        }"
    )
    txt = replace_block(
        txt,
        "        FHDMicroExtractor ^{\n",
        "\n        FHDOverloadReactor ^{",
        me_block,
    )

    # --- 7) FHDSmartMagnet: Fix unmatched '}' + add OnUseCode toggle & goods filter ---
    sm_act = num_block([
        "if(ScriptItemActionType(t_OnAnotherItem) || ScriptItemActionType(t_OnCheckingUsability)) {",
        "dword usedMagnet=CurItem();",
        "dword magnetShip=Player();",
        "dword targetHook=ScriptItemActObject1();",
        "if(!usedMagnet || !magnetShip || ScriptItemActShip()!=magnetShip) exit;",
        "if(!targetHook || ItemType(targetHook)!=t_CargoHook) exit;",
        "if(ScriptItemActionType(t_OnCheckingUsability)) { ScriptItemActParam(1); exit; }",
        "if(CustomArtData(usedMagnet,1)==1) { ScriptItemActParam(1); exit; }",
        "CustomArtData(usedMagnet,1,1);",
        "int magnetRange=GetEquipmentStats(targetHook,1);",
        "int magnetPower=GetEquipmentStats(targetHook,0);",
        "SetEquipmentStats(targetHook,magnetRange+100,1);",
        "SetEquipmentStats(targetHook,magnetPower+50,0);",
        "ShipCalcParam(magnetShip);",
        "ScriptItemActParam(1);",
        "exit;",
        "}",
        "dword art=CurItem();",
        "if(!art || !Player() || !ItemIsInUse(art)) exit;",
        "if(ScriptItemActShip()!=Player()) exit;",
        "if(CustomArtData(art,3)==1) exit;",
        "if(!ShipInNormalSpace(Player())) exit;",
        "int reach=ShipHookRange(Player());",
        "int power=ShipHookPower(Player());",
        "int freeSpace=ShipFreeSpace(Player());",
        "if(reach<=0 || power<=0 || freeSpace<=0) exit;",
        "dword star=ShipStar(Player());",
        "if(!star) exit;",
        "int goodsMask=CustomArtData(art,2);",
        "int count=StarItems(star);",
        "int i=0;",
        "while(i<count) {",
        "dword pending=StarItems(star,i);",
        "if(pending && ShipPicksItem(Player(),pending)==1) freeSpace=freeSpace-ItemSize(pending);",
        "i=i+1;",
        "}",
        "if(freeSpace<=0) exit;",
        "i=0;",
        "int assigned=0;",
        "while(i<count && assigned<8 && freeSpace>0) {",
        "dword loot=StarItems(star,i);",
        "if(loot && ItemSize(loot)<=power && ItemSize(loot)<=freeSpace) {",
        "int ltype=ItemType(loot);",
        "int allowed=0;",
        "if(ltype>=8) allowed=1;",
        "else if(ltype>=0 && ltype<=7 && goodsMask>0) {",
        "int bitVal=1;",
        "int bi=0;",
        "while(bi<ltype) { bitVal=bitVal*2; bi=bi+1; }",
        "if((goodsMask/bitVal)%2==1) allowed=1;",
        "}",
        "if(allowed && Dist(Player(),loot)<=reach && ShipPicksItem(Player(),loot)==0) {",
        "ShipPicksItem(Player(),loot,1);",
        "freeSpace=freeSpace-ItemSize(loot);",
        "assigned=assigned+1;",
        "}",
        "}",
        "i=i+1;",
        "}",
    ])
    sm_use = num_block([
        "dword art=CurItem();",
        "dword ranger=Player();",
        "if(!art || !ranger) exit;",
        "unknown gnames=newarray(8);",
        "gnames[0]='Продовольствие';",
        "gnames[1]='Медикаменты';",
        "gnames[2]='Техника';",
        "gnames[3]='Предметы роскоши';",
        "gnames[4]='Минералы';",
        "gnames[5]='Алкоголь';",
        "gnames[6]='Оружие';",
        "gnames[7]='Наркотики';",
        "int running=1;",
        "while(running) {",
        "int disabled=CustomArtData(art,3);",
        "int mask=CustomArtData(art,2);",
        "unknown menu=newarray(11);",
        "if(disabled==0) menu[0]='Автоподбор: [ВКЛ] (нажмите для выключения)';",
        "else menu[0]='Автоподбор: [ВЫКЛ] (нажмите для включения)';",
        "int g=0;",
        "int bitVal=1;",
        "while(g<8) {",
        "if((mask/bitVal)%2==1) menu[g+1]='Товар — '+gnames[g]+': [ВКЛ]';",
        "else menu[g+1]='Товар — '+gnames[g]+': [ВЫКЛ]';",
        "bitVal=bitVal*2;",
        "g=g+1;",
        "}",
        "menu[9]='Выбрать все товары';",
        "menu[10]='Отключить все товары';",
        "int choice=ListBox('Умный магнит — настройки сбора',menu);",
        "if(choice<0) running=0;",
        "else if(choice==0) {",
        "if(disabled==0) CustomArtData(art,3,1);",
        "else CustomArtData(art,3,0);",
        "}",
        "else if(choice>=1 && choice<=8) {",
        "int targetG=choice-1;",
        "int tBit=1;",
        "int ti=0;",
        "while(ti<targetG) { tBit=tBit*2; ti=ti+1; }",
        "if((mask/tBit)%2==1) mask=mask-tBit;",
        "else mask=mask+tBit;",
        "CustomArtData(art,2,mask);",
        "}",
        "else if(choice==9) CustomArtData(art,2,255);",
        "else if(choice==10) CustomArtData(art,2,0);",
        "}",
    ])
    sm_block = (
        "        FHDSmartMagnet ^{\n"
        "            CanBeABDrop=1\n"
        "            CanBeReward=1\n"
        "            CanBeTreasure=1\n"
        "            Cost=51000\n"
        "            Name=Умный магнит\n"
        "            NoWear=1\n"
        "            OnActCode ^{\n"
        + sm_act + "\n"
        "            }\n"
        "            OnActCodeTypes=t_OnStep,t_OnAnotherItem,t_OnCheckingUsability\n"
        "            OnUseCode ^{\n"
        + sm_use + "\n"
        "            }\n"
        "            Size=4\n"
        "            Text=Малокские «гениальные» учёные создали устройство, которое крепится на захват и позволяет автоматически собирать предметы в космосе. Через панель использования можно включать или отключать автоподбор и выбирать, какие рыночные товары подбирать (оборудование, артефакты и прочие предметы собираются автоматически, пока автоподбор включён). Если вставить артефакт в захват, дальность захвата увеличится на 100, а мощность — на 50.\n"
        "        }"
    )
    txt = replace_block(
        txt,
        "        FHDSmartMagnet ^{\n",
        "\n        FHDSpacePredator ^{",
        sm_block,
    )

    # --- 8) FHDSpacePredator: Drop items in exact state/durability as on NPC at destruction ---
    sp_old = "                038=ItemDurability(kept,100);\n"
    assert sp_old in txt, "FHDSpacePredator ItemDurability line not found"
    sp_act = num_block([
        "dword art=CurItem();",
        "dword ranger=Player();",
        "if(!art || !ranger) exit;",
        "if(!ItemIsInUse(art)) exit;",
        "if(ScriptItemActShip()!=ranger) exit;",
        "dword victim=ScriptItemActObject1();",
        "if(!victim || victim==ranger) exit;",
        "int eligible=0;",
        "dword first=0;",
        "dword second=0;",
        "int i=1;",
        "int n=ShipItems(victim);",
        "while(i<n) {",
        "dword candidate=ShipItems(victim,i);",
        "if(candidate) {",
        "int kind=ItemType(candidate);",
        "if((kind>=t_FuelTanks && kind<=t_DefGenerator) || (kind>=t_Weapon1 && kind<=t_CustomWeapon)) {",
        "eligible=eligible+1;",
        "if(eligible==1) first=candidate;",
        "else if(eligible==2) second=candidate;",
        "else {",
        "int pick=Rnd(1,eligible);",
        "if(pick==1) first=candidate;",
        "if(pick==2) second=candidate;",
        "}",
        "}",
        "}",
        "i=i+1;",
        "}",
        "int slot=1;",
        "while(slot<=2) {",
        "dword original=0;",
        "if(slot==1) original=first;",
        "if(slot==2) original=second;",
        "if(original) {",
        "dword kept=GetItemFromShip(victim,original);",
        "if(kept) ShipAddDropItem(victim,kept);",
        "}",
        "slot=slot+1;",
        "}",
    ])
    txt = replace_block(
        txt,
        "        FHDSpacePredator ^{\n            CanBeABDrop=1\n            CanBeReward=1\n            CanBeTreasure=1\n            Cost=52000\n            Name=Пространственный хищник\n            NoWear=1\n            OnActCode ^{\n",
        "\n            }\n            OnActCodeTypes=t_OnDealingFatalDamage",
        "        FHDSpacePredator ^{\n            CanBeABDrop=1\n            CanBeReward=1\n            CanBeTreasure=1\n            Cost=52000\n            Name=Пространственный хищник\n            NoWear=1\n            OnActCode ^{\n" + sp_act,
    )
    txt = txt.replace(
        "Text=Искажает пространство вокруг уничтоженного корабля и сохраняет сверх обычных трофеев два случайных предмета его оборудования полностью исправными. Не заменяет стандартную добычу. Действует только при установке в ячейку артефактов.",
        "Text=Искажает пространство вокруг уничтоженного корабля и сохраняет сверх обычных трофеев два случайных предмета его оборудования в том состоянии, в каком они находились на корабле в момент уничтожения. Не заменяет стандартную добычу. Действует только при установке в ячейку артефактов.",
    )

    # --- 9) FHDTradeOracle: Top 3 different goods from current system -> best open non-dominator non-Klissan system + GoodsShop RMB ---
    to_use = num_block([
        "dword ranger=Player();",
        "if(!ranger) exit;",
        "if(!ItemIsInUse(CurItem())) { MessageBox(CT('Artefacts.CustomArtefacts.FHDTradeOracle.MsgNotEquipped')); exit; }",
        "dword curSys=ShipStar(ranger);",
        "if(!curSys) { MessageBox(CT('Artefacts.CustomArtefacts.FHDTradeOracle.MsgNoSys')); exit; }",
        "int curN=StarPlanets(curSys);",
        "if(curN<1) { MessageBox(CT('Artefacts.CustomArtefacts.FHDTradeOracle.MsgNoPlanets')); exit; }",
        "int totalStars=GalaxyStars();",
        "int best1=0; int best2=0; int best3=0;",
        "int good1=-1; int good2=-1; int good3=-1;",
        "int stock1=0; int stock2=0; int stock3=0;",
        "int buyP1=0; int buyP2=0; int buyP3=0;",
        "int sellP1=0; int sellP2=0; int sellP3=0;",
        "dword from1=0; dword from2=0; dword from3=0;",
        "dword to1=0; dword to2=0; dword to3=0;",
        "dword star1=0; dword star2=0; dword star3=0;",
        "int gIdx=0;",
        "while(gIdx<8) {",
        "dword bestBuy=0; int minBuyPrice=999999999; int buyStock=0;",
        "int iCur=0;",
        "while(iCur<curN) {",
        "dword pBuy=StarPlanets(curSys,iCur);",
        "if(pBuy) {",
        "int ownBuy=PlanetOwner(pBuy);",
        "if(ownBuy!=None && ownBuy!=Kling && PlanetCustomFaction(pBuy)=='' && PlanetPopulation(pBuy)>0 && GetRelationPlanet(pBuy,ranger)>=10) {",
        "int avail=GoodsAdd(pBuy,gIdx,0);",
        "if(avail>0) {",
        "int bp=GoodsBuyPrice(pBuy,gIdx);",
        "if(bp>0 && bp<minBuyPrice) { minBuyPrice=bp; bestBuy=pBuy; buyStock=avail; }",
        "}",
        "}",
        "}",
        "iCur=iCur+1;",
        "}",
        "if(bestBuy) {",
        "dword bestSell=0; dword bestSellStar=0; int maxSellPrice=-1;",
        "int sIdx=0;",
        "while(sIdx<totalStars) {",
        "dword candStar=GalaxyStar(sIdx);",
        "if(candStar) {",
        "if(SectorVisible(StarToCon(candStar)) && StarOwner(candStar)!=1 && StarCustomFaction(candStar)=='') {",
        "int pCnt=StarPlanets(candStar);",
        "int jPlan=0;",
        "while(jPlan<pCnt) {",
        "dword pSell=StarPlanets(candStar,jPlan);",
        "if(pSell && pSell!=bestBuy) {",
        "int ownSell=PlanetOwner(pSell);",
        "if(ownSell!=None && ownSell!=Kling && PlanetCustomFaction(pSell)=='' && PlanetPopulation(pSell)>0 && GetRelationPlanet(pSell,ranger)>=10) {",
        "int sp=GoodsSellPrice(pSell,gIdx);",
        "if(sp>maxSellPrice) { maxSellPrice=sp; bestSell=pSell; bestSellStar=candStar; }",
        "}",
        "}",
        "jPlan=jPlan+1;",
        "}",
        "}",
        "}",
        "sIdx=sIdx+1;",
        "}",
        "if(bestSell) {",
        "int margin=maxSellPrice-minBuyPrice;",
        "if(margin>best1) {",
        "best3=best2; good3=good2; stock3=stock2; buyP3=buyP2; sellP3=sellP2; from3=from2; to3=to2; star3=star2;",
        "best2=best1; good2=good1; stock2=stock1; buyP2=buyP1; sellP2=sellP1; from2=from1; to2=to1; star2=star1;",
        "best1=margin; good1=gIdx; stock1=buyStock; buyP1=minBuyPrice; sellP1=maxSellPrice; from1=bestBuy; to1=bestSell; star1=bestSellStar;",
        "} else if(margin>best2) {",
        "best3=best2; good3=good2; stock3=stock2; buyP3=buyP2; sellP3=sellP2; from3=from2; to3=to2; star3=star2;",
        "best2=margin; good2=gIdx; stock2=buyStock; buyP2=minBuyPrice; sellP2=maxSellPrice; from2=bestBuy; to2=bestSell; star2=bestSellStar;",
        "} else if(margin>best3) {",
        "best3=margin; good3=gIdx; stock3=buyStock; buyP3=minBuyPrice; sellP3=maxSellPrice; from3=bestBuy; to3=bestSell; star3=bestSellStar;",
        "}",
        "}",
        "}",
        "gIdx=gIdx+1;",
        "}",
        "if(good1<0) { MessageBox(CT('Artefacts.CustomArtefacts.FHDTradeOracle.MsgNoRoutes')); exit; }",
        "str g1s=good1; str g2s=good2; str g3s=good3;",
        "str name1=CT('Artefacts.CustomArtefacts.FHDTradeOracle.GoodName'+g1s);",
        "str pr1=best1; str pr2=best2; str pr3=best3;",
        "str q1=stock1; str q2=stock2; str q3=stock3;",
        "str bp1s=buyP1; str bp2s=buyP2; str bp3s=buyP3;",
        "str sp1s=sellP1; str sp2s=sellP2; str sp3s=sellP3;",
        "str msg=Format(CT('Artefacts.CustomArtefacts.FHDTradeOracle.OracleHeader'),'STAR',StarName(curSys));",
        "str l1=Format(CT('Artefacts.CustomArtefacts.FHDTradeOracle.OracleLine'),'NUM','1','GOOD',name1,'FROM',PlanetName(from1),'QTY',q1);",
        "l1=Format(l1,'BUY',bp1s,'TO',PlanetName(to1),'STAR',StarName(star1),'SELL',sp1s);",
        "l1=Format(l1,'DIFF',pr1);",
        "msg=msg+l1;",
        "if(good2>=0) {",
        "str name2=CT('Artefacts.CustomArtefacts.FHDTradeOracle.GoodName'+g2s);",
        "str l2=Format(CT('Artefacts.CustomArtefacts.FHDTradeOracle.OracleLine'),'NUM','2','GOOD',name2,'FROM',PlanetName(from2),'QTY',q2);",
        "l2=Format(l2,'BUY',bp2s,'TO',PlanetName(to2),'STAR',StarName(star2),'SELL',sp2s);",
        "l2=Format(l2,'DIFF',pr2);",
        "msg=msg+l2;",
        "}",
        "if(good3>=0) {",
        "str name3=CT('Artefacts.CustomArtefacts.FHDTradeOracle.GoodName'+g3s);",
        "str l3=Format(CT('Artefacts.CustomArtefacts.FHDTradeOracle.OracleLine'),'NUM','3','GOOD',name3,'FROM',PlanetName(from3),'QTY',q3);",
        "l3=Format(l3,'BUY',bp3s,'TO',PlanetName(to3),'STAR',StarName(star3),'SELL',sp3s);",
        "l3=Format(l3,'DIFF',pr3);",
        "msg=msg+l3;",
        "}",
        "MessageBox(msg);",
    ])
    oracle_lang_keys = (
        "            GoodName0=продовольствие\n"
        "            GoodName1=медикаменты\n"
        "            GoodName2=технику\n"
        "            GoodName3=предметы роскоши\n"
        "            GoodName4=минералы\n"
        "            GoodName5=алкоголь\n"
        "            GoodName6=оружие\n"
        "            GoodName7=наркотики\n"
        "            MsgNoPlanets=Торговый оракул: в текущей системе нет планет.\n"
        "            MsgNoRoutes=Торговый оракул: прибыльных маршрутов из текущей системы по открытым безопасным системам не найдено.\n"
        "            MsgNoSys=Торговый оракул: нет данных о текущей системе.\n"
        "            MsgNotEquipped=Установите Торговый оракул в ячейку артефактов.\n"
        "            OracleHeader=<color=220,0,0>Торговый оракул:</color> 3 самых выгодных товара из системы <color=0,110,35>STAR</color>:\n"
        "            OracleLine=<br>NUM) <color=115,55,15>GOOD</color>: купить на <color=0,155,255>FROM</color> (QTY т, по BUY) -> продать на <color=0,155,255>TO</color> (сист. <color=0,110,35>STAR</color>, по SELL). Выгода: <color=0,145,35>+DIFF/т</color>\n"
        "            ShopNoProfit=<color=220,0,0>Торговый оракул:</color> <color=115,55,15>GOOD</color> (сист. <color=0,110,35>STAR</color>)<br>Выгодных цен на этот товар в текущей системе нет!\n"
        "            ShopProfit=<color=220,0,0>Торговый оракул:</color> <color=115,55,15>GOOD</color> (сист. <color=0,110,35>STAR</color>)<br>Выгоднее всего продать на <color=0,155,255>PLANET</color> по PRICE (<color=0,145,35>+DIFF/т</color>).\n"
        "            ShopRecommend=<color=220,0,0>Торговый оракул:</color> <color=115,55,15>GOOD</color> (сист. <color=0,110,35>STAR</color>)<br>С текущей планеты выгодно не продать.<br>Рекомендую купить на <color=0,155,255>FROM</color> (QTY т, по BUY) и продать на <color=0,155,255>TO</color> по SELL (<color=0,145,35>+DIFF/т</color>).\n"
        "            ShopRecommendStation=<color=220,0,0>Торговый оракул:</color> <color=115,55,15>GOOD</color> (сист. <color=0,110,35>STAR</color>)<br>Рекомендую купить на <color=0,155,255>FROM</color> (QTY т, по BUY) и продать на <color=0,155,255>TO</color> по SELL (<color=0,145,35>+DIFF/т</color>).\n"
    )
    txt = replace_block(
        txt,
        "        FHDTradeOracle ^{\n            CanBeABDrop=1\n            CanBeReward=1\n            CanBeTreasure=1\n            Cost=74000\n            Name=Торговый оракул\n            NoWear=1\n            OnUseCode ^{\n",
        "\n            }\n            Size=3\n            Text=Экономический вычислитель",
        "        FHDTradeOracle ^{\n            CanBeABDrop=1\n            CanBeReward=1\n            CanBeTreasure=1\n            Cost=74000\n            Name=Торговый оракул\n            NoWear=1\n" + oracle_lang_keys + "            OnUseCode ^{\n" + to_use,
    )
    txt = txt.replace(
        "Text=Экономический вычислитель оценивает рынки текущей звёздной системы и предлагает наиболее выгодный товар для покупки или продажи.",
        "Text=Экономический вычислитель. При нажатии ПКМ по товару в магазине показывает, где его выгоднее продать в текущей системе. При активации находит 3 разных товара текущей системы с максимальной выгодой продажи по всем открытым безопасным системам (кроме доминаторских и клисанских).",
    )

    # --- 10) FHDUS_Manager085: Add t_OnItemEquip,t_OnItemDeEquip + leaving on DeEquip + ShipCalcParam after SetEquipmentStats ---
    us_act = num_block([
        "dword ranger=Player();",
        "if(!ranger) exit;",
        "int manager=ShipFindCustomShipInfoByType(ranger,'FHDUS_Manager085');",
        "if(manager<0) exit;",
        "if(ShipCustomShipInfoData(ranger,manager,1)>0) exit;",
        "ShipCustomShipInfoData(ranger,manager,1,1);",
        "int active=ArtefactTypeInUse(ranger,'FHDUltraShield');",
        "if(ScriptItemActParam()==-850) { dword excluded=ScriptItemActObject1(); if(excluded && ItemIsInUse(excluded)) active=active-1; }",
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
        "if(savedID>0) {",
        "dword previous=0;",
        "int i=1;",
        "while(i<ShipItems(ranger)) { dword item=ShipItems(ranger,i); if(item && Id(item)==savedID) { previous=item; break; } i=i+1; }",
        "if(!previous) previous=IdToItem(savedID);",
        "if(previous) {",
        "int original=GetEquipmentStats(previous)-ShipCustomShipInfoData(ranger,state,2);",
        "if(original<0) original=0;",
        "SetEquipmentStats(previous,original);",
        "needCalc=1;",
        "}",
        "ShipCustomShipInfoData(ranger,state,1,0);",
        "ShipCustomShipInfoData(ranger,state,2,0);",
        "}",
        "dword leaving=0;",
        "if(ScriptItemActionType(t_OnItemDeEquip) || ScriptItemActionType(t_OnDropItem) || ScriptItemActionType(t_OnDropItemFixed) || ScriptItemActionType(t_OnMovingItemToStorage)) leaving=ScriptItemActObject1();",
        "if(active>0) {",
        "dword generator=ShipEqInSlot(ranger,t_DefGenerator);",
        "if(generator && generator!=leaving && ItemIsInUse(generator)) {",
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
        "if(needCalc) ShipCalcParam(ranger);",
        "ShipCustomShipInfoData(ranger,manager,1,0);",
    ], indent="                    ")
    txt = replace_block(
        txt,
        "            FHDUS_Manager085 ^{\n                Description=NoShow\n                Icon=0\n                Name=Ультращит\n                OnActCode ^{\n",
        "\n                }\n                OnActCodeTypes=t_OnStep,t_OnEnteringForm,t_OnReEnteringForm,t_OnLeavingForm,t_OnEnteringOtherShip,t_OnReEnteringOtherShip,t_OnNonStandartEqChange,t_OnDropItem,t_OnDropItemFixed,t_OnMovingItemToStorage,t_OnPlayerChangeHull,t_OnPlayerUseMM,t_OnPlayerBuyEq",
        "            FHDUS_Manager085 ^{\n                Description=NoShow\n                Icon=0\n                Name=Ультращит\n                OnActCode ^{\n" + us_act,
    )
    txt = txt.replace(
        "                OnActCodeTypes=t_OnStep,t_OnEnteringForm,t_OnReEnteringForm,t_OnLeavingForm,t_OnEnteringOtherShip,t_OnReEnteringOtherShip,t_OnNonStandartEqChange,t_OnDropItem,t_OnDropItemFixed,t_OnMovingItemToStorage,t_OnPlayerChangeHull,t_OnPlayerUseMM,t_OnPlayerBuyEq\n            }\n        }\n    }\n}",
        "                OnActCodeTypes=t_OnStep,t_OnEnteringForm,t_OnReEnteringForm,t_OnLeavingForm,t_OnEnteringOtherShip,t_OnReEnteringOtherShip,t_OnNonStandartEqChange,t_OnDropItem,t_OnDropItemFixed,t_OnMovingItemToStorage,t_OnPlayerChangeHull,t_OnPlayerUseMM,t_OnPlayerBuyEq,t_OnItemEquip,t_OnItemDeEquip\n            }\n        }\n    }\n}",
    )

    # --- 11) Add FHDME_Manager0825 and FHDME_Slot0825_1..12 into ShipInfo.AddInfo.CustomInfos ---
    me_mgr_act = num_block([
        "dword ranger=Player();",
        "if(!ranger) exit;",
        "int manager=ShipFindCustomShipInfoByType(ranger,'FHDME_Manager0825');",
        "if(manager<0) exit;",
        "if(ShipCustomShipInfoData(ranger,manager,1)>0) exit;",
        "ShipCustomShipInfoData(ranger,manager,1,1);",
        "int changed=0;",
        "int k=1;",
        "while(k<=12) {",
        "str ks=k;",
        "str sname='FHDME_Slot0825_'+ks;",
        "int sidx=ShipFindCustomShipInfoByType(ranger,sname);",
        "if(sidx>=0) {",
        "int savedId=ShipCustomShipInfoData(ranger,sidx,1);",
        "if(savedId>0) {",
        "int d0=ShipCustomShipInfoData(ranger,sidx,2);",
        "int d1=ShipCustomShipInfoData(ranger,sidx,3);",
        "dword prev=0;",
        "int pi=1;",
        "while(pi<ShipItems(ranger)) { dword pit=ShipItems(ranger,pi); if(pit && Id(pit)==savedId) { prev=pit; break; } pi=pi+1; }",
        "if(!prev) prev=IdToItem(savedId);",
        "if(prev) {",
        "if(d0>0) { int cur0=GetEquipmentStats(prev,0)-d0; if(cur0<1) cur0=1; SetEquipmentStats(prev,cur0,0); changed=1; }",
        "if(d1>0) { int cur1=GetEquipmentStats(prev,1)-d1; if(cur1<1) cur1=1; SetEquipmentStats(prev,cur1,1); changed=1; }",
        "}",
        "ShipCustomShipInfoData(ranger,sidx,1,0);",
        "ShipCustomShipInfoData(ranger,sidx,2,0);",
        "ShipCustomShipInfoData(ranger,sidx,3,0);",
        "}",
        "}",
        "k=k+1;",
        "}",
        "int active=ArtefactTypeInUse(ranger,'FHDMicroExtractor');",
        "if(ScriptItemActParam()==-825) { dword excl=ScriptItemActObject1(); if(excl && ItemIsInUse(excl)) active=active-1; }",
        "dword leaving=0;",
        "if(ScriptItemActionType(t_OnItemDeEquip) || ScriptItemActionType(t_OnDropItem) || ScriptItemActionType(t_OnDropItemFixed) || ScriptItemActionType(t_OnMovingItemToStorage)) leaving=ScriptItemActObject1();",
        "if(active>0) {",
        "unknown eqList=newarray(12);",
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
        "int slotNum=1;",
        "int ei=0;",
        "while(ei<12) {",
        "dword eq=eqList[ei];",
        "if(eq && eq!=leaving && ItemIsInUse(eq) && EqModule(eq)>=0) {",
        "int etype=ItemType(eq);",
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
        "str sn=slotNum;",
        "str stag='FHDME_Slot0825_'+sn;",
        "if(ShipFindCustomShipInfoByType(ranger,stag)<0) ShipAddCustomShipInfo(ranger,stag,'NoShow');",
        "int stIdx=ShipFindCustomShipInfoByType(ranger,stag);",
        "ShipCustomShipInfoData(ranger,stIdx,1,Id(eq));",
        "ShipCustomShipInfoData(ranger,stIdx,2,add0);",
        "ShipCustomShipInfoData(ranger,stIdx,3,add1);",
        "slotNum=slotNum+1;",
        "changed=1;",
        "}",
        "}",
        "ei=ei+1;",
        "}",
        "}",
        "if(changed) ShipCalcParam(ranger);",
        "ShipCustomShipInfoData(ranger,manager,1,0);",
    ], indent="                    ")

    me_custom_infos = (
        "            FHDME_Manager0825 ^{\n"
        "                Description=NoShow\n"
        "                Icon=0\n"
        "                Name=Микромодульный экстрактор\n"
        "                OnActCode ^{\n"
        + me_mgr_act + "\n"
        "                }\n"
        "                OnActCodeTypes=t_OnStep,t_OnEnteringForm,t_OnReEnteringForm,t_OnLeavingForm,t_OnEnteringOtherShip,t_OnReEnteringOtherShip,t_OnNonStandartEqChange,t_OnDropItem,t_OnDropItemFixed,t_OnMovingItemToStorage,t_OnPlayerChangeHull,t_OnPlayerUseMM,t_OnPlayerBuyEq,t_OnItemEquip,t_OnItemDeEquip\n"
        "            }\n"
    )
    for si in range(1, 13):
        me_custom_infos += (
            f"            FHDME_Slot0825_{si} ^{{\n"
            f"                Description=NoShow\n"
            f"                Icon=0\n"
            f"                Name=Микромодульный экстрактор\n"
            f"            }}\n"
        )

    anchor_ci = "            FHDOR_Droid084 ^{"
    assert anchor_ci in txt, "Anchor FHDOR_Droid084 not found"
    txt = txt.replace(anchor_ci, me_custom_infos + anchor_ci, 1)
    return txt


# ---------------------------------------------------------------------------
# 6. Build English Lang_Eng.txt (same scripts, English UI/names/descriptions)
# ---------------------------------------------------------------------------
def build_lang_eng_txt(rus_txt: str) -> str:
    eng = rus_txt
    replacements = [
        ("Name=Всесканер", "Name=Omni-Scanner"),
        ("Name=Броневой преобразователь", "Name=Armor Converter"),
        ("Name=Артефакторий", "Name=Artefactorium"),
        ("Name=Вычислитель", "Name=Computer"),
        ("Name=Создатель", "Name=Creator"),
        ("Name=Тёмный контракт", "Name=Dark Contract"),
        ("Name=Дипломатическая маска", "Name=Diplomatic Mask"),
        ("Name=Электромагнитный паразит", "Name=EMP Parasite"),
        ("Name=Гравитационный колосс", "Name=Gravitational Colossus"),
        ("Name=Гиперпространственный тайник", "Name=Hyperspace Cache"),
        ("Name=Камикадзе", "Name=Kamikaze"),
        ("Name=Микромодульный экстрактор", "Name=Micromodule Extractor"),
        ("Name=Реактор перегрузки", "Name=Overload Reactor"),
        ("Name=Пиратский контрактор", "Name=Pirate Contractor"),
        ("Name=Ракетный отражатель", "Name=Missile Deflector"),
        ("Name=Умный магнит", "Name=Smart Magnet"),
        ("Name=Пространственный хищник", "Name=Spatial Predator"),
        ("Name=Осколок вечности", "Name=Shard of Eternity"),
        ("Name=Торговый оракул", "Name=Trade Oracle"),
        ("GoodName0=продовольствие", "GoodName0=food"),
        ("GoodName1=медикаменты", "GoodName1=medicine"),
        ("GoodName2=технику", "GoodName2=technics"),
        ("GoodName3=предметы роскоши", "GoodName3=luxury"),
        ("GoodName4=минералы", "GoodName4=minerals"),
        ("GoodName5=алкоголь", "GoodName5=alcohol"),
        ("GoodName6=оружие", "GoodName6=weapons"),
        ("GoodName7=наркотики", "GoodName7=drugs"),
        ("MsgNoPlanets=Торговый оракул: в текущей системе нет планет.", "MsgNoPlanets=Trade Oracle: no planets in the current system."),
        ("MsgNoRoutes=Торговый оракул: прибыльных маршрутов из текущей системы по открытым безопасным системам не найдено.", "MsgNoRoutes=Trade Oracle: no profitable routes found from the current system to open safe systems."),
        ("MsgNoSys=Торговый оракул: нет данных о текущей системе.", "MsgNoSys=Trade Oracle: no data about the current system."),
        ("MsgNotEquipped=Установите Торговый оракул в ячейку артефактов.", "MsgNotEquipped=Equip the Trade Oracle in an artifact slot."),
        ("OracleHeader=<color=220,0,0>Торговый оракул:</color> 3 самых выгодных товара из системы <color=0,110,35>STAR</color>:", "OracleHeader=<color=220,0,0>Trade Oracle:</color> Top 3 profitable goods from <color=0,110,35>STAR</color>:"),
        ("OracleLine=<br>NUM) <color=115,55,15>GOOD</color>: купить на <color=0,155,255>FROM</color> (QTY т, по BUY) -> продать на <color=0,155,255>TO</color> (сист. <color=0,110,35>STAR</color>, по SELL). Выгода: <color=0,145,35>+DIFF/т</color>", "OracleLine=<br>NUM) <color=115,55,15>GOOD</color>: buy at <color=0,155,255>FROM</color> (QTY t, @ BUY) -> sell at <color=0,155,255>TO</color> (sys. <color=0,110,35>STAR</color>, @ SELL). Profit: <color=0,145,35>+DIFF/t</color>"),
        ("ShopNoProfit=<color=220,0,0>Торговый оракул:</color> <color=115,55,15>GOOD</color> (сист. <color=0,110,35>STAR</color>)<br>Выгодных цен на этот товар в текущей системе нет!", "ShopNoProfit=<color=220,0,0>Trade Oracle:</color> <color=115,55,15>GOOD</color> (sys. <color=0,110,35>STAR</color>)<br>No profitable prices for this good in the current system!"),
        ("ShopProfit=<color=220,0,0>Торговый оракул:</color> <color=115,55,15>GOOD</color> (сист. <color=0,110,35>STAR</color>)<br>Выгоднее всего продать на <color=0,155,255>PLANET</color> по PRICE (<color=0,145,35>+DIFF/т</color>).", "ShopProfit=<color=220,0,0>Trade Oracle:</color> <color=115,55,15>GOOD</color> (sys. <color=0,110,35>STAR</color>)<br>Best in-system sale at <color=0,155,255>PLANET</color> for PRICE (<color=0,145,35>+DIFF/t</color>)."),
        ("ShopRecommend=<color=220,0,0>Торговый оракул:</color> <color=115,55,15>GOOD</color> (сист. <color=0,110,35>STAR</color>)<br>С текущей планеты выгодно не продать.<br>Рекомендую купить на <color=0,155,255>FROM</color> (QTY т, по BUY) и продать на <color=0,155,255>TO</color> по SELL (<color=0,145,35>+DIFF/т</color>).", "ShopRecommend=<color=220,0,0>Trade Oracle:</color> <color=115,55,15>GOOD</color> (sys. <color=0,110,35>STAR</color>)<br>No profitable sale from this planet.<br>Recommend buying at <color=0,155,255>FROM</color> (QTY t, @ BUY) and selling at <color=0,155,255>TO</color> for SELL (<color=0,145,35>+DIFF/t</color>)."),
        ("ShopRecommendStation=<color=220,0,0>Торговый оракул:</color> <color=115,55,15>GOOD</color> (сист. <color=0,110,35>STAR</color>)<br>Рекомендую купить на <color=0,155,255>FROM</color> (QTY т, по BUY) и продать на <color=0,155,255>TO</color> по SELL (<color=0,145,35>+DIFF/т</color>).", "ShopRecommendStation=<color=220,0,0>Trade Oracle:</color> <color=115,55,15>GOOD</color> (sys. <color=0,110,35>STAR</color>)<br>Recommend buying at <color=0,155,255>FROM</color> (QTY t, @ BUY) and selling at <color=0,155,255>TO</color> for SELL (<color=0,145,35>+DIFF/t</color>)."),
        ("Text=Экономический вычислитель. При нажатии ПКМ по товару в магазине показывает, где его выгоднее продать в текущей системе. При активации находит 3 разных товара текущей системы с максимальной выгодой продажи по всем открытым безопасным системам (кроме доминаторских и клисанских).", "Text=Economic analyzer. Right-clicking a good in the shop shows where to sell it best in the current system. Activating it finds 3 different goods from the current system with maximum profit across all open safe systems (excluding Dominator and Klissan systems)."),
        ("Name=Ультращит", "Name=Ultrashield"),
    ]
    for a, b in replacements:
        eng = eng.replace(a, b)
    return eng


# ---------------------------------------------------------------------------
# 7. Updated ModuleInfo.txt (CP1251 + CRLF) and FHD_Artifacts.txt (UTF-8)
# ---------------------------------------------------------------------------
MODULE_INFO = (
    "Name=FHD_Artifacts\r\n"
    "Section=FHD_MODS\r\n"
    "Author=Prolog_D\r\n"
    "Priority=20\r\n"
    "Languages=Rus,Eng\r\n"
    "SmallDescription=Артефакты v0.8.25.0 FHDNative\r\n"
    "FullDescription=Добавляет в игру 20 артефактов разного типа. 1-Осколок вечности, 2-Всесканер, 3-Ракетный отражатель, 4-Электромагнитный паразит, 5-Умный магнит, 6-Микромодульный экстрактор, 7-Торговый оракул, 8-Пиратский контрактор, 9-Гиперпространственный тайник, 10-Дипломатическая маска, 11-Броневой преобразователь, 12-Пространственный хищник, 13-Гравитационный колосс, 14-Тёмный контракт, 15-Камикадзе, 16-Ультращит, 17-Реактор перегрузки, 18-Создатель, 19-Вычислитель, 20-Артефакторий.\r\n"
    "SmallDescription=------------------------------------  <color=0,200,255>ENG</color>  ----------------------------------------\r\n"
    "FullDescription=------------------------------------  <color=0,200,255>ENG</color>  ----------------------------------------\r\n"
    "Languages=Eng,Rus\r\n"
    "SmallDescription=Artifacts v0.8.25.0 FHDNative\r\n"
    "FullDescription=Adds 20 different types of artifacts to the game. 1 - Shard of Eternity, 2 - Omni-Scanner, 3 - Missile Deflector, 4 - Electromagnetic Parasite, 5 - Smart Magnet, 6 - Micromodule Extractor, 7 - Trade Oracle, 8 - Pirate Contractor, 9 - Hyperspace Cache, 10 - Diplomatic Mask, 11 - Armor Converter, 12 - Spatial Predator, 13 - Gravitational Colossus, 14 - Dark Contract, 15 - Kamikaze, 16 - Ultrashield, 17 - Overload Reactor, 18 - Creator, 19 - Computer, 20 - Artefactorium.\r\n"
)


def build_artifacts_doc() -> str:
    doc = open(os.path.join(ORIG_MOD_DIR, "FHD_Artifacts.txt"), encoding="utf-8-sig").read()
    doc = doc.replace("FHD_Artifacts 0.8.24.2 TEST MAGNET CARGO LIMIT", "FHD_Artifacts 0.8.25.0 FHDNative")
    doc = doc.replace(
        "Компенсирует массу груза локальными гравитационными полями и увеличивает вместимость трюма на 1000 тонн без снижения скорости. Максимальная дальность прыжка ограничивается 15 парсеками.",
        "Компенсирует массу груза локальными гравитационными полями и увеличивает вместимость трюма на 1000 тонн, не изменяя прочность корпуса и не снижая скорость. Максимальная дальность прыжка ограничивается 15 парсеками.",
    )
    doc = doc.replace(
        "Одноразовый прибор для извлечения микромодулей. Возьмите экстрактор из трюма и нажмите им на оборудование с микромодулем: шанс сохранения 50%. Если второй экстрактор установлен в ячейку артефактов, шанс составляет 100%. Использованный экстрактор исчезает.",
        "Одноразовый прибор для извлечения микромодулей. Возьмите экстрактор из трюма и нажмите им на оборудование с микромодулем: шанс сохранения 50%. Если второй экстрактор установлен в ячейку артефактов, шанс составляет 100%. Использованный экстрактор исчезает. Пока установлен в ячейку артефактов, усиливает характеристики всего установленного оборудования с микромодулями на 15%.",
    )
    doc = doc.replace(
        "Малокские «гениальные» учёные создали устройство, которое крепится на захват и позволяет автоматически собирать предметы в космосе. По неизвестным причинам артефакт отказывается притягивать рыночные товары. Если вставить его в захват, дальность захвата увеличится на 100, а мощность — на 50.",
        "Малокские «гениальные» учёные создали устройство, которое крепится на захват и позволяет автоматически собирать предметы в космосе. Через панель использования можно включать или отключать автоподбор и выбирать, какие рыночные товары подбирать (оборудование, артефакты и прочие предметы собираются автоматически, пока автоподбор включён). Если вставить артефакт в захват, дальность захвата увеличится на 100, а мощность — на 50.",
    )
    doc = doc.replace(
        "Искажает пространство вокруг уничтоженного корабля и сохраняет сверх обычных трофеев два случайных предмета его оборудования полностью исправными. Не заменяет стандартную добычу. Действует только при установке в ячейку артефактов.",
        "Искажает пространство вокруг уничтоженного корабля и сохраняет сверх обычных трофеев два случайных предмета его оборудования в том состоянии, в каком они находились на корабле в момент уничтожения. Не заменяет стандартную добычу. Действует только при установке в ячейку артефактов.",
    )
    doc = doc.replace("\nАртефактор\n", "\nАртефакторий\n")
    doc = doc.replace("Но есть ньюанс !", "Но есть нюанс!")
    return doc


def sha256_file(path: str) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR)
    os.makedirs(WORK_DIR, exist_ok=True)

    print("=== 1. Building & Validating BlockPar TXT ===")
    main_txt = build_main_txt()
    lang_rus_txt = build_lang_rus_txt()
    lang_eng_txt = build_lang_eng_txt(lang_rus_txt)

    validate_rscript_text(main_txt, "Main.txt")
    validate_rscript_text(lang_rus_txt, "Lang_Rus.txt")
    validate_rscript_text(lang_eng_txt, "Lang_Eng.txt")

    print("=== 2. Compiling & Round-Trip Verifying DATs ===")
    main_bp = encode_blockpar_binary(parse_blockpar_text(main_txt))
    main_dat = encrypt_dat_unsigned(main_bp, KEY_BLOCKPAR, seed=0x51A2C3D4)
    print(f"  Main.dat: {len(main_dat)} B (raw {verify_dat_roundtrip(main_dat, KEY_BLOCKPAR)} B) [OK]")

    rus_bp = encode_blockpar_binary(parse_blockpar_text(lang_rus_txt))
    rus_dat = encrypt_dat_unsigned(rus_bp, KEY_BLOCKPAR, seed=0x0012D687)
    print(f"  Rus/Lang.dat: {len(rus_dat)} B (raw {verify_dat_roundtrip(rus_dat, KEY_BLOCKPAR)} B) [OK]")

    eng_bp = encode_blockpar_binary(parse_blockpar_text(lang_eng_txt))
    eng_dat = encrypt_dat_unsigned(eng_bp, KEY_BLOCKPAR, seed=0x0012D688)
    print(f"  Eng/Lang.dat: {len(eng_dat)} B (raw {verify_dat_roundtrip(eng_dat, KEY_BLOCKPAR)} B) [OK]")

    print("=== 3. Staging Ready-to-Install Mod (with FHDNative v1.3.0) ===")
    mod_stage = os.path.join(WORK_DIR, "mod")
    shutil.copytree(ORIG_MOD_ROOT, mod_stage)

    dst_mod = os.path.join(mod_stage, "Mods/FHD_MODS/FHD_Artifacts")
    open(os.path.join(dst_mod, "CFG/Main.dat"), "wb").write(main_dat)
    open(os.path.join(dst_mod, "CFG/Rus/Lang.dat"), "wb").write(rus_dat)
    os.makedirs(os.path.join(dst_mod, "CFG/Eng"), exist_ok=True)
    open(os.path.join(dst_mod, "CFG/Eng/Lang.dat"), "wb").write(eng_dat)
    open(os.path.join(dst_mod, "ModuleInfo.txt"), "wb").write(MODULE_INFO.encode("cp1251"))
    open(os.path.join(dst_mod, "FHD_Artifacts.txt"), "w", encoding="utf-8-sig", newline="\r\n").write(build_artifacts_doc())

    mod_zip_path = os.path.join(OUT_DIR, "FHD_Artifacts_0.8.25.0(exe).zip")
    with zipfile.ZipFile(mod_zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for root, _, files in os.walk(mod_stage):
            for fn in sorted(files):
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, mod_stage)
                zf.write(full, rel)
    print(f"  Built: {mod_zip_path} ({os.path.getsize(mod_zip_path)} B, SHA-256={sha256_file(mod_zip_path)[:16]})")

    print("=== 4. Staging GitHub-Ready Readable SOURCE Archive ===")
    src_stage = os.path.join(WORK_DIR, "source")
    os.makedirs(os.path.join(src_stage, "CFG/Rus"), exist_ok=True)
    os.makedirs(os.path.join(src_stage, "CFG/Eng"), exist_ok=True)
    os.makedirs(os.path.join(src_stage, ".github/workflows"), exist_ok=True)

    open(os.path.join(src_stage, "CFG/Main.txt"), "w", encoding="utf-8", newline="\n").write(main_txt)
    shutil.copy2(os.path.join(DECODED_DIR, "CacheData.txt"), os.path.join(src_stage, "CFG/CacheData.txt"))
    open(os.path.join(src_stage, "CFG/Rus/Lang.txt"), "w", encoding="utf-8", newline="\n").write(lang_rus_txt)
    open(os.path.join(src_stage, "CFG/Eng/Lang.txt"), "w", encoding="utf-8", newline="\n").write(lang_eng_txt)
    open(os.path.join(src_stage, "ModuleInfo.txt"), "wb").write(MODULE_INFO.encode("cp1251"))
    open(os.path.join(src_stage, "FHD_Artifacts.txt"), "w", encoding="utf-8-sig", newline="\r\n").write(build_artifacts_doc())
    open(os.path.join(src_stage, "FHDComputer.FHDPlugin.ini"), "wb").write(open(os.path.join(ORIG_MOD_DIR, "Native/FHDComputer.FHDPlugin.ini"), "rb").read())
    shutil.copy2(__file__, os.path.join(src_stage, "build.py"))

    readme = (
        "# FHD_Artifacts v0.8.25.0 (Space Rangers HD: A War Apart)\n\n"
        "20 артефактов для Space Rangers HD: A War Apart (FHDNative).\n\n"
        "## Исходники\n"
        "- `CFG/Main.txt`, `CFG/CacheData.txt`, `CFG/Rus/Lang.txt`, `CFG/Eng/Lang.txt` — читаемые BlockPar-конфиги и RScript-логика.\n"
        "- `ModuleInfo.txt`, `FHD_Artifacts.txt` — метаданные и игровые описания.\n"
        "- `build.py` — сборщик и валидатор `.dat`.\n\n"
        "## Сборка\n"
        "```bash\npython3 build.py\n```\n"
    )
    open(os.path.join(src_stage, "README.md"), "w", encoding="utf-8").write(readme)
    open(os.path.join(src_stage, ".gitignore"), "w", encoding="utf-8").write("*.dat\n*.dll\n*.zip\n__pycache__/\ntmp_*/\n")
    ci_yml = (
        "name: Validate FHD_Artifacts\n"
        "on: [push, pull_request]\n"
        "jobs:\n"
        "  validate:\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n"
        "      - uses: actions/checkout@v4\n"
        "      - uses: actions/setup-python@v5\n"
        "        with:\n"
        "          python-version: '3.11'\n"
        "      - run: python3 -m py_compile build.py\n"
    )
    open(os.path.join(src_stage, ".github/workflows/build.yml"), "w", encoding="utf-8").write(ci_yml)

    src_zip_path = os.path.join(OUT_DIR, "FHD_Artifacts_0.8.25.0_SOURCE.zip")
    with zipfile.ZipFile(src_zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for root, _, files in os.walk(src_stage):
            for fn in sorted(files):
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, src_stage)
                zf.write(full, rel)
    print(f"  Built: {src_zip_path} ({os.path.getsize(src_zip_path)} B, SHA-256={sha256_file(src_zip_path)[:16]})")

    print("\n=== DONE ===")


if __name__ == "__main__":
    main()
