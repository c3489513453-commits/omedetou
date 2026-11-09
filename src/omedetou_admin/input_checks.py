"""Input decisions are persisted per source; general retry cannot override them."""
import json

POLICY_VERSION = '20261106-input-v1'
MESSAGES = {
    'unrelated': '未识别到日语语法学习内容，请上传含语法说明、接续或例句的材料。',
    'unsafe': '材料内容不符合学习资料要求，已停止处理，请更换材料。',
    'uncertain': '材料内容需要管理员核对，已暂停后续生成。',
    'no_text': '材料中没有可识别的文字，请上传清晰的 PDF、图片、Word 或 XMind。',
    'manual_rejected': '管理员核对后未通过，请更换学习材料。',
}

class InputCheckError(ValueError):
    def __init__(self, decision, reason_code):
        self.decision=decision;self.reason_code=reason_code
        super().__init__(MESSAGES[reason_code])
    def result(self, source_sha256=None):
        return {'decision':self.decision,'reason_code':self.reason_code,'message':str(self),
            'policy_version':POLICY_VERSION,**({'source_sha256':source_sha256} if source_sha256 else {})}

def parse_input_check(value):
    if isinstance(value,str):
        try:value=json.loads(value)
        except (ValueError,TypeError):value=None
    if not isinstance(value,dict) or value.get('policy_version')!=POLICY_VERSION:
        raise ValueError('语法工作流尚未启用有效的输入检查，请更新工作流后重试。')
    decision,code=value.get('decision'),value.get('reason_code')
    if decision=='allow' and code=='grammar':
        return {'decision':'allow','reason_code':'grammar','message':'材料内容检查通过。','policy_version':POLICY_VERSION}
    if decision=='reject' and code in {'unrelated','unsafe','no_text'}:
        raise InputCheckError(decision,code)
    if decision=='review' and code=='uncertain':
        raise InputCheckError(decision,code)
    raise ValueError('输入检查结果不完整，已暂停生成，请检查工作流配置。')

def readable_input(path):
    data=json.loads(path.read_text(encoding='utf-8'))
    blocks=data.get('blocks')
    if not isinstance(blocks,list) or not any(isinstance(block,dict) and str(block.get('text') or '').strip() for block in blocks):
        raise InputCheckError('reject','no_text')

def manual_input_approved(job):
    result=job.result_summary or {};check=result.get('input_check') or {};override=result.get('input_check_override') or {}
    return bool(check.get('decision')=='review' and override.get('decision')=='allow'
        and override.get('source_sha256')==getattr(job,'source_sha256',check.get('source_sha256'))==check.get('source_sha256')
        and check.get('policy_version')==override.get('policy_version')==POLICY_VERSION)

def input_blocked(job):
    check=(job.result_summary or {}).get('input_check') or {}
    return check.get('decision') in {'reject','review'} and not manual_input_approved(job)
