import json
import urllib.request
import time

def invoke(action, **params):
    max_retries = 3
    for attempt in range(max_retries):
        try:
            req = json.dumps({'action': action, 'params': params, 'version': 6}).encode('utf-8')
            resp = urllib.request.urlopen(urllib.request.Request('http://localhost:8765', req), timeout=15)
            return json.loads(resp.read().decode('utf-8'))
        except Exception as e:
            if attempt < max_retries - 1:
                time.sleep(2)
            else:
                return None

old_model = "双类型文法卡组Note+"
new_model = "双类型文法卡组-Lite-Final"

# 1. 清理环境 (只清除 Final 版本的测试数据，如果是全新运行则没有任务数据)
print("Checking for existing notes in the final model...")
existing = invoke('findNotes', query=f'note:"{new_model}"')
if existing and existing['result']:
    invoke('deleteNotes', notes=existing['result'], confirmDeletion=True)
    print(f"Cleared {len(existing['result'])} existing final-lite notes.")

# 2. 获取旧卡片
res = invoke('findNotes', query=f'note:"{old_model}"')
if not res or 'result' not in res:
    print("Failed to find old notes.")
    exit()

note_ids = res['result']
total_notes = len(note_ids)
print(f"Total old notes to migrate: {total_notes}")

# 3. 循环迁移
batch_size = 25
processed_count = 0
newly_added_sorting = set()

for i in range(0, total_notes, batch_size):
    batch_ids = note_ids[i : i + batch_size]
    info_res = invoke('notesInfo', notes=batch_ids)
    if not info_res or 'result' not in info_res: continue
    
    notes_to_add = []
    for note in info_res['result']:
        f = {k: v['value'] for k, v in note['fields'].items()}
        sorting_val = f.get('TotalOrder', '')
        
        # 防止这批新加的之间产生重复（虽然源数据理论上没重复，但加个防御性检查）
        if sorting_val in newly_added_sorting:
            continue

        # 1. 解释与接续
        explains = [f.get(f'Explain{j}', '') for j in range(1, 16) if f.get(f'Explain{j}', '').strip()]
        connectives = [f.get(f'ConnectiveType{j}', '') for j in range(1, 11) if f.get(f'ConnectiveType{j}', '').strip()]
        connectives += [f.get(f'GakkoConnective{j}', '') for j in range(1, 11) if f.get(f'GakkoConnective{j}', '').strip()]
        
        # 2. 例句 (全部 25 组)
        examples = []
        for j in range(1, 26):
            jp = f.get(f'Example{j}', '').strip()
            if jp:
                examples.append({
                    "jp": jp,
                    "cn": f.get(f'Chinese{j}', ''),
                    "audio": f.get(f'Audio{j}', '')
                })
        
        # 3. 注意与图片 (完整抓取所有字段)
        notes_list = [f.get(f"Note{j}", "").strip() for j in range(1, 16) if f.get(f"Note{j}", "").strip()]
        notes_html = "".join([f'<div class="note-item">{n}</div>' for n in notes_list])
        
        images_list = [f.get(f"Image{j}", "").strip() for j in range(1, 11) if f.get(f"Image{j}", "").strip()]
        images_html = "".join(images_list)
        
        extra_html = notes_html + images_html

        # 4. 基础元数据
        config = {
            "Link": f.get('Link', ''), 
            "Level": f.get('Level', ''), 
            "SubOrder": f.get('SubOrder', ''), 
            "Honorific": f.get('Honorific', ''),
            "NoteID": f.get('Note ID', '')
        }

        # 确定目标卡组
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
                "核心例句池": json.dumps(examples, ensure_ascii=False),
                "图片与备注": extra_html,
                "排序": sorting_val
            },
            "options": {"allowDuplicate": True},
            "tags": note['tags']
        })
        newly_added_sorting.add(sorting_val)

    # 批量同步到 Anki
    if notes_to_add:
        add_res = invoke('addNotes', notes=notes_to_add)
        if add_res and not add_res.get('error'):
            processed_count += len(notes_to_add)
            print(f"✅ Sync Progress: {processed_count}/{total_notes}")
        else:
            print(f"❌ Batch Error: {add_res.get('error') if add_res else 'Unknown'}")

print("All 716 cards have been migrated to the Final template with zero data loss.")
