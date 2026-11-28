# memory/verify.md

## 完成标准
1. 每条结论都能指向具体函数 VA 与至少一条关键指令（常量、比较、selector 调用）。
2. 同一语义至少两处独立证据（例：avgState 的 0x100 位同时由 `_sendRawDataUpdateEvent` 的置位逻辑与 `_handleUpdateRawDataEvent` 的 UI 分支证明）。
3. 反向命题必须显式排除并说明排查方式（例：`currentCadence` 不存在 → 全量 selector 检索计数为 0）。
4. 口径区分：客户端本地判定 / 客户端上报字段 / 服务端裁决，三者不得混为一谈。

## 已执行的检查
- selector 全量检索：`grep -c currentCadence .agent/re/strings_main.txt` = 0。
- 常量引用定位：自写 ARM64 `adrp`+`ldr dN` 扫描，65.0 命中 3 处（1 处 UI，2 处 SWValidPointDetector），确认无第四处隐藏判据。
- 打标位交叉验证：`_sendRawDataUpdateEvent`（置位）与 `_handleUpdateRawDataEvent`（提示分支）双向对齐 0x100 / 0x200 / 0x10000 / 0x20000。
- 上报字典键：逐键从 `__cfstring` 解码并与 `setObject:forKeyedSubscript:` 的寄存器值对应。
- 未执行：动态运行验证（无越狱设备），已在报告中说明验证边界为静态指令级。
