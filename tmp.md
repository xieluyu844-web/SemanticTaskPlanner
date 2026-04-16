# 怎么把代码改得更有“真实工程味”

## 改造目标

- 注释改成真实会写的注释。
- 删掉解释表面代码动作的注释。
- 保留“为什么这样做”的注释。
- 删掉独立模块之间多余的隔行。
- 变量命名更像真实开发，不追求全部特别正式。
- 局部变量名更贴近上下文。
- 避免一眼 AI 味很重的“完整描述式命名”。

可以从“代码在真实线上环境里会遇到脏输入、异常状态、上下游不稳定”这个角度去改。不是故意做旧，而是把代码从“能跑”改成“能维护”。

下面我用几个很常见的改法讲清楚。

## 1. Early Return：先处理异常和边界，减少嵌套

AI 写的代码常见问题是层层 `if` 包起来，像这样：

```python
def build_user_name(user):
    if user is not None:
        if "profile" in user:
            if user["profile"] is not None:
                if "name" in user["profile"]:
                    name = user["profile"]["name"]
                    if name:
                        return name.strip()
    return "Unknown"
```

更自然一点：

```python
def build_user_name(user):
    if not user:
        return "Unknown"

    profile = user.get("profile")
    if not profile:
        return "Unknown"

    name = profile.get("name")
    if not name:
        return "Unknown"

    return name.strip()
```

这里的变化有几个：

- 先把不成立的情况提前返回。
- 主逻辑留在最下面，一眼能看到。
- 少嵌套两三层，可维护性更高。

这种写法很像真实项目里后期重构过的代码。

## 2. 合理兜底：不要只处理“理想输入”

AI 常按题目假设输入总是干净的，真实工程里一般会补兜底。

原来：

```javascript
function getPriceText(product) {
  return `¥${product.price.toFixed(2)}`;
}
```

更稳一点：

```javascript
function getPriceText(product) {
  const price = Number(product?.price);

  if (!Number.isFinite(price) || price < 0) {
    return "价格待定";
  }

  return `¥${price.toFixed(2)}`;
}
```

这里补的是：

- `product` 可能不存在。
- `price` 可能是字符串、`null`、`NaN`。
- 非法值直接走兜底文案。

这类改动很有“真实工程味”。

## 3. 错误处理：不要只 `try-catch`，要分层处理

很 AI 的写法通常是无脑包一层：

```typescript
async function fetchUser(id: string) {
  try {
    const res = await api.get(`/users/${id}`);
    return res.data;
  } catch (e) {
    console.log(e);
    return null;
  }
}
```

问题：

- 什么错误都吞了。
- `console.log` 很弱。
- 调用方不知道为什么失败。

更自然一些：

```typescript
async function fetchUser(id: string) {
  if (!id) {
    return null;
  }

  try {
    const res = await api.get(`/users/${id}`);
    return res?.data ?? null;
  } catch (err: any) {
    if (err?.response?.status === 404) {
      return null;
    }

    console.error("fetchUser failed", {
      id,
      message: err?.message,
      status: err?.response?.status,
    });

    throw err;
  }
}
```

这里体现的是：

- 参数不合法先 early return。
- `404` 这种可预期异常单独处理。
- 其他异常记录必要上下文后继续抛出。
- 调用方还能决定怎么处理。

这比“统一 catch 然后返回 null”更像线上代码。

## 4. 不要过度抽象，保留一点贴近业务的判断

AI 很喜欢把所有东西抽成通用函数，结果读起来反而空。

例如：

```python
def validate_required_fields(data, fields):
    for field in fields:
        if field not in data or data[field] in (None, ""):
            return False
    return True
```

如果你实际只处理订单创建，这样反而更自然：

```python
def can_create_order(payload):
    if not payload:
        return False

    if not payload.get("user_id"):
        return False

    items = payload.get("items")
    if not items:
        return False

    if payload.get("total_amount") is None:
        return False

    return True
```

这类代码的特点是：

- 不追求“万能工具函数”。
- 判断贴业务语义。
- 后面接手的人一看就懂。

真实项目里很多代码就是这样的，不会什么都抽成框架。

## 5. 错误信息要“够用”，别太学术也别太空

AI 常写：

```go
return errors.New("invalid input")
```

或者：

```go
return fmt.Errorf("operation failed")
```

更像真实维护代码的是带上下文：

```go
if userID == "" {
    return fmt.Errorf("create order: empty userID")
}

if len(items) == 0 {
    return fmt.Errorf("create order: no items provided")
}
```

再进一步：

```go
resp, err := client.Do(req)
if err != nil {
    return fmt.Errorf("create order: request failed: %w", err)
}
```

重点不是把错误写得很长，而是：

- 是哪个动作失败。
- 失败原因是什么。
- 是否能往上包原始错误。

## 6. 让默认值更贴业务，不要机械 `default`

AI 风格经常是统一默认空串、`0`、空数组。

比如：

```python
title = data.get("title", "")
count = data.get("count", 0)
tags = data.get("tags", [])
```

真实代码更常见的是“看字段语义决定默认值”：

```python
title = (data.get("title") or "").strip()
if not title:
    title = "Untitled"

tags = data.get("tags") or []
if not isinstance(tags, list):
    tags = []

count = data.get("count")
count = count if isinstance(count, int) and count >= 0 else 1
```

这样不是统一套模板，而是每个字段按业务处理。

## 7. 日志别到处打，挑关键点打

AI 会要么不打日志，要么啥都打。

差一点的：

```javascript
console.log("start");
console.log(data);
console.log("done");
```

更自然一点：

```javascript
if (!orderId) {
  console.warn("skip sync: empty orderId");
  return;
}

try {
  await syncOrder(orderId);
} catch (err) {
  console.error("sync order failed", {
    orderId,
    message: err?.message,
  });
  throw err;
}
```

经验是：

- 输入不合法导致跳过：`warn`。
- 真异常：`error`。
- 日志里带关键上下文。
- 不要到处 log 流水账。

## 8. 保留少量“业务特判”，别把代码修成太标准答案

很多真实代码会有一点这样的东西：

```python
if region == "SG" and currency == "USD":
    currency = "SGD"
```

或者：

```javascript
// 老数据里 status 可能是 0/1，先兼容一下
const status = typeof rawStatus === "number"
  ? (rawStatus === 1 ? "active" : "inactive")
  : rawStatus;
```

这种“兼容历史数据”“特殊渠道特判”“先兜住旧逻辑”的处理，很有真实项目味。

因为真实项目不是从零开始的，通常都有包袱。

## 9. 函数返回值别太理想化，统一边界

AI 容易出现有时返回对象，有时返回字符串，有时返回 `False`。

原来：

```python
def parse_config(data):
    if not data:
        return False

    if "name" not in data:
        return "missing name"

    return {
        "name": data["name"]
    }
```

更自然：

```python
def parse_config(data):
    if not data:
        return None

    name = data.get("name")
    if not name:
        return None

    return {"name": name}
```

或者干脆抛明确异常：

```python
def parse_config(data):
    if not data:
        raise ValueError("config is empty")

    name = data.get("name")
    if not name:
        raise ValueError("config.name is required")

    return {"name": name}
```

重点是同一类函数的失败方式尽量统一。

## 10. 把“样板式完美结构”改成“顺手但清楚”

AI 常这样：

```python
def process(data):
    validated_data = validate_data(data)
    transformed_data = transform_data(validated_data)
    result_data = save_data(transformed_data)
    return result_data
```

过于工整，像示例代码。

更自然一点：

```python
def process(data):
    if not data:
        return None

    data = normalize_input(data)
    if not data.get("id"):
        return None

    payload = build_payload(data)
    return save(payload)
```

特点：

- 不强求每一步都单独抽函数。
- 有些步骤内联。
- 命名没那么教科书。
- 但读起来还是顺。

## 审查提示词
你现在是资深代码审查助手。请帮我审查项目代码，找出其中哪些地方容易让人误以为“AI 味太重”或“模板感太强”。

审查目标是让代码更符合真实工程习惯、更贴近现有代码库风格、更自然可维护。

请重点检查这些方面：

1. 命名是否过于通用、教科书化、模板化
2. 注释是否过多、过满、解释了显而易见的内容，或口吻像教程/文档生成
3. 结构是否过于整齐和平均化，比如函数长度、拆分方式、异常处理、返回模式都高度统一
4. 是否存在“为了完整而完整”的代码，比如过度封装、过度抽象、过度兜底
5. 是否有明显的通用样板痕迹，而缺少项目上下文、业务取舍和真实开发痕迹
6. 错误处理、日志、边界条件是否写得机械、泛化、缺少针对当前业务场景的判断
7. 是否存在看起来“很正确但不够像团队代码”的表达方式
8. 代码风格是否和已有项目风格不一致，比如命名、注释密度、函数职责划分、工具函数抽取方式
9. 是否有“像一次性生成成品”的感觉，而不是正常迭代出来的代码
10. 是否有其他会让 reviewer 觉得“过于像大模型产物”的细节

请按下面格式输出：

A. 总体判断
- 用 3 到 6 句话总结这段代码最容易被误判的原因
- 判断风险等级：低 / 中 / 高

B. 逐项问题清单
对每个问题按以下格式给出：
- 位置：函数名 / 代码片段 / 行为描述
- 风险等级：低 / 中 / 高
- 为什么容易显得 AI 味重
- 这在真实项目里为什么不自然
- 修改建议：要求不改变业务逻辑，只优化表达方式、结构自然度和工程一致性
- 如有必要，给出更自然的改写示例

C. 优先修改顺序
请告诉我：
- 哪 3 个地方最值得先改
- 哪些地方不用改，避免过度修饰

D. 最终建议
请给出一版简短结论，说明这段代码应该朝什么方向调整：
- 更贴近现有代码库风格
- 更少模板感
- 更少“说明书式”注释
- 更像真实工程迭代结果
- 仍保持清晰、专业、可维护

重要要求：
- 不要泛泛而谈，要结合具体代码指出问题
- 如果某些地方其实写得很好，也请明确说明“这部分不用改”



## 审查判断
A. 总体判断
- 这套代码最容易被误判为“AI 味重”，不是因为语法问题，而是因为结构过于规整：大量页面事件函数都走同一套 `try/except + QMessageBox` 模板，服务层也有一批“语义不同但形态几乎一样”的薄封装。  
- 另外，仓库里同时存在 `app/` 与 `src/app/` 的完整镜像源码，再叠加 `build/dist/tests_runtime` 产物，整体观感很像“一次性生成成品后整体拷贝”。  
- 文档化提示文案和规则文本较多，部分模块（如 `PlannerService`、`field_text_mapper`）偏“说明书式输出”，业务个性化不足。  
- 好的一面是：事务边界、SQLite 迁移、回滚测试这些工程基本功是在线的，不是“只会拼模板”。  
- 判断风险等级：高

B. 逐项问题清单

1.
位置：[app/ui/main_window.py#L141](/d:/语义任务规划软件/语义任务规划助手/app/ui/main_window.py#L141)、[app/ui/main_window.py#L162](/d:/语义任务规划软件/语义任务规划助手/app/ui/main_window.py#L162)、[app/ui/main_window.py#L301](/d:/语义任务规划软件/语义任务规划助手/app/ui/main_window.py#L301)、[app/ui/main_window.py#L530](/d:/语义任务规划软件/语义任务规划助手/app/ui/main_window.py#L530)（大量同构事件处理）
风险等级：高  
为什么容易显得 AI 味重：每个 handler 都是“前置判断 + try + service 调用 + QMessageBox”同模板复制，节奏和句式高度一致。  
这在真实项目里为什么不自然：真实团队通常会抽一层统一 UI 错误处理（或 command/bus），避免 400+ 行控制器里机械重复。  
修改建议：保留现有业务逻辑，把重复的异常提示收敛成一个辅助方法（例如 `_run_action(action_name, fn)`），每个 handler 只保留业务分支。  
更自然改写示例：
```python
def _run_ui_action(self, title: str, action: str, fn) -> None:
    try:
        fn()
    except Exception as exc:
        QMessageBox.critical(self, title, format_error(action, exc))

def _on_create_project(self, payload: dict) -> None:
    name = payload.get("name", "").strip()
    if not name:
        QMessageBox.warning(self, "提示", "项目名称不能为空。")
        return
    self._run_ui_action("创建失败", "创建项目", lambda: self._do_create_project(payload))
```

2.
位置：`app/` 与 `src/app/` 全量镜像（含 `main.py/README.md/CHANGELOG.md/VERSION.md` 也双份）
风险等级：高  
为什么容易显得 AI 味重：双份同内容目录是典型“生成-复制-打包产物回灌仓库”的痕迹。  
这在真实项目里为什么不自然：真实仓库会明确 source-of-truth，避免双目录并行维护导致漂移。  
修改建议：只保留一个源码根目录（建议 `app/` + 根级入口），把 `src/` 变成构建输出目录或移除；同时把 `build/dist/tests_runtime` 从源码审查路径剥离（.gitignore / 打包脚本约束）。

3.
位置：[app/services/planner_service.py#L38](/d:/语义任务规划软件/语义任务规划助手/app/services/planner_service.py#L38)、[app/services/planner_service.py#L45](/d:/语义任务规划软件/语义任务规划助手/app/services/planner_service.py#L45)、[app/services/planner_service.py#L57](/d:/语义任务规划软件/语义任务规划助手/app/services/planner_service.py#L57)  
风险等级：中  
为什么容易显得 AI 味重：`steps`、`risk_tips`、`replan` 是固定模板句，输入变化对输出结构影响小。  
这在真实项目里为什么不自然：业务系统通常会保留“场景差异化语句”，而不是所有任务都四步通用模板。  
修改建议：不改逻辑，只把模板拆成“通用骨架 + 场景分支词典”（按 `task_type/priority/constraints` 替换关键句），减少“统一话术”。

4.
位置：[app/utils/user_friendly_error.py#L6](/d:/语义任务规划软件/语义任务规划助手/app/utils/user_friendly_error.py#L6)  
风险等级：中  
为什么容易显得 AI 味重：错误分类是教科书式泛化（Permission/FileNotFound/JSON/OSError/else），对当前业务动作缺少上下文区分。  
这在真实项目里为什么不自然：真实项目更常按“动作域”区分（解析规则失败、导出失败、数据库路径失败），并控制是否向用户暴露底层异常。  
修改建议：保留 `format_error` 入口，但按 action 维护小型映射；`exc` 细节仅日志保留，UI 给简洁可执行提示。

5.
位置：[app/services/project_service.py#L43](/d:/语义任务规划软件/语义任务规划助手/app/services/project_service.py#L43)、[app/services/project_service.py#L73](/d:/语义任务规划软件/语义任务规划助手/app/services/project_service.py#L73)、[app/services/project_service.py#L182](/d:/语义任务规划软件/语义任务规划助手/app/services/project_service.py#L182)  
风险等级：中  
为什么容易显得 AI 味重：`open_project/save_project/save_rule_config/get_rule_config` 这类“别名式函数”偏“为了 API 完整而完整”。  
这在真实项目里为什么不自然：团队一般只保留被调用语义清晰的接口，别名太多会增加维护噪音。  
修改建议：保留对外语义最清晰的一组方法，逐步删去无差异转发函数，或在调用侧直接用核心函数。

6.
位置：[app/ui/pages/parse_result_page.py#L128](/d:/语义任务规划软件/语义任务规划助手/app/ui/pages/parse_result_page.py#L128)、[app/ui/pages/result_page.py#L223](/d:/语义任务规划软件/语义任务规划助手/app/ui/pages/result_page.py#L223)  
风险等级：中  
为什么容易显得 AI 味重：同一字段映射逻辑在两个页面重复一遍，形式非常整齐。  
这在真实项目里为什么不自然：真实迭代里常会抽一个共享 mapper，避免 UI 组件各自维护 fallback 规则。  
修改建议：抽一个 `parsed_field_getter` 工具函数，两个页面共用，保证字段语义一致且减少重复。

7.
位置：[app/utils/field_text_mapper.py#L47](/d:/语义任务规划软件/语义任务规划助手/app/utils/field_text_mapper.py#L47)  
风险等级：中  
为什么容易显得 AI 味重：`value_text` 的文案是“完整解释型句子”，偏说明书，不像真实系统中随迭代增长的提示语。  
这在真实项目里为什么不自然：真实产品文案往往更短、更动作导向，并与 UI 场景绑定。  
修改建议：保留字段，但把长句改成“短提示 + 可执行建议”，比如“位置未明确，补充区域名（楼栋/区块）”。

8.
位置：[main.py#L41](/d:/语义任务规划软件/语义任务规划助手/main.py#L41)  
风险等级：低  
为什么容易显得 AI 味重：`except Exception: pass` + 注释“Keep startup robust...”是常见生成式兜底写法。  
这在真实项目里为什么不自然：真实工程通常至少记录一条 debug/warning，便于排障。  
修改建议：不改变启动容错逻辑，仅补 `logging.getLogger(__name__).warning(...)`。

C. 优先修改顺序
- 最值得先改的 3 个地方：  
1. `main_window.py` 的重复 handler 模板（先抽统一异常/状态处理骨架）。  
2. 仓库双源码根与构建产物混放（先明确唯一源码目录）。  
3. `PlannerService` 与 `field_text_mapper` 的“说明书式固定文案”（先做业务词典化、短句化）。

- 不用改，避免过度修饰：  
1. `Database.transaction` 与行级事务用法（[app/db/database.py#L23](/d:/语义任务规划软件/语义任务规划助手/app/db/database.py#L23)、[app/services/batch_import_service.py#L49](/d:/语义任务规划软件/语义任务规划助手/app/services/batch_import_service.py#L49)）是自然且靠谱的工程写法。  
2. schema 迁移与 `PRAGMA table_info` 兼容处理（[app/db/database.py#L64](/d:/语义任务规划软件/语义任务规划助手/app/db/database.py#L64)）不用为了“简洁”删掉。  
3. 回滚类测试（如 [tests/test_workflow_service.py#L31](/d:/语义任务规划软件/语义任务规划助手/tests/test_workflow_service.py#L31)、[tests/test_batch_import_service.py#L22](/d:/语义任务规划软件/语义任务规划助手/tests/test_batch_import_service.py#L22)）保留，是真实工程痕迹。

D. 最终建议
- 方向上应从“功能完整模板”转向“有主线的业务代码”：减少机械重复入口、去掉双份源码、收敛薄封装接口。  
- 文案层面减少“说明书句式”，改成短而有动作的提示。  
- 结构层面保留现有事务/迁移这些成熟做法，只调整表达方式与职责边界。  
- 目标状态是：同样逻辑不变，但代码看起来像团队连续迭代出来的，而不是一次性批量生成。

## 开发风格注释增加提示词
你现在扮演一个有实际项目经验的开发者，帮我整理下面这份代码。

目标不是重构功能，而是：
- 收紧代码里的空行
- 整理 import 区域
- 增加一些更自然、更像人写的中文注释
- 在关键地方补充一些开发时的思路、理解和注意点
所有项目内代码文件再增加一部分注释。
2. 减少函数、类、逻辑块之间过多的空行。
3. 保持代码清爽，但不要压缩到难看、难读。

【注释】
1. 注释不要太官方，要像真实开发中留下来的说明。
2. 多写“为什么这么做”“这块在防什么问题”“这里的处理思路是什么”。
3. 注释风格尽量口语化、直白一点。
4. 不要对特别显然的代码做废话式注释。
5. 注释只加在有必要的地方：关键逻辑、业务判断、异常兜底、边界处理、容易看懵的地方。

【思路类注释示例风格】
- 这里先拦一下空值，免得后面流程白跑
- 这块单独拆开主要是为了后面排查方便
- 先这么写，虽然不算最优，但目前业务上够稳
- 这里别省这一步，不然后面很容易出脏数据问题
- 这个判断看着有点啰嗦，但实际是为了兼容历史数据

【硬性限制】
1. 不允许修改原有业务逻辑。
2. 不允许改变函数原意。
3. 不允许引入新依赖。
4. 不允许随意重命名会影响理解的变量、函数、类名。
5. 只做排版和注释层面的优化。