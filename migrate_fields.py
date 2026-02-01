import json
import urllib.request
import time

def invoke(action, **params):
    max_retries = 3
    for attempt in range(max_retries):
        try:
            req = json.dumps({'action': action, 'params': params, 'version': 6}).encode('utf-8')
            resp = urllib.request.urlopen(urllib.request.Request('http://localhost:8765', req), timeout=10)
            return json.loads(resp.read().decode('utf-8'))
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"⚠️ Connection error: {e}. Retrying ({attempt + 1}/{max_retries})...")
                time.sleep(2)
            else:
                print(f"❌ API Error after {max_retries} attempts: {e}")
                return None

old_model = "双类型文法卡组Note+"
new_model = "双类型文法卡组-Lite-v3"

# 1. 获取已迁移列表
existing_res = invoke('findNotes', query=f'note:"{new_model}"')
existing_notes_info = invoke('notesInfo', notes=existing_res['result']) if existing_res and existing_res['result'] else {'result': []}
existing_sorting_values = {n['fields']['排序']['value'] for n in existing_notes_info['result'] if '排序' in n['fields']}

print(f"Skipping {len(existing_sorting_values)} notes that are already migrated.")

# 2. 获取旧卡片
res = invoke('findNotes', query=f'note:"{old_model}"')
if not res or 'result' not in res:
    print("Failed to find old notes.")
    exit()

note_ids = res['result']
total_notes = len(note_ids)
print(f"Total old notes to process: {total_notes}")

processed_count = 0
newly_added_sorting = set()

# 3. 每 25 张一个批次
batch_size = 25
for i in range(0, total_notes, batch_size):
    current_batch_ids = note_ids[i : i + batch_size]
    info_res = invoke('notesInfo', notes=current_batch_ids)
    if not info_res or 'result' not in info_res:
        continue
    
    notes_to_add = []
    for note in info_res['result']:
        f = {k: v['value'] for k, v in note['fields'].items()}
        sorting_val = f.get('TotalOrder', '')
        
        if sorting_val in existing_sorting_values or sorting_val in newly_added_sorting:
            continue

        config = {
            "Link": f.get('Link', ''), 
            "Level": f.get('Level', ''), 
            "SubOrder": f.get('SubOrder', ''), 
            "Honorific": f.get('Honorific', ''),
            "NoteID": f.get('Note ID', '')
        }
        explains = [f.get(f'Explain{j}', '') for j in range(1, 16) if f.get(f'Explain{j}', '').strip()]
        connectives = [f.get(f'ConnectiveType{j}', '') for j in range(1, 11) if f.get(f'ConnectiveType{j}', '').strip()]
        connectives += [f.get(f'GakkoConnective{j}', '') for j in range(1, 11) if f.get(f'GakkoConnective{j}', '').strip()]
        
        examples = []
        for j in range(1, 26):
            if f.get(f'Example{j}', '').strip():
                examples.append({
                    "jp": f.get(f.get(f'Example{j}', '')), # Fixed potential double get
                    "jp_raw": f.get(f'Example{j}', ''), 
                    "cn": f.get(f'Chinese{j}', ''), 
                    "audio": f.get(f'Audio{j}', '')
                })
        
        # Cleanup examples logic
        clean_examples = []
        for j in range(1, 26):
            jp = f.get(f'Example{j}', '').strip()
            if jp:
                clean_examples.append({
                    "jp": jp,
                    "cn": f.get(f'Chinese{j}', ''),
                    "audio": f.get(f'Audio{j}', '')
                })

        deck = "Default"
        if note.get('cards'):
            card_info = invoke('cardsInfo', cards=[note['cards'][0]])
            if card_info and card_info.get('result'):
                deck = card_info['result'][0].get('deckName', 'Default')

        notes_to_add.append({
            "deckName": deck,
            "modelName": new_model,
            "fields": {
                "语法结构": f.get('语法结构', ''),
                "基础配置": json.dumps(config, ensure_ascii=False),
                "解释与接续": json.dumps({"explains": explains, "connectives": connectives}, ensure_ascii=False),
                "核心例句池": json.dumps(clean_examples, ensure_ascii=False),
                "图片与备注": f.get('Note1', '') + f.get('Image1', ''), 
                "排序": sorting_val
            },
            "options": {"allowDuplicate": True},
            "tags": note['tags']
        })
        newly_added_sorting.add(sorting_val)

    if notes_to_add:
        add_res = invoke('addNotes', notes=notes_to_add)
        if add_res and not add_res.get('error'):
            added = len([r for r in add_res['result'] if r])
            processed_count += added
            print(f"✅ Sync: Added batch. Progress: {i + len(current_batch_ids)}/{total_notes}")
        else:
            print(f"❌ Batch error: {add_res.get('error') if add_res else 'timeout'}")

print("Migration fully completed.")
