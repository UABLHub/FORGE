"""Critical release blockers from the ChatGPT review (2026-12-26).

1. Privacy levels off in the shipped workbook. The native build sets wb.Queries.FastCombine = True so
   its own refresh works, and nothing switched it back. The RC87, RC88 and RC89 .xlsm files all have
   FirewallEnabled=false in their DataMashup permissions (verified 2026-12-27). The build may keep
   FastCombine on while it works, but it now turns it off before saving.
2. No macro-free deliverable. The build always saves .xlsm with VBA. Prod blocks macros, so the
   build now also saves a macro-free *_PROD.xlsx copy (FileFormat 51) of the finished workbook. That
   is the only file meant for prod; the .xlsm stays on Dev.
3. Both files are checked by reading the saved package: FirewallEnabled from the DataMashup
   permissions, and vbaProject.bin presence. A missing, macro-bearing or privacy-off release file is
   a release blocker.
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")


def sub(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f"anchor count {n} != {count}: {old[:90]!r}")
    s = s.replace(old, new)


# Package reader for the stored privacy flag.
sub("def validate_native_pq_package(workbook_path: Path, required_outputs: Dict[str, Tuple[str, str]]) -> Dict[str, Any]:",
    '''def datamashup_firewall_enabled(workbook_path: Path) -> Optional[bool]:
    """Read FirewallEnabled from the DataMashup permissions saved in a workbook (None if absent)."""
    import base64 as _b64
    import struct as _struct
    try:
        with zipfile.ZipFile(workbook_path, 'r') as z:
            for n in z.namelist():
                if not (n.startswith('customXml/item') and n.endswith('.xml')) or 'Props' in n:
                    continue
                raw = z.read(n)
                txt = raw.decode('utf-16') if raw[:2] in (b'\\xff\\xfe', b'\\xfe\\xff') else raw.decode('utf-8', 'ignore')
                m = re.search(r'<DataMashup[^>]*>(.*?)</DataMashup>', txt, re.S)
                if not m:
                    continue
                b = _b64.b64decode(m.group(1))
                _ver, plen = _struct.unpack('<ii', b[:8])
                off = 8 + plen
                permlen = _struct.unpack('<i', b[off:off + 4])[0]
                perm = b[off + 4:off + 4 + permlen].decode('utf-8', 'ignore')
                fm = re.search(r'<FirewallEnabled>(true|false)</FirewallEnabled>', perm)
                return None if not fm else fm.group(1) == 'true'
    except Exception:
        return None
    return None


def release_package_check(workbook_path: Path) -> Dict[str, Any]:
    """Prod deliverable rules: file exists, no VBA project, privacy firewall on."""
    out: Dict[str, Any] = {'path': str(workbook_path), 'exists': Path(workbook_path).exists()}
    if not out['exists']:
        out['ok'] = False
        return out
    with zipfile.ZipFile(workbook_path, 'r') as z:
        names = set(z.namelist())
    out['has_vba'] = 'xl/vbaProject.bin' in names
    out['has_connections'] = 'xl/connections.xml' in names
    out['firewall_enabled'] = datamashup_firewall_enabled(Path(workbook_path))
    out['ok'] = bool(not out['has_vba'] and out['has_connections'] and out['firewall_enabled'] is True)
    return out


def validate_native_pq_package(workbook_path: Path, required_outputs: Dict[str, Tuple[str, str]]) -> Dict[str, Any]:''')

# Turn privacy back on, save the Dev .xlsm, then save the macro-free prod copy.
sub("""        xlsm_path = xlsx_path.with_suffix('.xlsm')
        mark('SAVE_AS_XLSM_BEGIN', xlsm=str(xlsm_path))
        wb.SaveAs(str(xlsm_path), FileFormat=52)
        wb.Save()
        mark('SAVE_AS_XLSM_DONE', xlsm=str(xlsm_path))
        wb.Close(SaveChanges=True)
        wb = None
""", """        try:
            wb.Queries.FastCombine = False
            mark('PRIVACY_LEVELS_ON_BEFORE_SAVE')
        except Exception as exc:
            mark('PRIVACY_LEVELS_ON_FAILED', error=str(exc)[:200])
        xlsm_path = xlsx_path.with_suffix('.xlsm')
        mark('SAVE_AS_XLSM_BEGIN', xlsm=str(xlsm_path))
        wb.SaveAs(str(xlsm_path), FileFormat=52)
        wb.Save()
        mark('SAVE_AS_XLSM_DONE', xlsm=str(xlsm_path))
        release_path = xlsx_path.with_name(xlsx_path.stem.replace('_STATIC-FALLBACK', '') + '_PROD.xlsx')
        try:
            mark('SAVE_AS_RELEASE_XLSX_BEGIN', release=str(release_path))
            excel.DisplayAlerts = False
            if release_path.exists():
                release_path.unlink()
            wb.SaveAs(str(release_path), FileFormat=51)
            mark('SAVE_AS_RELEASE_XLSX_DONE', release=str(release_path))
        except Exception as exc:
            result['release_xlsx_error'] = str(exc)[:300]
            mark('SAVE_AS_RELEASE_XLSX_FAILED', error=str(exc)[:200])
        wb.Close(SaveChanges=False)
        wb = None
""")

# Record both package checks in the native result.
sub("""            'native_pq_package_gate': native_pq_gate,
        })
        mark('NATIVE_PACKAGE_PASS', xlsm=str(xlsm_path))""",
    """            'native_pq_package_gate': native_pq_gate,
            'xlsm_firewall_enabled': datamashup_firewall_enabled(xlsm_path),
            'release_package': release_package_check(release_path),
        })
        mark('NATIVE_PACKAGE_PASS', xlsm=str(xlsm_path))""")

# The helper builds in a temp folder and the wrapper copies only the .xlsm out. Copy the prod .xlsx
# beside the final .xlsm and re-check it there, so the gate judges the delivered file.
sub("""        res['xlsm'] = str(final_xlsm)
        res['copied_from_temp_xlsm'] = str(temp_xlsm)
""", """        res['xlsm'] = str(final_xlsm)
        res['copied_from_temp_xlsm'] = str(temp_xlsm)
        temp_release = Path((res.get('release_package') or {}).get('path', ''))
        if temp_release.name and temp_release.exists():
            final_release = final_xlsm.with_name(final_xlsm.stem + '_PROD.xlsx')
            shutil.copy2(temp_release, final_release)
            res['release_package'] = release_package_check(final_release)
        else:
            res['release_package'] = {'path': str(temp_release), 'exists': False, 'ok': False}
""")

# Release gate.
sub("""    if not com_result.get('success'):
        release_blockers.append("native_build_not_certified")
""", """    if not com_result.get('success'):
        release_blockers.append("native_build_not_certified")
    elif not (com_result.get('release_package') or {}).get('ok'):
        release_blockers.append("prod_release_xlsx_not_macro_free_privacy_on")
""")

sub('    checks["cf_fallback_anchored_on_first_data_cell"] = ',
    '    checks["shipped_workbook_privacy_levels_on"] = "wb.Queries.FastCombine = False" in inspect.getsource(_excel_com_embed_inline)\n'
    '    checks["macro_free_prod_release_saved"] = "FileFormat=51" in inspect.getsource(_excel_com_embed_inline)\n'
    '    checks["cf_fallback_anchored_on_first_data_cell"] = ')

p.write_text(s, encoding="utf-8")
print("a13 applied")
