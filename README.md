# 运动世界校园 7.4.20 静态逆向：作弊检测与步频获取

对本仓库中的 `运动世界_7.4.20.ipa` 做主二进制静态分析，回答两个问题：

1. App 如何检测跑步作弊（哪些判据、阈值多少、谁做最终裁决）。
2. 步频从哪里来、怎么算、怎么上报。

分析对象：`Payload/SWCampus.app/SWCampus`，arm64，stripped，101,914,144 字节，加载基址 `0x100000000`。文中所有地址均为文件内虚拟地址（VA）。

---

## 结论

防作弊的设计是**客户端过滤加打标、服务端最终裁决**，客户端不做最终判定。

- **数据可信度层**：GPS 点位先过有效性闸门，剔除漂移点、跳点、时间戳伪造；步频只有计步器一个来源，没有直接读取传感器步频的通道。
- **行为合理性层**：跑步过程被切成若干分段，逐段对照服务端下发的阈值（速度上下限、步频上下限、最短时长与距离）打状态位，再由评级函数给出不达标原因，最后连同原始 10 秒窗口数据一起上传。

步频部分的关键事实：**整包不存在 `currentCadence` 选择器**（`grep -c currentCadence .agent/re/strings_main.txt` 结果为 0），步频全部由「步数 ÷ 时间」派生。想伪装步频，只能去改计步器步数或时间戳，而这两个值都有独立校验。

---

## 一、步频的获取链路

### 1.1 唯一数据源：CMPedometer

`SWRunControl._startPedometerEventUpdates` @`0x10014677c` 的执行顺序：

| 步骤 | 关键指令 | 含义 |
| --- | --- | --- |
| 幂等重启 | `bl 0x103e70c80` | 先调 `_stopPedometerEventUpdates` |
| 可用性 | `bl 0x103eff2e0` = `isStepCountingAvailable` | 不可用则走降级文案分支 |
| 起点回拨 | 常量 `0x1045dbd70` = `-300.0` | `pedometerStartDate = now - 300 s`，吞掉启动前的历史步数尾巴 |
| 恢复标记 | `bl 0x103f8c340` = `setIsResumeScenario:` | 判断是否续跑 |
| 基线清零 | `setPedometerBaseSteps:` / `setPedometerLastQuerySteps:` / `setPedometerStepsBeforePause:` | 三个基线计数器归零 |
| 订阅 | `bl 0x103fd4f40` = `startPedometerUpdatesFromDate:withHandler:` | handler 在 `0x100146b80` |
| 2 秒后补齐 | `dispatch_time(0, 0x77359400)` = 2,000,000,000 ns | `dispatch_after` 到 `0x1001471c0` 做一次补偿查询 |

`SWPedometerManger`（`0x10004b1a0` 区段）只负责全局总步数统计（`CMPedometer` 加 `CMMotionActivityManager`），与跑步记录的步频链路彼此独立。

### 1.2 步数增量算法

事件回调外层 `0x100146b80` 检查 error，正常时把内层 block 投递到操作队列；内层 `0x100146d54` 先读 `runStatus`，**只有 `runStatus == 2`（跑步中）才处理**，暂停与结束状态的回调直接丢弃。

增量算法：

1. 取 `pedometerBaseSteps` 与 `pedometerLastQuerySteps`。
2. 若 `baseSteps < 回调 numberOfSteps`，说明有新步，把 `numberOfSteps` 写回基线。
3. 否则计算 `增量 = baseSteps - lastQuerySteps`，`< 1` 丢弃，有效增量累加到 `rawData.steps`。

主动轮询 `_queryPedometerDataActively` @`0x100147ea8` 是第二条通道：`runStatus != 2` 直接返回；距上次查询不足 2 秒就跳过（`fmov d0,2.0; fcmp d8,d0; b.mi`），满足条件才发 `queryPedometerDataFromDate:toDate:withHandler:`，回调里 `numberSteps - lastQuerySteps` 为负则丢弃。

### 1.3 每秒 tick 到 10 秒落库

```
_timerTick @0x100145748            dispatch_source 1 秒周期（0x3b9aca00 ns），runStatus==2 门禁
  → timerTickedWithDuration:        rawData 累加
  → rawDataUpdatePerSecond @0x10023babc
      → 每 10 次 tick 触发一次      0xCCCCCCCD 魔数除 10
      → _saveStepCadancePerTenSeconds @0x10023bde4
```

`_saveStepCadancePerTenSeconds` 写入的实体：

| 字段 | 值 |
| --- | --- |
| `recordId` | 当前跑步记录 |
| `beginTime` | `now - 10000 ms`（`mov x9,-0x2710`） |
| `endTime` | `now`（毫秒时间戳） |
| `stepsNum` | `rawData.steps - tempSteps`，负数钳 0（`bic w23,w22,w22,asr 31`） |
| `distance` | 0.0 |
| `queueNo` / `status` | 队列号 / 分段状态（`saveSteps:distance:fromDate:toToDate:` 里补写） |

这批 `SWRunCadenceEntity` 挂在 `record.cadences`（`RLMArray`）上，是后续所有步频统计的原始素材。

### 1.4 四个步频与步幅算式

| 用途 | 位置 | 算式 |
| --- | --- | --- |
| 实时步频 | `SWRunningMapController._handleUpdateRawDataEvent:` @`0x100172dbc` | `steps × 60 / duration` |
| 单圈步频 | `_checkAndSaveLapWithLocation:…` @`0x1000d3770` | `本圈步数 × 60 / 本圈秒数` |
| 单圈步幅 | 同上 | `本圈距离 / 本圈步数` |
| 总平均步频 | `_buildStepAndSpeedInfo:` @`0x10027dfe8` | `totalSteps / (totalTime / 60)`，常量 `0x404e000000000000` = 60.0 |
| 图表百分比 | `_processStepFreqAndStrideFromCadences:` @`0x1002260b8` | `单段步数 / 总步数 × 100` |

单圈计算有一处细节：圈边界跨段时按时间占比折算步数（`fmul d2,d1,d2; fdiv d13,d2,d12`），再四舍五入（`fmadd d3,d3,d0,0.5` 后 `fcvtzs`），不是简单取整。

---

## 二、作弊检测的八道关卡

### 2.1 第一道：GPS 单点有效性

`fillterInvalidLocationWithPreviousLocation:currentLocation:callback:` @`0x10002068c` 依次调用三个判断，任一命中就丢弃该点：

| 判断 | 函数 | 规则 |
| --- | --- | --- |
| 坐标与时间合法性 | `_isLocationInvalid:` @`0x100020598` | 坐标无效、纬度或经度绝对值 `< 1`、时间戳与当前时刻偏差 `> 1 s` 均判无效（`fcmp d0,1.0; cset w21,gt`） |
| 采样过密 | `_locationTimestampTooCloseBetween:andLocation:` @`0x10002065c` | 两点时间差 `< 0.1 s` 视为过近 |
| 位移过小 | `_allowDistanceFromLocation:toLocation:` @`0x1000204dc` | `distanceFilter <= 1e-06` 或为 inf 时放行，否则要求两点距离 `>= distanceFilter` |

时间戳 ±1 秒这条直接封死了回放历史轨迹和改系统时间两类做法。

### 2.2 第二道：精度滞回滑窗

`SWValidPointDetector.surveyLocation:` @`0x100128de8`：

- `good = (平滑精度 <= 30.0 m)`，30.0 是硬阈值。
- 平滑精度 `>= 65.0 m` 直接判无效出局（`ldr d0,[x8,0xa40]` = 65.0，`fcmp d8,d0; b.ge`）。
- 有效档位表 `[11, 31, 51, 65]`（int32 表 @`0x1045dbcf0`），用实例字段 `[x20+8]` 做档位索引。
- 升档：当前精度 `< 表[档位]` 时计数清零；否则计数加一，连续 2 次以上置标志，档位加一并封顶在 2。
- 降档：档位 `>= 1` 且精度 `< 表[档位-1]` 时降一档。
- `_isAccuracyValid:` @`0x100128d54` 另外要求**连续 3 次精度 `<= 65 m`** 才放行（`ldr w8,[x0,0x20]; add w9,w8,1; cmp w8,2; b.ge`）。

滞回机制专门对付精度忽好忽坏的模拟定位：单点精度好看不够，需要连续稳定。

### 2.3 第三道：分段配额判定

`SWRunSegmentAnalyzer._runDataQuotaWithStepCadence:avgSpeed:duration:force:` @`0x100136f78`：

- 入口有一条 5.0 的早退比较：`fmov d0,5.0; fcmp d1,d0; b.ls` 命中即返回 0，该分段不打任何标。
- 从 `runRule` 取四个阈值 `stepBottom`、`stepTop`、`speedTop`、`speedBottom`，以及 `timeInterval`（`add w8,w0,w0,lsr 31; asr w8,8,1` 整除 2）。
- 动态放宽：若 `timeInterval/2 < avgSpeed`，则 `stepTop × 1.3`、`stepBottom × 0.7`、`speedTop × 0.7`、`speedBottom × 1.3`（常量 `0x1045dbd10` = 1.3、`0x1045db720` = 0.7）。速度越快的分段，允许的步频区间越宽。
- 返回值就是分段状态位：条件成立时 `(0x20000 | (超速判定 << 8))`，否则只可能是 `0x100` 或 0。

调用点在 `_analysisWithRecordID:force:rawData:commit:rollback:` @`0x100135c54` 的 `0x100136198`，结果通过 `setState:` @`0x100136210` 写进分段实体。同一函数累计 `invalidDuration`、`invalidDistance`（`fsub` 后 `fcsel ..., mi` 钳零）与 `queueNo` 自增。

### 2.4 第四道：实时状态打标

`SWRunControl._sendRawDataUpdateEvent` @`0x10014650c`，先判断 `isSegmentAnalysisEnabled`，关闭时 `avgState = 0`、全部判定跳过。开启后四个位独立可叠加：

| 位 | 条件 | 指令证据 |
| --- | --- | --- |
| `0x100` 超速 | `avgSpeed > speedTop` | `fcmp d8,d0; b.pl` 否则 `mov w22,0x100` |
| `0x200` 过慢 | `avgSpeed < speedBottom` | `mov w8,0x200; csel x22,xzr,x8,le` |
| `0x10000` 步频过高 | `stepTop >= 1` 且 `avgStepRate > stepTop` | `orr x22,x22,0x10000` |
| `0x20000` 步频不足 | `avgStepRate < stepBottom` | `orr x8,x22,0x20000; csel` |

这四位在 UI 层一一对应四条提示分支（`_handleUpdateRawDataEvent:` @`0x100172dbc` 里 `tbnz w0,8` / `tbnz w0,9` / `tbnz w0,0x10` / `tbnz w0,0x11`），可作为语义的交叉验证。

### 2.5 第五道：评级与上传门禁

`SWRunGradeReviewSequenceImpl.reasonForIncompletion:` @`0x100115344` 按固定顺序判定：

| reason | 条件 | 后续 |
| --- | --- | --- |
| 7 | `getRunDuration < 30 s` | `canUpload` 返回 NO，**唯一禁止上传的 reason** |
| 9 | `didEndPointUpToStandard == NO` | 允许上传 |
| 1 | `isRunDistanceEligible == NO`（`getRunDistance < minDistance`） | 允许上传 |
| 10 | `isRunDurationEligible == NO`（`getRunDuration < minRunTime`） | 允许上传 |
| 0 | 全部通过 | — |

`canUpload` @`0x1001159bc` 的实现就是 `cmp x0,7; cset w0,ne`。

### 2.6 第六道：上报前的数据修补

`_processSegmentDataArray` @`0x10027acc0` 在组装上传数据时先扫一遍所有分段：

- 若任一分段 `avgStep > 0`（存在步频数据），对所有 `avgStep == 0` 的分段用 `rule.stepBottom` 填充，并把状态位里的 `0x20000`（步频不足）清掉（`and x2,x0,0xfffffffffffdffff`）。
- 若全部分段都没有步频数据，只做原样拷贝。

也就是说客户端在上报前会把零步频分段修饰成「刚好达到最低步频且无异常标记」。服务端拿到的分段数据在这一点上经过客户端处理，只有 `stepsPerTenSec` 数组里的原始 10 秒步数还保留真实痕迹。

### 2.7 第七道：服务端裁决入口

`SWRunGradeBuilder.buildGrade` @`0x1002798a8` 筛出异常分段返回给上层：

- `state == 0`、`state == 0x200`、`state == 0x4000` 视为正常，不收集。
- 其余（含 `0x100`、`0x10000`、`0x20000` 及组合）`addObject` 进异常数组。

`intervalStepModel == 1` 的学校走另一条分支：`avgSpeed < speedStandard × 0.5333`（`0x8889/0x8888` 魔数）才记异常。

分段实体的 `isPass` 在分析阶段被统一置为 `NO`（`setStatus:2` 加 `setIsPass:0`），最终结论由服务端回写。

### 2.8 第八道：人脸验证与设备侧上报

人脸链路入口 `_performUploadWithFaceCheckIfNeeded:conclusion:data:successBlock:` @`0x1001797f0`，核心 `_performFaceVerificationWithCountdownTime:runCtl:conclusion:data:successBlock:` @`0x1001796d8`，参数面包含 `enableAlipayFaceVerification`、`hasAlipayIdentity`、`countdownTime`、`verificationStatus`、`needAlipayFaceVerification`。界面文案直接写明后果：3 次验证失败或倒计时结束未完成，成绩判为不达标。

设备侧只有越狱检测，且只上报不拦截：

- `SWDevice.isStatJailBreak` @`0x100086158`：`dladdr` 主镜像后 `strncmp(info.dli_fname, "/usr/lib/system/libsystem_kernel.dylib", 38)`，命中说明主镜像被替换；再 `stat("/Applications/Cydia.app")`。
- 结果字段 `didJailbreak` 只出现在 `_fillFullHeaders` @`0x1000dfa7c` 与 `managerHeadDict` @`0x1002841e0` 两处，随请求头上报。

**没有模拟定位检测**：全量字符串检索只命中第三方 SDK 的 `isSimulator` / `adgain_isSimulator` / `adsy_isSimulator`，没有 `CLLocation.sourceInformation` 相关 selector。反模拟定位完全依赖 2.1 与 2.2 的坐标与精度判定。

---

## 三、状态位与不达标原因速查

| 状态位 | 含义 | 判定来源 |
| --- | --- | --- |
| `0x100` | 超速（步频过高共用此位） | 实时打标 / 分段配额 |
| `0x200` | 过慢 | 实时打标 |
| `0x4000` | `buildGrade` 视为正常，客户端未发现写入点 | 推断为服务端回填 |
| `0x10000` | 步频过高 | 实时打标 |
| `0x20000` | 步频不足 | 实时打标 / 分段配额（上报前会被清理） |

| reason | 含义 |
| --- | --- |
| 0 | 通过 |
| 1 | 距离不达标 |
| 7 | 时长不足 30 秒，禁止上传 |
| 9 | 终点不在规定点位 |
| 10 | 时长不达学校要求 |

---

## 四、上报字段

`_buildStepAndSpeedInfo:` @`0x10027dfe8` 组装的上报字典（键均从 `__cfstring` 解出）：

| 键 | 来源 |
| --- | --- |
| `totalSteps` | `cadences` 中 `status == 0` 的 `stepsNum` 累加（`reduce:body:`） |
| `avgStepFreq` | `totalSteps / (totalTime / 60)`，取整 |
| `stepsPerTenSec` | `cadences` 逐条 `map:` 成 5 键字典：`beginTime`、`endTime`、`stepsNum`、`queueNum`、`state` |
| `speedPerTenSec` | 同结构，第三键换成 `distance`，按 `%.2f` 格式化成字符串 |
| `rrid` / `uuid` / `signature` | 记录标识与请求签名 |

请求头另含 `UUID`、`deviceName`、`systemVersion`、`IDFA`、`logicResolution`、`screenResolution`、`CPUType`、`version`、`didJailbreak`、`installDate`、`uid`、`token`、`date`，末尾走 `signObject:suffix:` 签名。

`stepFreqJson` 是详情页图表解析用的本地字符串（`SWRunDetailLocalImpl._processStepFreqForChart`），不参与上报。

---

## 五、证据地址索引

| 目标 | VA |
| --- | --- |
| 计步器订阅 | `0x10014677c` |
| 步数回调 handler | `0x100146b80` / `0x100146d54` |
| 主动轮询 | `0x100147ea8` |
| 秒级 tick | `0x100145748` |
| 10 秒落库 | `0x10023bde4` |
| 实体构造 block | `0x10023bfa0` |
| GPS 三级过滤 | `0x1000204dc` / `0x100020598` / `0x10002065c` / `0x10002068c` |
| 精度滞回 | `0x100128de8` / `0x100128d54` |
| 分段配额 | `0x100136f78` |
| 实时打标 | `0x10014650c` |
| 单圈步频 | `0x1000d3770` |
| 评级 | `0x100115344` / `0x1001159bc` |
| 上报修补 | `0x10027acc0` |
| 异常分段收集 | `0x1002798a8` |
| 上报字典 | `0x10027dfe8` |
| 越狱检测 | `0x100086158` |
| 请求头组装 | `0x1000dfa7c` |

---

## 六、复现方式

### 6.1 环境

- radare2（反汇编、段表），Python 3（自写 Mach-O 解析与立即数扫描）。
- 无需越狱设备，全部结论来自静态分析。

### 6.2 常用命令

```bash
BIN=Payload/SWCampus.app/SWCampus

# 反汇编
r2 -q -e scr.color=0 -c "pd 60 @ 0x10014677c" "$BIN"

# 段表
r2 -q -c "iSS~!" "$BIN"

# 解 CFString（按段表映射）
python3 .agent/re/cf6.py 0x104e7d138 0x104e7d238

# 某 selector 的全部调用点
awk -F'\t' '$2=="setState:"{print $1"\t"$4}' .agent/re/selcalls.tsv

# 某函数内调用了哪些 selector
awk -F'\t' '$4 ~ /_runDataQuotaWithStepCadence/ {print $1"\t"$2}' .agent/re/selcalls.tsv
```

### 6.3 三个坑

1. r2 的 `adrp + add` 显示地址要自行相加：`adrp x8, 0x104e81000` 配 `add x8, x8, 0xf58` 的真实目标是 `0x104e81f58`。
2. CFString 必须按**段表**解析，不能按节表，大量字符串指针落在 `__DATA.__data`。本二进制 CFString 的 flags 恒为 `0x7c8`，按 UTF-8 分支解码。
3. `axt` 在本二进制不可用（无 `LC_DYLD_CHAINED_FIXUPS`，r2 提示 relocs 未应用），查引用改用 `.agent/re/selcalls.tsv` 与 `.agent/re/stubmap.txt`。

更多记录见 `memory/`：[`memory/agents.md`](memory/agents.md)、[`memory/plan.md`](memory/plan.md)、[`memory/progress.md`](memory/progress.md)、[`memory/verify.md`](memory/verify.md)、[`memory/gotchas.md`](memory/gotchas.md)。

---

## 七、验证边界

- 全部结论为静态指令级分析，未做动态运行验证（没有可用的越狱设备）。每条判定都落到具体比较指令与常量，但没有在真机抓包核对实际字段值。
- `state` 位 `0x4000` 的客户端写入点未定位，只在 `buildGrade` 里被当作正常放过，推断由服务端回填。
- reason 到 message 的 CFString 表项解码出乱码（该处 flags 异常），中文文案改由 `__cstring` 取原文。
- `_runDataQuotaWithStepCadence:` 入口 5.0 早退门的确切业务含义按传参推断，可观察到的事实是：命中该门的分段不产生任何状态位。
