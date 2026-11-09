# 日语语法卡 JSON 1.0 设计规范

日期：2026-09-28  
状态：用户已确认
适用项目：おめでどう

## 1. 目标

建立一套稳定的 JSON 数据合同，将普通 PDF、扫描教材和 XMind 中的日语语法知识转换为“一张卡片对应一个语法点”的结构化数据。该合同供解析器、Dify 工作流、后端和前端共同使用。

设计目标：

- 支持不同资料中不完全一致的内容字段；
- 区分卡片展示内容、来源信息和复核信息；
- 同一语法的相关形式和多个用法保留在一张卡片中；
- 不允许 AI 编造原资料中不存在的知识；
- 支持以后增加字段或调整规则，而不破坏已有数据。

## 2. 首批资料范围

### 2.1 普通 PDF

目录：`D:\02日语\综合3`

首批使用第三册第 10 课至第 16 课的语法资料。当前已找到第 10、11、12、14、15、16 课的独立语法 PDF；第 13 课尚未提供，因此不纳入首批执行范围。

### 2.2 扫描教材

文件：`D:\02日语\复习资料\【新日本语能力考试N1-N5文法详解 冲鸭教育最新汇编版】.pdf`

### 2.3 XMind

- `D:\02日语\综合1知识点.xmind`
- `D:\02日语\综合2知识点.xmind`

XMind 直接读取内部树结构，不先导出 PDF。

## 3. 总体数据流

```text
PDF / XMind
    ↓
MinerU 文本解析、MinerU OCR 或 XMind 直接解析
    ↓
清理目录、表格、水印和内嵌图片等无关内容
    ↓
Dify 调用语言模型提取语法点
    ↓
生成统一 JSON
    ↓
JSON Schema 自动校验
    ↓
合格卡片进入前端；存疑卡片进入待复核状态
```

一个输入资料文件对应一个 JSON 文件，文件内通过 `cards` 数组保存多张语法卡。

## 4. 顶层结构

```json
{
  "schema_version": "1.0",
  "generated_at": "2026-09-28T16:30:00+08:00",
  "document": {
    "title": "第三册12课重点语法",
    "type": "ordinary_pdf"
  },
  "cards": []
}
```

顶层字段规则：

| 字段 | 类型 | 要求 | 说明 |
| --- | --- | --- | --- |
| `schema_version` | string | 必填 | 当前固定为 `1.0` |
| `generated_at` | string | 必填 | ISO 8601 时间，包含时区 |
| `document` | object | 必填 | 当前输入资料的公共信息 |
| `document.title` | string | 必填 | 资料标题 |
| `document.type` | enum | 必填 | `ordinary_pdf`、`scanned_pdf` 或 `xmind` |
| `cards` | array | 必填 | 本资料产生的语法卡列表，可以为空 |

## 5. 卡片结构

```json
{
  "id": "card_a82f06c01931",
  "content": {
    "grammar": "～ひとつ～ない",
    "variants": [],
    "usages": []
  },
  "source": {},
  "review": {}
}
```

每张卡片固定包含 `id`、`content`、`source` 和 `review`。这些字段不得省略。

### 5.1 ID

- `id`必须有值，但不在学习卡片上展示；
- 根据资料、课程或书本页码和语法名称稳定生成；
- 同一资料重复处理时，相同语法应尽量得到相同 ID；
- 不把数组顺序作为唯一依据，避免新增卡片导致已有 ID 改变。

### 5.2 卡片内容

```json
{
  "content": {
    "grammar": "言わずもがな",
    "variants": [],
    "usages": [
      {
        "meaning": "不应该说的；不说为妙。",
        "connection": "言わずもがな＋の＋名词",
        "collocations": [],
        "example": {
          "ja": "そんなことは言わずもがなだ。",
          "zh": "那种事不说为妙。"
        },
        "notes": null
      }
    ]
  }
}
```

字段规则：

| 字段 | 类型 | 内容要求 |
| --- | --- | --- |
| `grammar` | string | 必须有实际内容；去掉条目前的数字序号 |
| `variants` | string[] | 固定存在；没有变体时为 `[]` |
| `usages` | object[] | 至少有一个用法 |
| `meaning` | string | 每个用法必须有实际内容 |
| `connection` | string/null | 没有接续说明时为 `null` |
| `collocations` | string[] | 固定存在；没有固定搭配时为 `[]` |
| `example` | object | 固定存在 |
| `example.ja` | string/null | 日文例句；缺失时为 `null` |
| `example.zh` | string/null | 中文翻译；缺失时为 `null` |
| `notes` | string/null | 没有注意事项时为 `null`；多条可保留编号或换行 |

同一含义的相关语法形式保留为一张卡片：主要形式写入 `grammar`，相关形式和变化写入 `variants`。同一语法的不同含义分别写入 `usages`，仍然只生成一张学习卡片。

固定搭配只提取资料明确提供的惯用词语、呼应表达或常用句式。普通接续不得重复写入 `collocations`，AI 不得根据自身知识补充固定搭配。

## 6. 来源结构

```json
{
  "source": {
    "display": "N1语法第6页",
    "document_title": "新日本语能力考试N1-N5文法详解",
    "document_type": "scanned_pdf",
    "level": "N1",
    "volume": null,
    "lesson": null,
    "page": 6
  }
}
```

| 字段 | 类型 | 要求 |
| --- | --- | --- |
| `display` | string | 必须有值；需要展示来源时只显示此字段 |
| `document_title` | string | 必须有值 |
| `document_type` | enum | 必须是 `ordinary_pdf`、`scanned_pdf` 或 `xmind` |
| `level` | enum/null | 扫描教材为 `N1`、`N2`、`N3`、`N4` 或 `N5`；其他资料可为 `null` |
| `volume` | string/null | 例如 `第三册`、`综合1` |
| `lesson` | string/null | 例如 `第12课` |
| `page` | integer/null | 只保存书本实际印刷页码，不保存 PDF 内部页序号 |

来源显示规则：

- 普通 PDF：例如 `第三册12课重点语法`；
- 扫描教材：例如 `N1语法第6页`；
- XMind：例如 `综合1 第三课`。

`document` 与卡片的 `source` 允许有少量重复。这样单独取出一张卡片时，它仍然保留完整来源。

## 7. 复核结构

```json
{
  "review": {
    "status": "needs_review",
    "issues": [
      "接续部分存在无法确认的字符"
    ],
    "extraction_method": "mineru_ocr"
  }
}
```

字段固定存在：

- `status`：`ready` 或 `needs_review`；
- `issues`：字符串数组，没有问题时为 `[]`；
- `extraction_method`：`mineru_text`、`mineru_ocr` 或 `xmind_direct`。

以下情况必须标记为 `needs_review`：

- 语法名称识别不完整；
- 接续中出现乱码或不可靠的公式识别结果；
- 日文例句缺字；
- 中文翻译与日文明显不对应；
- 无法判断内容属于含义还是注意；
- 扫描教材的印刷页码或 `N1` 至 `N5` 等级无法确定；
- 疑似表格，但其中可能包含语法说明。

## 8. 提取规则

1. 找到明确的语法标题。
2. 将该标题到下一个语法标题之间的内容视为同一语法点。
3. 同义形式、变化形式及教材中并列讲解的形式放入 `variants`。
4. 同一语法的不同含义分别放入 `usages`。
5. 每个用法默认只选取第一组完整的日文例句及中文翻译。
6. 不允许因为存在多个例句而生成多张卡片。
7. `meaning`优先读取“含义”或“说明”。
8. `connection`优先读取“接续”。
9. `notes`优先读取“注意”。
10. XMind 中无法可靠区分含义、接续、固定搭配或注意的说明节点，统一放入 `meaning`，不强行分类。

AI 只做忠实清理：修正能够从上下文明确认定的 OCR 错字、统一标点、去掉题号和真题年份。AI 不得擅自改写含义、编造例句、补充接续、补充注意或增加固定搭配。无法确认时保留可识别内容并标记待复核。

## 9. 忽略规则

以下内容不进入卡片 JSON：

- 动词、形容词等变形表格；
- 仅用于汇总语法的目录表格；
- 页眉、页脚、出版社信息和 ISBN；
- 水印和广告；
- 语法条目前的数字序号；
- 每个用法第二条及之后的例句；
- 真题年份和题目出处；
- 练习题、选择题和答案；
- 与具体语法点没有明确关联的补充材料；
- PDF 中嵌入的 Base64 图片数据。

如果表格疑似包含不能安全忽略的语法说明，不直接生成卡片，而是记录为待复核问题。

## 10. 异常处理

- 未识别出语法名称：不生成正式卡片，记录解析失败；
- 有语法名称但含义不完整：生成卡片并标记 `needs_review`；
- 例句缺失：允许生成，`ja`和`zh`按实际缺失情况填写 `null`；
- 接续、注意或固定搭配缺失：分别填写 `null` 或 `[]`；
- OCR 存疑：保留可确认内容并在 `issues`说明；
- 表格：默认忽略；
- 同一语法在不同资料中重复出现：本阶段不自动删除，后续按 ID 和来源检查，避免错误合并不同教材的解释。

MinerU 的完整输出属于中间文件，不嵌入最终卡片 JSON。

## 11. 自动验收

每次生成后至少检查：

- JSON 语法合法；
- 固定顶层字段齐全；
- 每张卡片包含 ID、语法名称、至少一个用法和含义；
- 所有选填字段仍然存在，并使用规定的 `null` 或 `[]`；
- `variants`和`collocations`为数组；
- 日文例句和中文翻译分层保存；
- 来源类型属于规定枚举；
- 扫描教材包含书本实际印刷页码，以及 `N1`、`N2`、`N3`、`N4`、`N5` 中的一个等级；
- 卡片中没有误入变形表、目录或 Base64 图片；
- `needs_review`卡片包含具体问题说明；
- 同一语法的变体与多个用法没有被错误拆成多张卡片。

## 12. 完整示例

```json
{
  "schema_version": "1.0",
  "generated_at": "2026-09-28T16:30:00+08:00",
  "document": {
    "title": "第三册12课重点语法",
    "type": "ordinary_pdf"
  },
  "cards": [
    {
      "id": "card_a82f06c01931",
      "content": {
        "grammar": "～ひとつ～ない",
        "variants": [],
        "usages": [
          {
            "meaning": "表示全面否定，强调否定语气。“连……都不……”、“一点都不……”。",
            "connection": "接在名词或疑问词后",
            "collocations": [],
            "example": {
              "ja": "彼は高校を出ているが、手紙ひとつ満足に書けない。",
              "zh": "他高中毕业，但连一封信都写不好。"
            },
            "notes": null
          }
        ]
      },
      "source": {
        "display": "第三册12课重点语法",
        "document_title": "第三册12课重点语法",
        "document_type": "ordinary_pdf",
        "level": null,
        "volume": "第三册",
        "lesson": "第12课",
        "page": null
      },
      "review": {
        "status": "ready",
        "issues": [],
        "extraction_method": "mineru_text"
      }
    }
  ]
}
```

## 13. 版本维护

本规范为 JSON 1.0。后续用户提出字段或规则修改时：

- 向后兼容的说明补充可保留 `1.0`；
- 新增会影响消费者的字段或改变字段含义时升级 `schema_version`；
- Dify、后端和前端必须明确声明支持的 Schema 版本；
- 已生成的数据不得因规则修改而被静默改写。
