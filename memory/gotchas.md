# memory/gotchas.md

1. **r2 的 `adrp + add` 显示地址不可直接拼接**：`adrp x8, 0x104e81000; add x8, x8, 0xf58` 的真实目标是 0x104e81f58，不是 0x104e810f58。adrp 目标是 4 KB 对齐页，add 立即数 ≤ 0xFFF，必须相加得到完整 VA。
2. **CFString 必须按段表（segment）解析，不能按节表（section）**：大量 ptr 落在 __DATA.__data，不在任何 section 内。段表：__TEXT 0x100000000/0x0/0x4cac000；__DATA_CONST 0x104cac000/0x4cac000/0x320000；__DATA 0x104fcc000/0x4fcc000/0xf48000；__LINKEDIT 0x105f14000/0x59f4000/0x740000。本二进制 CFString flags 实测恒为 0x7c8（不是 0x10），走 UTF-8 分支正确。
3. **r2 的 `Cs`/`ps` 读不了 __cfstring**（返回全 f），`axt` 因 "HINT: Relocs not applied" 不可用。查调用点只能用 `.agent/re/selcalls.tsv`（`awk -F'\t' '$2=="<sel>"'`）与 `.agent/re/stubmap.txt`（不是 .tsv）。
4. **查函数体调用了哪些 selector**：`awk -F'\t' '$4 ~ /_函数名/'`；查 selector 全部调用点：`awk -F'\t' '$2 ~ /^(a|b)$/'`。
5. **结论文案不要走 CFString**：reason→message 表项解码出乱码，直接用 `strings_main.txt` 的 __cstring 中文原文。
6. **`pd N` 会跨函数边界连读**，用 `head -N` 截断并过滤 `HINT|try\.`。
7. **selcalls.tsv 的一条记录是"此处调用了该 selector"**，字段 3/4 是所在函数地址/名，不是 callee 地址；判断实际 callee 要回到反汇编看 `bl` 目标再查 stubmap。
8. **不要用 `magic` 数字直觉**：如 0xCCCCCCCD/0x8889 是除法/乘法魔数，需还原为 `/10`、`×0.5333` 后再解释语义。
