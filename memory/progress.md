# memory/progress.md

## 已完成
- [x] 样本识别：arm64 stripped Mach-O，`Payload/SWCampus.app/SWCampus`，101,914,144 B。
- [x] 索引构建：strings_main.txt / selcalls.tsv / stubmap.txt / addrrefs.tsv / classes.txt。
- [x] 步频数据源确认：仅 CMPedometer；`currentCadence` 选择器在整包内不存在（grep 计数 0）；`averageActivePace` 同样不存在。
- [x] 步数增量算法还原（`_startPedometerEventUpdates` + handler + `_queryPedometerDataActively`）。
- [x] 10 秒窗口 cadence 落库还原（`_saveStepCadancePerTenSeconds` → SWRunCadenceEntity）。
- [x] 步频/步幅算式还原：实时（steps/duration×60）、lap（本圈步数×60/本圈秒数；距离/步数）、总平均（totalSteps/(totalTime/60)）、图表（cadence 百分比）。
- [x] 上报字段字典解出：totalSteps / avgStepFreq / stepsPerTenSec / speedPerTenSec / queueNum / state / beginTime / endTime / stepsNum / distance / status / rrid / uuid / signature。
- [x] GPS 三级有效性过滤 + 四档滞回滑窗还原（30 m / 11-31-51-65 m / 连续 3 次）。
- [x] 分段配额判定与 avgState 四位打标还原，并与 4 条 UI 提示分支交叉验证。
- [x] 评级 reason 表与 canUpload 门禁还原。
- [x] 人脸验证链路入口与参数面还原。
- [x] 持久记录（memory/）与开发记录（docs/CHANGELOG.md）写入。

- [x] 交付文档：`README.md`（完整报告）、`.gitignore`（排除样本包与可再生成的索引）。

## 未完成（不阻塞交付，已如实标注）
- [ ] `state` 位 0x4000 的客户端写入点未定位；仅在 `buildGrade` 中被当作"正常"放过，推断为服务端回填。
- [ ] 结论文案（reason→message）的 CFString 表项解码乱码（flags 异常），改用 __cstring 中文原文。
