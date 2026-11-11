标题读音规则：content 必须同时输出 grammar、reading、variants、usages。reading 是语法核心本身供卡片显示与 TTS 朗读使用的日语假名读音，不是整段标题说明的转写。保留 grammar 的原始标题，不要为了生成读音改写 grammar。
输出层级必须严格符合接口：review 只能是卡片的直接字段，与 content 并列，禁止放入 content 或 usage。review.extraction_method 按 document.type 固定映射：ordinary_pdf 为 mineru_text，scanned_pdf 为 mineru_ocr，xmind 为 xmind_direct；禁止自造 pdf_text_extraction 等值。
先排除标题中的接续词性和结构说明（例如「名词+」「名词/用言连体形+」「动词基本型+」「语法简体句+」），以及「（惯用句）」「（书面语）」等说明性注释，再只给语法核心标注读音。不得把词性说明读成「めいし」「めい词」等，也不得把说明注释混入 reading。
示例：grammar「名词+になくてはならないものである（惯用句）」→ reading「になくてはならないものである」；「名词+によって」→「によって」；「语法简体句+のではない（惯用句）」→「のではない」；「名词/用言连用形+済み『ずみ』」→「ずみ」。括号内属于语法发音的可选音必须保留，例如「～（よ）うではないか」→「～ようではないか」。只生成当前原文语法的读音，不新增语法或用法；无法可靠确定时 reading 使用 null 并在 review.issues 写明原因。例句不必输出 reading，例句音频仍使用 example.ja。
