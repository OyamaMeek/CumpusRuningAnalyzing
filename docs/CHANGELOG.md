# 开发记录

## [2026-11-28 23:40] 运动世界校园 7.4.20 作弊检测与步频获取静态逆向

- **需求/问题描述**：
  > 分析一下这个 app 是如何检测作弊的（以及步频是怎么获取的）

- **实际实现的功能与改动**：
  - 建立静态分析索引：`.agent/re/strings_main.txt`（__cstring 全量）、`.agent/re/selcalls.tsv`（selector 调用索引）、`.agent/re/stubmap.txt`（stub→selector）、`.agent/re/addrrefs.tsv`（地址引用）、`.agent/re/classes.txt`。
  - 还原步频获取链路：CMPedometer 事件订阅加主动轮询 → 步数增量 → 每秒 `rawDataUpdatePerSecond` → 每 10 秒 `_saveStepCadancePerTenSeconds` 写 Realm；确认整包不存在 `currentCadence` 选择器，步频全部由步数与时长派生。
  - 还原作弊检测链路：GPS 三级有效性过滤加四档滞回滑窗（30 m、11/31/51/65 m、连续 3 次）→ 分段配额判定与 `avgState` 四位打标（0x100、0x200、0x10000、0x20000）→ 评级 reason（0、1、7、9、10）→ 人脸验证 → `isPass` 客户端统一置否由服务端裁决。
  - 解出上报字典键：`totalSteps`、`avgStepFreq`、`stepsPerTenSec`、`speedPerTenSec`、`queueNum`、`state`、`beginTime`、`endTime`、`stepsNum`、`distance`、`status`、`rrid`、`uuid`、`signature`；请求头含 `didJailbreak`。
  - 写入持久记录 `memory/agents.md`、`memory/plan.md`、`memory/progress.md`、`memory/verify.md`、`memory/gotchas.md`。
  - [测试/验证]：静态指令级验证，未做动态运行验证（无越狱设备），报告中已标注验证边界；`currentCadence` 反向命题经全量 selector 检索计数为 0 排除；65.0 常量经 `adrp` 加 `ldr` 全量扫描确认仅 3 处引用。

- **涉及文件**：
  - `memory/agents.md` (+45)
  - `memory/plan.md` (+28)
  - `memory/progress.md` (+30)
  - `memory/verify.md` (+18)
  - `memory/gotchas.md` (+18)
  - `docs/CHANGELOG.md` (+50)
  - `.agent/re/*.py`（分析脚本，共 30 余个）

- **Git 提交**：`7477441 docs: 添加运动世界校园 7.4.20 作弊检测与步频获取分析报告`（哈希补记于 `2214fa5`）

---

## [2026-11-28 23:44] 分析报告写入 README 并推送仓库

- **需求/问题描述**：
  > 写到 README
  > 然后推送

- **实际实现的功能与改动**：
  - 新建 `README.md`，把完整分析报告整理为可独立阅读的文档：结论、步频获取链路（数据源、增量算法、每秒 tick 到 10 秒落库、四个步频与步幅算式）、作弊检测八道关卡、状态位与不达标原因速查表、上报字段、证据地址索引、复现方式与三个工具坑、验证边界。
  - 新建 `.gitignore`，排除样本包（`Payload/`、`*.ipa`）与可重新生成的索引中间产物（`.agent/re/*.tsv`、`.agent/re/*.txt`），保留分析脚本。
  - [测试/验证]：README 中引用的地址、常量、selector 均取自此前已复核的指令级结论；`README.md` 与 `memory/` 内的相对链接逐条核对存在性。

- **涉及文件**：
  - `README.md` (+263)
  - `.gitignore` (+8)
  - `docs/CHANGELOG.md` (+40 / -2)
  - `memory/progress.md`（更新交付状态）

- **Git 提交**：`2214fa5 docs: 补记分析报告提交哈希`

---
