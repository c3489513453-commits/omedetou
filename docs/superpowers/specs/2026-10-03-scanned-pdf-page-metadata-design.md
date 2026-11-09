# 扫描 PDF 页码与等级自动识别设计

日期：2026-10-03

状态：用户已确认设计，实施计划已编写，尚未开始修改代码

## 1. 目标

解决扫描 PDF 经 MinerU OCR 后丢失页眉 N 等级和页脚教材印刷页码的问题。操作者只需提供 PDF 页码范围和该范围的 N 等级，程序自动识别每页的教材印刷页码，并把页面来源与 OCR 正文块绑定后再交给 Dify。

这个设计同时保证：

- 三类资料的最终卡片 JSON 仍完全相同；
- Dify 仍只需消费一种统一中间包；
- 页码无法确认时不编造，而是进入人工复核；
- PDF 页序号只用于定位原文，最终 `source.page` 只保存教材印刷页码。

## 2. 用户输入

每次处理扫描 PDF 时，操作者提供：

- PDF 文件；
- PDF 起始页和结束页；
- 该范围属于 `N1`、`N2`、`N3`、`N4` 或 `N5`。

操作者不需提供每页教材印刷页码，也不需提供精确的语法范围。

## 3. 数据流

```text
扫描 PDF + PDF 页码范围 + N 等级
  → 计算 PDF 内容指纹
  → 逐页渲染图片
  → 裁剪页脚多个候选区域
  → OCR 识别教材印刷页码
  → 用前后页连续性校验页码
  → MinerU OCR 识别每页正文
  → 把页面来源元数据写入每个正文块
  → 统一中间 JSON 1.1
  → Dify / DeepSeek 提取语法卡
  → 本地来源层补齐稳定 ID 和 source.display
  → JSON Schema 1.0 校验
  → 正式卡或待复核候选
```

## 4. 中间 JSON 是否与其他来源不同

外层结构相同。三类资料都使用同一个 `ExtractionEnvelope 1.1`：

```json
{
  "envelope_version": "1.1",
  "document": {},
  "extraction_method": "mineru_ocr",
  "blocks": [],
  "warnings": []
}
```

差异只存在块级别的 `source_context` 内：

- 扫描 PDF 填写 PDF 页、印刷页、N 等级和页码识别证据；
- 普通 PDF 可以保留 PDF 页信息，不适用的字段为 `null`；
- XMind 继续使用 `path` 保留节点父子关系，页码字段为 `null`。

因此 Dify 不需要接收三种完全不同的 JSON。

## 5. 统一中间 JSON 1.1

### 5.1 扫描 PDF 示例

```json
{
  "envelope_version": "1.1",
  "document": {
    "title": "新日本语能力考试N1-N5文法详解",
    "type": "scanned_pdf",
    "content_fingerprint": "sha256:0123456789ab",
    "declared_level": "N1",
    "requested_pdf_pages": {
      "start": 24,
      "end": 80
    }
  },
  "extraction_method": "mineru_ocr",
  "blocks": [
    {
      "kind": "markdown_section",
      "text": "## 6. 今ひとつ～ない\n説明……",
      "path": ["6. 今ひとつ～ない"],
      "source_context": {
        "level": "N1",
        "pdf_page": 25,
        "printed_page": 5,
        "page_image_ref": "scan-pages/page-0025.jpg",
        "page_detection": {
          "status": "detected",
          "raw_text": "5",
          "confidence": 0.97,
          "issues": []
        }
      }
    }
  ],
  "warnings": []
}
```

### 5.2 普通 PDF 块

```json
{
  "kind": "markdown_section",
  "text": "## ～ひとつ～ない\n含义……",
  "path": ["～ひとつ～ない"],
  "source_context": {
    "level": null,
    "pdf_page": null,
    "printed_page": null,
    "page_image_ref": null,
    "page_detection": null
  }
}
```

### 5.3 XMind 块

```json
{
  "kind": "xmind_topic",
  "text": "～しか～ない",
  "path": ["综合1", "第三课", "～しか～ない"],
  "source_context": {
    "level": null,
    "pdf_page": null,
    "printed_page": null,
    "page_image_ref": null,
    "page_detection": null
  }
}
```

## 6. 页码识别方法

### 6.1 页脚裁剪

不依赖 MinerU 清理后的 Markdown 识别页码。预处理程序在调用 MinerU 前将每页渲染为图片，分别检查：

- 左下角；
- 右下角；
- 底部中间；
- 必要时扩展到页面底部 20% 区域。

候选值仅接受合理的正整数，并结合位置、OCR 置信度和前后页连续性排序。

### 6.2 识别状态

`page_detection.status` 可为：

- `detected`：本页 OCR 明确识别到印刷页码；
- `inferred`：本页没有明确识别，但由前后页连续关系推导；
- `unresolved`：无法识别或推导；
- `confirmed`：已在后台人工确认或修改。

`inferred` 和 `unresolved` 都必须生成复核问题。`unresolved` 不能通过最终扫描卡 Schema，只能作为候选卡进入后台问题区。

### 6.3 N 等级

用户输入的 N 等级是本批次权威值。页眉 OCR 只用于辅助校验：

- 页眉与用户输入一致：无警告；
- 页眉无法识别：继续使用用户输入；
- 页眉连续多页与用户输入冲突：生成范围级别警告，阻止批量发布。

## 7. 跨页语法

- 最终 `source.page` 使用语法标题首次出现的教材印刷页码；
- 下一页仅包含例句或注意时，继续合并到上一张卡；
- 中间候选可保留 `source_pages`，但最终 JSON 1.0 仍只保存主页 `source.page`；
- 如果输入范围第一页是上一语法的续页且没有标题，该残片不单独生成正式卡。

## 8. Dify 对接合同

Dify 扫描分支必须遵守：

1. 只从 `blocks[*].source_context.level` 继承 `source.level`，不根据语法知识猜测等级；
2. 只从语法标题所在块的 `source_context.printed_page` 继承 `source.page`；
3. `pdf_page` 仅用于后台溯源，不写入最终 `source.page`；
4. `page_detection.status` 为 `inferred` 时，卡片必须是 `needs_review`；
5. `page_detection.status` 为 `unresolved` 时，卡片保留为候选，`source.page` 为 `null`，不得冒充正式 Schema 1.0 结果；
6. 一个语法跨页时，以标题首次出现页为主页；
7. Dify 可传递页码识别问题，但不负责修改或猜测页码；
8. `source.display` 和稳定卡片 ID 仍由本地 Python 来源层统一生成。

三类资料仍可经过同一个 Dify 工作流入口，使用 `document.type` 分流。扫描分支多读取 `source_context`，其他分支不需要页码识别逻辑。

## 9. 最终 JSON 不变

前端、后台和学习端继续只消费 `schemas/grammar-card-v1.schema.json`。扫描 PDF、普通 PDF 和 XMind 最终都输出：

```json
{
  "source": {
    "display": "N1语法第5页",
    "document_title": "新日本语能力考试N1-N5文法详解",
    "document_type": "scanned_pdf",
    "level": "N1",
    "volume": null,
    "lesson": null,
    "page": 5
  }
}
```

`pdf_page`、`page_detection`、`page_image_ref` 和 `source_pages` 是预处理/审核元数据，不进入最终学习卡 JSON 1.0。

## 10. 后台人工复核

后台应展示：

- 原始页图片；
- PDF 页序号；
- OCR 识别的教材印刷页码；
- 识别状态、原始 OCR 文字和置信度；
- 用户声明的 N 等级；
- Dify 生成的卡片字段和所有复核问题。

人工修改页码后，`page_detection.status` 设为 `confirmed`，保留 OCR 原值和修改记录。

## 11. 新 PDF 替换和输出隔离

用户已替换本地扫描 PDF 并去除水印。旧 OCR、中间 JSON、Dify 候选卡和人工核对图只能作历史对比，不能作为新 PDF 的验收结果。

当前 MinerU 脚本使用文件路径生成输出标识。实施时必须改为基于 PDF 文件内容的 SHA-256 指纹，防止同路径替换文件后新旧结果混用。

## 12. 验收要求

- 普通 PDF、XMind 和扫描 PDF 都产生 `ExtractionEnvelope 1.1`；
- 扫描块可溯源到 PDF 页序号和原始页图；
- 去水印新 PDF 的抽样页能自动识别印刷页码；
- 连续页丢失一个页码时可推导但必须标记复核；
- 多页无法识别时不得猜测；
- 扫描卡的最终 `source.level`、`source.page` 和 `source.display` 正确；
- 旧 PDF 的生成结果不会被当作新 PDF 的缓存；
- 不改变前端和学习端的最终 JSON 1.0 接口。

## 13. 可行性验证结果

2026-10-03 已对当前去水印扫描 PDF 的一个页脚裁剪图进行最小验证：

- 使用现有 MinerU 4.0.8；
- 使用 `middle_json`、OCR 模式、basic tier，并关闭图片分析；
- MinerU 返回独立的 `page_number` 区块；
- 该区块识别文字为 `4`，且提供了归一化边界框；
- 单张裁剪图处理成功，无需新增另一套 OCR 引擎。

这次验证只证明技术路径可行，不代表整本教材已经完成页码识别。正式实施仍需进行多页连续性校验、错误状态记录和人工抽样核对。

## 14. 实施计划

- 本地扫描预处理器：`docs/superpowers/plans/2026-10-03-scanned-pdf-page-metadata.md`
- Dify 中间包消费与候选分流：`docs/superpowers/plans/2026-10-03-dify-scanned-page-context.md`

两份计划依次实施：先稳定生成 Envelope 1.1，再接通 Dify。Dify 分支可先使用计划中的合成合同样例编写测试，不必等待整本扫描 PDF 处理完成。
