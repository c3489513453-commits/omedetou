"""Explicit publication capabilities; absent metadata preserves legacy behavior."""
ALL_MODES = ('cards', 'meaning', 'connection', 'title_audio', 'example_audio')


def modes(payload, *, require_card_audio=True):
    source=(payload or {}).get('source') or {}
    value=source.get('learning_modes') if isinstance(source,dict) else None
    selected=set(ALL_MODES if value is None else value)
    if require_card_audio and 'cards' in selected:
        selected.add('title_audio')
        content=(payload or {}).get('content') or {}
        usages=content.get('usages') if isinstance(content,dict) else []
        for usage in usages if isinstance(usages,list) else []:
            example=usage.get('example') if isinstance(usage,dict) else None
            japanese=example.get('ja') if isinstance(example,dict) else None
            if isinstance(japanese,str) and japanese.strip():
                selected.add('example_audio');break
    return selected


def enabled(payload, mode):
    return mode in modes(payload)


def requirements(payload):
    selected = modes(payload)
    return [kind for mode, kind in [('cards', 'card'), ('meaning', 'meaning'), ('connection', 'connection')] if mode in selected]
