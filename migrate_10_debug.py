import json
import urllib.request
import time

def invoke(action, **params):
    try:
        req = json.dumps({'action': action, 'params': params, 'version': 6}).encode('utf-8')
        resp = urllib.request.urlopen(urllib.request.Request('http://localhost:8765', req))
        return json.loads(resp.read().decode('utf-8'))
    except Exception as e:
        print(f"API Error: {e}")
        return None

old_model = "双类型文法卡组Note+"
new_model = "双类型文法卡组-Lite-v3"

# 1. 获取 ID（只取前10个）
res = invoke('findNotes', query=f'note:"{old_model}"')
if not res or 'result' not in res:
    print("Failed to find notes.")
    exit()

note_ids = res['result'][:10] # 只拿10个
print(f"Attempting to migrate {len(note_ids)} notes...")

info_res = invoke('notesInfo', notes=note_ids)

for i, note in enumerate(info_res['result']):
    f = {k: v['value'] for k, v in note['fields'].items()}
    
    # 稍微修改ID以防止去重拦截
    original_id = f.get('Note ID', '')
    new_id_value = f"{original_id}-v3-{int(time.time())}" 

    config = {"Link": f.get('Link', ''), "Level": f.get('Level', ''), "SubOrder": f.get('SubOrder', ''), "Honorific": f.get('Honorific', ''), "NoteID": new_id_value}
    
    explains = [f.get(f'Explain{j}', '') for j in range(1, 16) if f.get(f'Explain{j}', '').strip()]
    connectives = [f.get(f'ConnectiveType{j}', '') for j in range(1, 11) if f.get(f'ConnectiveType{j}', '').strip()]
    
    examples = []
    for j in range(1, 26):
        if f.get(f'Example{j}', '').strip():
            examples.append({"jp": f.get(f'Example{j}', ''), "cn": f.get(f'Chinese{j}', ''), "audio": f.get(f'Audio{j}', '')})

    # 目标卡组
    deck = "Default"
    if note.get('cards'):
        card_info = invoke('cardsInfo', cards=[note['cards'][0]])
        if card_info and card_info.get('result'):
            deck = card_info['result'][0].get('deckName', 'Default')

    new_note = {
        "deckName": deck,
        "modelName": new_model,
        "fields": {
            "语法结构": f.get('语法结构', ''),
            "基础配置": json.dumps(config, ensure_ascii=False),
            "解释与接续": json.dumps({"explains": explains, "connectives": connectives}, ensure_ascii=False),
            "核心例句池": json.dumps(examples, ensure_ascii=False),
            "图片与备注": f.get('Note1', '') + f.get('Image1', ''),
            "排序": f.get('TotalOrder', '')
        },
        "tags": note['tags']
    }
    
    # 一个一个发，一定要看到结果
    print(f"Sending Note {i+1}/10...")
    res = invoke('addNotes', notes=[new_note])
    
    if res.get('error'):
        print(f"❌ Error: {res['error']}")
    elif not res['result'][0]:
        print(f"❌ Failed (Returned None, possibly duplicate)")
    else:
        print(f"✅ Success! New ID: {res['result'][0]}")

print("Mini migration finished.")
