"""Choose initial automatic learning modes from extracted, validated facts only."""
from types import SimpleNamespace
import re

from omedetou_exercises.eligibility import eligible_usage

from .learning_modes import ALL_MODES


def optional_source_warning(message: object, payload: dict) -> bool:
    """Recognize only absence-only notes whose optional fields really are absent.

    Unknown wording stays in review. In particular, an actual example's invalid
    highlights, uncertain extraction, missing meaning, reading or page metadata
    cannot be excused by choosing fewer learning modes.
    """
    content = payload.get('content') or {}
    usages = content.get('usages') or []
    if not usages or not isinstance(message, str) or not content.get('grammar'):
        return False
    if not all(isinstance(usage.get('meaning'), str) and usage['meaning'].strip() for usage in usages):
        return False
    absent = {
        '例句': all(not (usage.get('example') or {}).get('ja') for usage in usages),
        '接续': all(not usage.get('connection') for usage in usages),
        '搭配': all(not usage.get('collocations') for usage in usages),
        '注释': all(not usage.get('notes') for usage in usages),
    }
    labels = {'日文例句': '例句', '例句': '例句', '接续规则': '接续', '接续': '接续',
              '固定搭配': '搭配', '搭配': '搭配', '备注': '注释', '注释': '注释'}
    saw_absence = False
    for clause in filter(None, re.split(r'[，,。；;\n]+', message.strip())):
        clause = re.sub(r'\s+', '', clause)
        if re.fullmatch(r'(?:原资料|原文|资料|材料)?仅(?:有|含|包含)(?:语法条目|语法标题|语法)(?:和|及|与)(?:中文释义|中文含义|释义|含义)', clause):
            continue
        if clause in {'无法生成语法匹配', '无法提取语法匹配', '无法生成语法高亮'} and absent['例句']:
            continue
        match = re.fullmatch(r'(?:原资料|原文|资料|材料)?(?:中)?(?:缺少|缺失|未提供|没有|未包含)(.+)', clause)
        if not match:
            match = re.fullmatch(r'(.+?)(?:缺失|未提供)', clause)
        if not match:
            return False
        remainder = match.group(1)
        found = []
        for label, field in labels.items():
            if label in remainder:
                found.append(field)
                remainder = remainder.replace(label, '')
        remainder = re.sub(r'(?:相关|信息|内容|文字|以及|和|与|及|或|、|的)', '', remainder)
        if remainder or not found or any(not absent[field] for field in found):
            return False
        saw_absence = True
    return saw_absence


def infer_learning_modes(payload: dict) -> list[str]:
    """Infer a new import's policy; never call this to overwrite a manual repair.

    Connection is a whole-card choice in the current release model, so every
    usage must be eligible. Publication still performs all normal card checks,
    including the mandatory title reading and each usage's meaning.
    """
    content = payload.get('content') or {}
    usages = content.get('usages') or []
    selected = {'cards', 'title_audio'}
    if usages and all(isinstance(usage.get('meaning'), str) and usage['meaning'].strip() for usage in usages):
        selected.add('meaning')
    source = SimpleNamespace(published_payload=payload)
    if usages and all(eligible_usage(source, index).eligible for index in range(len(usages))):
        selected.add('connection')
    if any(isinstance((usage.get('example') or {}).get('ja'), str) and usage['example']['ja'].strip() for usage in usages):
        selected.add('example_audio')
    return [mode for mode in ALL_MODES if mode in selected]
