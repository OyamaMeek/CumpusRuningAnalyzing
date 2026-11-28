# memory/agents.md

## 目标
对 iOS App「运动世界校园」7.4.20 做静态逆向。本仓库不是 App 源码工程，只存放分析产物：

- `运动世界_7.4.20.ipa`（168 MB，原始包）
- `Payload/SWCampus.app/SWCampus`（arm64，stripped，101,914,144 字节，基址 0x100000000）
- `.agent/re/`（自建分析脚本与中间索引）
- `memory/`、`docs/`（本分析过程的持久记录）

## 使用的工具
- **radare2**（`r2 -q -e scr.color=0 -c "pd N @ 0x..."`）：反汇编、段表（`iSS~!`）。
  已知限制：本二进制无 LC_DYLD_CHAINED_FIXUPS，"HINT: Relocs not applied"，因此 `axt` 不可用、`Cs`/`ps` 读 __cfstring 全部返回 0xffffffff。
- **Python 3 + struct**：自行解析 Mach-O 段表、__cstring、__const 双精度常量、CFString 结构、ARM64 立即数扫描。
- grep / awk：在 `.agent/re/selcalls.tsv`（36 MB，selector 调用索引）、`.agent/re/stubmap.txt`（1.8 MB，stub→selector）、`.agent/re/strings_main.txt`（10.9 MB，__cstring 全量串）中检索。

## 自建脚本（`.agent/re/`）
| 脚本 | 作用 |
| --- | --- |
| `extract_strings.py` / `filter_strings.py` | 从 Mach-O 抽 __cstring 到 strings_main.txt |
| `build_names.py` / `build_calls.py` / `idx.py` | 生成 selcalls.tsv、stubmap.txt、addrrefs.tsv |
| `sel_xref.py` / `fncalls.py` / `list_sel.py` | 按 selector 查调用点 |
| `cf6.py` | **唯一可用的 CFString 解码器**（按段表映射 + flags 判 UTF-16） |
| `dec.py` | 解码 ARM64 逻辑/算术立即数指令 |
| `const_scan.py` | 扫 __const 段双精度常量；`scan_movz.py`/`scan_bits.py`/`scan_bit14.py`/`scan_tb.py` 扫 __text 立即数与 TBZ 位号 |
| `dump_region.py` / `region.py` | 按段/节表抽取某区间字符串 |
| `fixup.py` | 解析 LC_DYLD_CHAINED_FIXUPS（本二进制为空） |

## 结论
纯静态分析即可回答"如何检测作弊""步频如何获取"，无需越狱设备或动态调试。全部结论均由指令级证据支撑，地址均为文件内 VA。
