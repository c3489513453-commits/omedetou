# 接续练习生成 v1

你只处理已经人工审核的 Grammar Card Schema 1.2 usage。

输入包含 card_id、source_usage_key、usage_index、card_version、grammar、connection、example_ja、example_reading、example_zh、grammar_meaning_zh、grammar_highlights 和 morphology。

输出严格 JSON：判断例句是否适合；指定 `target_highlight_group`；给出例句中真实存在且位于该语法实例之前的 `answer_surface`；给出原形、词性、实际接续形式、正确答案与三个干扰项及解释；并输出 `question_reading`、`question_translation_zh`、`grammar_meaning_zh`。优先原样复用输入中的 reading、翻译和语法意思，只有缺失时才补全。

不得输出 start/end 或任何权威偏移。不得虚构例句中不存在的正确答案。无法确认、多个答案可能成立、干扰项也可能正确、形态分析冲突或无法生成三个合理干扰项时，必须设置 `needs_review: true` 并提供明确 issues。
