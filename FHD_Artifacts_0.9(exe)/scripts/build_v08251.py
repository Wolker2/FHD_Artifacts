#!/usr/bin/env python3
"""
FHD_Artifacts v0.9 — Hydrogen Build & Strict Verification Script.
20 unique artifacts (16 wearable with race+Tech durability & wear, 4 NoWear=1 exempt),
cross-mod <TextData3> synergy slot, canonical bilingual CP1251+CRLF ModuleInfo.txt,
and GitHub-ready SOURCE archive (without discontinued FHD_SafeUninstall).
"""
import os, sys, re, shutil, zipfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_fhd_artifacts as bfa
import durability_patch as dp
import bugfixes_v09

VERSION = "0.9"

MODULE_INFO_08251 = (
    "Name=FHD_Artifacts\r\n"
    "Section=FHD_MODS\r\n"
    "Author=Prolog_D\r\n"
    "Dependence=\r\n"
    "Conflict=\r\n"
    "Priority=20\r\n"
    "Languages=Rus,Eng\r\n"
    "SmallDescription=<color=0,132,15>Артефакты (FHDNative)</color>\r\n"
    f"SmallDescription=<color=255,215,0>ver.{VERSION}</color>\r\n"
    "SmallDescription=Добавляет в игру 20 уникальных артефактов.\r\n"
    "FullDescription=Добавляет в игру 20 артефактов разного типа: 1-Осколок вечности, 2-Всесканер, 3-Ракетный отражатель, 4-Электромагнитный паразит, 5-Умный магнит, 6-Микромодульный экстрактор, 7-Торговый оракул, 8-Пиратский контрактор, 9-Гиперпространственный тайник, 10-Дипломатическая маска, 11-Броневой преобразователь, 12-Пространственный хищник, 13-Гравитационный колосс, 14-Тёмный контракт, 15-Камикадзе, 16-Ультращит, 17-Реактор перегрузки, 18-Создатель, 19-Вычислитель, 20-Артефакторий.\r\n"
    "FullDescription=<color=0,132,15>Установка:</color> Mods\\FHD_MODS\\FHD_Artifacts\r\n"
    "SmallDescription=------------------------------------  <color=0,200,255>ENG</color>  ----------------------------------------\r\n"
    "FullDescription=------------------------------------  <color=0,200,255>ENG</color>  ----------------------------------------\r\n"
    "Languages=Eng,Rus\r\n"
    "SmallDescription=<color=0,132,15>Artifacts (FHDNative)</color>\r\n"
    f"SmallDescription=<color=255,215,0>ver.{VERSION}</color>\r\n"
    "SmallDescription=Adds 20 unique artifacts to the game.\r\n"
    "FullDescription=Adds 20 different types of artifacts to the game: 1 - Shard of Eternity, 2 - Omni-Scanner, 3 - Missile Deflector, 4 - Electromagnetic Parasite, 5 - Smart Magnet, 6 - Micromodule Extractor, 7 - Trade Oracle, 8 - Pirate Contractor, 9 - Hyperspace Cache, 10 - Diplomatic Mask, 11 - Armor Converter, 12 - Spatial Predator, 13 - Gravitational Colossus, 14 - Dark Contract, 15 - Kamikaze, 16 - Ultrashield, 17 - Overload Reactor, 18 - Creator, 19 - Computer, 20 - Artefactorium.\r\n"
    "FullDescription=<color=0,132,15>Installation:</color> Mods\\FHD_MODS\\FHD_Artifacts\r\n"
)


def append_textdata3_slot(root, label: str):
    """Append <TextData3> tightly to Text= of all 20 artifacts in Artefacts.CustomArtefacts.*."""
    arts = [c for c in [c for c in root.children if c.name == "Artefacts"][0].children if c.name == "CustomArtefacts"][0].children
    assert len(arts) == 20, f"{label}: expected 20 artifacts, got {len(arts)}"
    for art in arts:
        found = False
        for c in art.children:
            if not c.is_block and c.name == "Text":
                val = c.value.rstrip(" ")
                if not val.endswith("<TextData3>"):
                    c.value = val + "<TextData3>"
                found = True
                break
        assert found, f"{label}/{art.name}: Text property not found!"


def audit_all_20(root, label: str):
    arts = [c for c in [c for c in root.children if c.name == "Artefacts"][0].children if c.name == "CustomArtefacts"][0].children
    assert len(arts) == 20, f"{label}: expected 20 artifacts, got {len(arts)}"
    wearable_cnt = 0
    exempt_cnt = 0
    for art in arts:
        props = {c.name: c.value for c in art.children if not c.is_block}
        blocks = {c.name: c for c in art.children if c.is_block}
        code = ""
        for bn in ("OnActCode", "OnUseCode"):
            if bn in blocks:
                code += "\n".join(c.value for c in blocks[bn].children if not c.is_block) + "\n"
        art_text = props.get("Text", "")
        assert art_text.endswith("<TextData3>"), f"{label}/{art.name}: Text does not end with <TextData3>!"
        assert not art_text.endswith(" <TextData3>"), f"{label}/{art.name}: trailing space before <TextData3>!"
        assert not re.search(r"CustomArtTextData\([^\)]*,\s*3\b", code), f"{label}/{art.name}: must not touch CustomArtTextData slot 3!"
        if art.name in dp.NO_WEAR_EXEMPT:
            assert props.get("NoWear") == "1", f"{label}/{art.name}: expected NoWear=1!"
            assert "fhdWearRace" not in code, f"{label}/{art.name}: unexpected wear code on exempt art!"
            exempt_cnt += 1
        else:
            assert "NoWear" not in props, f"{label}/{art.name}: NoWear still present!"
            for req in ("Broken", "BrokenInBattle", "BrokenInUse"):
                assert req in props and props[req].strip(), f"{label}/{art.name}: missing {req}!"
            if art.name != "FHDRocketMirror":
                assert "fhdWearTech" in code, f"{label}/{art.name}: missing Tech-scaled work wear!"
            assert "ItemIsBroken" in code, f"{label}/{art.name}: missing ItemIsBroken guard!"
            wearable_cnt += 1
    assert wearable_cnt == 16 and exempt_cnt == 4, f"{label}: counts mismatch ({wearable_cnt}/{exempt_cnt})"
    print(f"[AUDIT OK] {label}: {wearable_cnt} wearable + {exempt_cnt} NoWear=1 exempt artifacts verified!")


def main():
    os.makedirs(bfa.OUT_DIR, exist_ok=True)
    stage_dir = os.path.join(bfa.WORK_DIR, "stage_mod_08252")
    src_stage_dir = os.path.join(bfa.WORK_DIR, "stage_src_08252")
    for d in (stage_dir, src_stage_dir):
        if os.path.exists(d):
            shutil.rmtree(d)

    # 1. Build Main.txt with !ItemIsBroken guards (no FHD_SafeUninstall)
    main_txt = dp.apply_main_durability_guards(bfa.build_main_txt())
    bfa.validate_rscript_text(main_txt, "Main.txt")

    # 2. Build Rus & Eng Lang trees and apply race-dependent durability system
    rus_txt_base = bfa.build_lang_rus_txt()
    eng_txt_base = bfa.build_lang_eng_txt(rus_txt_base)

    rus_root = bfa.parse_blockpar_text(rus_txt_base)
    eng_root = bfa.parse_blockpar_text(eng_txt_base)

    dp.apply_lang_durability_system(rus_root, bfa.BPNode, lang="rus")
    dp.apply_lang_durability_system(eng_root, bfa.BPNode, lang="eng")
    bugfixes_v09.apply_bugfixes(rus_root, bfa.BPNode)
    bugfixes_v09.apply_bugfixes(eng_root, bfa.BPNode)
    append_textdata3_slot(rus_root, "Rus/Lang.dat")
    append_textdata3_slot(eng_root, "Eng/Lang.dat")

    audit_all_20(rus_root, "Rus/Lang.dat")
    audit_all_20(eng_root, "Eng/Lang.dat")

    rus_txt = dp.serialize_blockpar_text(rus_root)
    eng_txt = dp.serialize_blockpar_text(eng_root)

    # Assert zero FHD_SafeUninstall leftovers
    for label, txt in (("Main.txt", main_txt), ("Rus/Lang.txt", rus_txt), ("Eng/Lang.txt", eng_txt), ("ModuleInfo.txt", MODULE_INFO_08251)):
        for forbidden in ("FHD_SafeUninstall", "FHD_SU_", "FHD_Uninstall", "FHD ОТКЛЮЧИТЬ", "FHD Uninstall"):
            assert forbidden not in txt, f"{label}: forbidden leftover '{forbidden}' found!"

    bfa.validate_rscript_text(rus_txt, "Rus/Lang.txt")
    bfa.validate_rscript_text(eng_txt, "Eng/Lang.txt")

    # 3. Encode DATs & verify round-trip CRC32 + binary structure
    main_root = bfa.parse_blockpar_text(main_txt)
    rus_root = bfa.parse_blockpar_text(rus_txt)
    eng_root = bfa.parse_blockpar_text(eng_txt)
    main_dat = bfa.encrypt_dat_unsigned(bfa.encode_blockpar_binary(main_root))
    rus_dat = bfa.encrypt_dat_unsigned(bfa.encode_blockpar_binary(rus_root))
    eng_dat = bfa.encrypt_dat_unsigned(bfa.encode_blockpar_binary(eng_root))

    print(f"[DAT OK] Main.dat: {len(main_dat)} B (raw {bfa.verify_dat_roundtrip(main_dat)} B)")
    print(f"[DAT OK] Rus/Lang.dat: {len(rus_dat)} B (raw {bfa.verify_dat_roundtrip(rus_dat)} B)")
    print(f"[DAT OK] Eng/Lang.dat: {len(eng_dat)} B (raw {bfa.verify_dat_roundtrip(eng_dat)} B)")

    # 4. Copy baseline ready-to-install tree (including FHDNative in root)
    shutil.copytree(bfa.ORIG_MOD_ROOT, stage_dir)
    mod_dir = os.path.join(stage_dir, "Mods", "FHD_MODS", "FHD_Artifacts")
    Path(mod_dir, "CFG", "Main.dat").write_bytes(main_dat)
    Path(mod_dir, "CFG", "Rus", "Lang.dat").write_bytes(rus_dat)
    os.makedirs(os.path.join(mod_dir, "CFG", "Eng"), exist_ok=True)
    Path(mod_dir, "CFG", "Eng", "Lang.dat").write_bytes(eng_dat)
    Path(mod_dir, "ModuleInfo.txt").write_bytes(MODULE_INFO_08251.encode("cp1251"))

    # Update documentation
    doc = bfa.build_artifacts_doc().replace("0.8.25.0", VERSION)
    doc += (
        "\r\n\r\n=== Прочность и износ по расе предмета и навыку Техники (v0.9) ===\r\n"
        "16 из 20 артефактов переведены на стандартную игровую механику прочности (NoWear снят; без износа оставлены Тёмный контракт, Дипломатическая маска, Пиратский контрактор и Осколок вечности):\r\n"
        "- Отображается шкала прочности 0..100%, работает нативный боевой износ, мягкий триггерный износ -1 и ремонт на НБ/ПБ.\r\n"
        "- Скорость износа зависит от расы предмета (ItemOwner) и навыка Техники (÷ (1.0 + 0.2 × ShipSkill(ship, 2)), мин. 2%):\r\n"
        "  Малоки (0) > Пеленги (1) > Люди/Доминаторы (2,5) > Фэяне (3) > Гаальцы/Без расы (4,6).\r\n"
        "- При поломке (0%) эффекты и бонусы артефакта автоматически отключаются до ремонта.\r\n"
    )
    old_doc = os.path.join(mod_dir, "FHD_Artifacts_0.8.24.2_Документация.txt")
    if os.path.exists(old_doc):
        os.remove(old_doc)
    Path(mod_dir, f"FHD_Artifacts_{VERSION}_Документация.txt").write_text(doc, encoding="utf-8")

    # 5. Package ready-to-install ZIP
    mod_zip = os.path.join(bfa.OUT_DIR, f"FHD_Artifacts_{VERSION}(exe).zip")
    with zipfile.ZipFile(mod_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for root_p, _, files in os.walk(stage_dir):
            for fn in sorted(files):
                full = os.path.join(root_p, fn)
                rel = os.path.relpath(full, stage_dir).replace("\\", "/")
                zf.write(full, rel)

    # 6. Package GitHub-ready SOURCE ZIP (readable sources + README + .gitignore + CI workflow, 0 binaries)
    os.makedirs(os.path.join(src_stage_dir, "cfg", "rus"), exist_ok=True)
    os.makedirs(os.path.join(src_stage_dir, "cfg", "eng"), exist_ok=True)
    os.makedirs(os.path.join(src_stage_dir, "scripts"), exist_ok=True)
    os.makedirs(os.path.join(src_stage_dir, "docs"), exist_ok=True)
    os.makedirs(os.path.join(src_stage_dir, ".github", "workflows"), exist_ok=True)

    Path(src_stage_dir, "cfg", "Main.txt").write_text(main_txt, encoding="utf-8")
    Path(src_stage_dir, "cfg", "rus", "Lang.txt").write_text(rus_txt, encoding="utf-8")
    Path(src_stage_dir, "cfg", "eng", "Lang.txt").write_text(eng_txt, encoding="utf-8")
    Path(src_stage_dir, "cfg", "CacheData.txt").write_text(
        Path(bfa.DECODED_DIR, "CacheData.txt").read_text(encoding="utf-8"), encoding="utf-8"
    )
    Path(src_stage_dir, "ModuleInfo.txt").write_bytes(MODULE_INFO_08251.encode("cp1251"))
    Path(src_stage_dir, "docs", f"FHD_Artifacts_{VERSION}_Документация.txt").write_text(doc, encoding="utf-8")
    shutil.copy2(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_fhd_artifacts.py"), os.path.join(src_stage_dir, "scripts", "build_fhd_artifacts.py"))
    shutil.copy2(os.path.join(os.path.dirname(os.path.abspath(__file__)), "durability_patch.py"), os.path.join(src_stage_dir, "scripts", "durability_patch.py"))
    shutil.copy2(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bugfixes_v09.py"), os.path.join(src_stage_dir, "scripts", "bugfixes_v09.py"))
    shutil.copy2(os.path.abspath(__file__), os.path.join(src_stage_dir, "scripts", "build_v08251.py"))

    Path(src_stage_dir, ".gitignore").write_text(
        "__pycache__/\n*.pyc\n*.dat\n*.dll\n*.exe\n*.zip\ndist/\nbuild/\n",
        encoding="utf-8",
    )
    Path(src_stage_dir, ".github", "workflows", "build.yml").write_text(
        "name: Validate FHD_Artifacts Sources\n\n"
        "on:\n"
        "  push:\n"
        "  pull_request:\n\n"
        "jobs:\n"
        "  validate:\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n"
        "      - uses: actions/checkout@v4\n"
        "      - uses: actions/setup-python@v5\n"
        "        with:\n"
        "          python-version: '3.11'\n"
        "      - name: Syntax check build scripts\n"
        "        run: python3 -m py_compile scripts/*.py\n"
        "      - name: Verify ModuleInfo.txt CRLF & CP1251\n"
        "        run: |\n"
        "          python3 -c \"raw=open('ModuleInfo.txt','rb').read(); raw.decode('cp1251'); assert b'\\r\\n' in raw and b'\\n' not in raw.replace(b'\\r\\n', b'')\"\n",
        encoding="utf-8",
    )
    Path(src_stage_dir, "README.md").write_text(
        f"# FHD_Artifacts v{VERSION} (Space Rangers HD: A War Apart)\n\n"
        "Readable BlockPar sources (`cfg/`), documentation (`docs/`), and build/verification scripts (`scripts/`).\n\n"
        "## Highlights (v0.9)\n"
        "- 20 unique artifacts (Rus + Eng), including Artefactorium (20).\n"
        "- Native `ItemType=8` durability + race & Tech-scaled work-trigger wear (`-1`) across all 16 wearable artifacts (4 exempt with `NoWear=1`: Dark Contract, Diplomatic Mask, Pirate Contractor, Shard of Eternity).\n"
        "- `ItemIsBroken` guards across all wearable artifacts, `FHDAF_Manager0813`, and `Main.dat` hooks.\n"
        "- Cross-mod `<TextData3>` synergy slot appended to all 20 artifact descriptions (`CustomArtTextData(..., 3)` untouched).\n\n"
        "## Build\n"
        "```bash\n"
        "python3 scripts/build_v08251.py\n"
        "```\n",
        encoding="utf-8",
    )

    src_zip = os.path.join(bfa.OUT_DIR, f"FHD_Artifacts_{VERSION}_SOURCE.zip")
    with zipfile.ZipFile(src_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for root_p, _, files in os.walk(src_stage_dir):
            for fn in sorted(files):
                full = os.path.join(root_p, fn)
                rel = os.path.relpath(full, src_stage_dir).replace("\\", "/")
                zf.write(full, rel)

    print(f"\n[DONE] {os.path.basename(mod_zip)}: {os.path.getsize(mod_zip):,} B | SHA-256: {bfa.sha256_file(mod_zip)}")
    print(f"[DONE] {os.path.basename(src_zip)}: {os.path.getsize(src_zip):,} B | SHA-256: {bfa.sha256_file(src_zip)}")


if __name__ == "__main__":
    main()
