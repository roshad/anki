import json
import urllib.request
import time

def invoke(action, **params):
    req = json.dumps({'action': action, 'params': params, 'version': 6}).encode('utf-8')
    resp = urllib.request.urlopen(urllib.request.Request('http://localhost:8765', req))
    return json.loads(resp.read().decode('utf-8'))

# Specific Test IDs
# 1. Multi-Note: ～あっての
# 2. Multi-Image: ～だけあって...
test_ids = [1730232002653, 1730232002908]
new_model = "双类型文法卡组-Lite-Final"

# Re-migration logic (Comprehensive)
info_old = invoke('notesInfo', notes=test_ids)['result']
structures = [n['fields']['语法结构']['value'] for n in info_old]

notes_to_add = []
for note in info_old:
    f = {k: v['value'] for k, v in note['fields'].items()}
    
    explains = [f.get(f'Explain{j}', '') for j in range(1, 16) if f.get(f'Explain{j}', '').strip()]
    connectives = [f.get(f'ConnectiveType{j}', '') for j in range(1, 11) if f.get(f'ConnectiveType{j}', '').strip()]
    connectives += [f.get(f'GakkoConnective{j}', '') for j in range(1, 11) if f.get(f'GakkoConnective{j}', '').strip()]
    
    examples = []
    for j in range(1, 26):
        jp = f.get(f'Example{j}', '').strip()
        if jp:
            examples.append({
                "jp": jp,
                "cn": f.get(f'Chinese{j}', ''),
                "audio": f.get(f'Audio{j}', '')
            })
    
    # FETCH ALL 15 Notes and ALL 10 Images
    notes_list = [f.get(f"Note{j}", "").strip() for j in range(1, 16) if f.get(f"Note{j}", "").strip()]
    notes_html = "".join([f'<div class="note-item">{n}</div>' for n in notes_list])
    
    images_list = [f.get(f"Image{j}", "").strip() for j in range(1, 11) if f.get(f"Image{j}", "").strip()]
    images_html = "".join(images_list)
    
    extra_html = notes_html + images_html

    config = {
        "Link": f.get('Link', ''), 
        "Level": f.get('Level', ''), 
        "SubOrder": f.get('SubOrder', ''), 
        "Honorific": f.get('Honorific', ''),
        "NoteID": f.get('Note ID', '')
    }

    deck = "Default"
    if note.get('cards'):
        card_info = invoke('cardsInfo', cards=[note['cards'][0]])
        if card_info and card_info.get('result'):
            deck = card_info['result'][0].get('deckName', 'Default')

    notes_to_add.append({
        "deckName": deck,
        "modelName": new_model,
        "fields": {
            "语法结构": f.get('语法结构', '') + " (Final-Test)", 
            "基础配置": json.dumps(config, ensure_ascii=False),
            "解释与接续": json.dumps({"explains": explains, "connectives": connectives}, ensure_ascii=False),
            "核心例句池": json.dumps(examples, ensure_ascii=False),
            "图片与备注": extra_html,
            "排序": f.get('TotalOrder', '')
        },
        "options": {"allowDuplicate": True},
        "tags": note['tags']
    })

print(f"Creating 2 test notes for '{new_model}'...")
add_res = invoke('addNotes', notes=notes_to_add)
print(f"Result: {add_res}")
