# memory/plan.md

## 分析计划（纵向切片）

1. **样本与符号面**：确认架构、是否 stripped、抽取 __cstring / __objc_methname / 类列表，建立 selector 调用索引（`selcalls.tsv`）与 stub 映射（`stubmap.txt`）。
2. **步频数据源切片**：定位 pedometer 相关类（SWRunControl / SWPedometerManger），确认唯一数据源（CMPedometer），确认是否存在 `currentCadence` 直读。
3. **步数增量与落库切片**：handler 增量算法 → 每秒 `rawDataUpdatePerSecond` → 每 10 秒 cadence 实体写 Realm。
4. **步频数值派生切片**：实时步频、lap 步频/步幅、总平均步频、10 秒窗口数组，各自算式逐一还原。
5. **作弊检测切片一：GPS 有效性**：SWLocationManager 三级过滤 + SWValidPointDetector 四档滞回滑窗 + 精度阈值。
6. **作弊检测切片二：分段配额与打标位**：`_runDataQuotaWithStepCadence:` 阈值放宽规则、`avgState` 四位语义、UI 提示分支一一对应。
7. **作弊检测切片三：评级与门禁**：reason 0/1/7/9/10 判定顺序、`canUpload` 只拦 reason 7、`isPass` 客户端统一置否。
8. **作弊检测切片四：人脸验证与上报**：刷脸链路入口与参数、请求头字段（含 didJailbreak）、obsData 上报字典键。
9. **交叉复核**：`buildGrade` / `_processSegmentDataArray` 的服务端裁决假设、0x4000 位来源。

## 设计取舍
- 不做动态插桩：样本非越狱环境可运行，且关键判定均为纯函数式阈值比较，静态可还原。
- 地址即证据：所有结论落到 VA 与指令，不依赖符号名（二进制 stripped，只有 Objective-C selector 与少量 Swift mangled name 可读）。
