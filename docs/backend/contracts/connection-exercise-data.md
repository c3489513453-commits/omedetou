# 接续练习数据合同

## 稳定合同

正式数据使用 Connection Exercise Schema 1.0。每个练习精确绑定一个 `source_usage_key`，来源同时记录卡片 ID、usage 序号、卡片版本及语法／接续／例句／高亮四类指纹。题干中的 `answer_start`、`answer_end` 使用 UTF-16 code unit 半开区间；`target_highlight_group` 明确命中哪组来源高亮。

四个选项拥有稳定 ID，正确答案只由 `correct_option_id` 指向，不依赖数组位置。正式结构见 `schemas/connection-exercise-v1.schema.json`。

## 兼容规则

Schema 1.0 不读取模型自行给出的 offsets。模型只提供候选形式，本地代码基于知识卡片的已发布快照中的正式例句和高亮重建题干、定位答案并校验形态证据。知识卡片只有发布后才自动进入候选；待发布仓库、草稿和归档状态不是接续练习来源。

## 变更流程

新增或改变公共字段时，先升级 JSON Schema、类型和校验测试，再同步管理端、学习端合同与 Dify 提示词；不得就地改写已发布快照。
