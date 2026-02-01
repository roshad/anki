import json
import urllib.request

def invoke(action, **params):
    try:
        req = json.dumps({'action': action, 'params': params, 'version': 6}).encode('utf-8')
        resp = urllib.request.urlopen(urllib.request.Request('http://localhost:8765', req))
        return json.loads(resp.read().decode('utf-8'))
    except Exception as e:
        print(f"API Error: {e}")
        return None

# Source Note ID (from previous conversation)
source_note_id = 1730232002653
new_model = "双类型文法卡组-Lite-v3"

# 1. Get Source Note Info
info_res = invoke('notesInfo', notes=[source_note_id])
if not info_res or 'result' not in info_res or not info_res['result']:
    print("Failed to get source note.")
    exit()

note = info_res['result'][0]
f = {k: v['value'] for k, v in note['fields'].items()}

# 2. Transform Data
config = {
    "Link": f.get('Link', ''),
    "Level": f.get('Level', ''),
    "SubOrder": f.get('SubOrder', ''),
    "Honorific": f.get('Honorific', ''),
    "NoteID": f.get('Note ID', '')
}

explains = [f.get(f'Explain{j}', '') for j in range(1, 16) if f.get(f'Explain{j}', '').strip()]
connectives = [f.get(f'ConnectiveType{j}', '') for j in range(1, 11) if f.get(f'ConnectiveType{j}', '').strip()]
# Add GakkoConnective if needed, based on previous script logic
connectives += [f.get(f'GakkoConnective{j}', '') for j in range(1, 11) if f.get(f'GakkoConnective{j}', '').strip()]

examples = []
for j in range(1, 26):
    ex_jp = f.get(f'Example{j}', '').strip()
    if ex_jp:
        examples.append({
            "jp": ex_jp,
            "cn": f.get(f'Chinese{j}', ''),
            "audio": f.get(f'Audio{j}', ''),
            "tag": f.get(f'SentenceTag{j}', '')
        })

# Images and Notes HTML
notes_text = "".join([f'<div class="note-item">{f.get(f"Note{j}", "")}</div>' for j in range(1, 16) if f.get(f"Note{j}", "").strip()])
images_text = "".join([f.get(f'Image{j}', '') for j in range(1, 11) if f.get(f'Image{j}', '').strip()])
extra_html = f"{notes_text}{images_text}"

# 3. Create New Note
# Use current deck or Default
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
        "图片与备注": extra_html,
        "排序": f.get('TotalOrder', '')
    },
    "tags": note['tags'] # Keep original tags
}

print("Creating one test note...")
add_res = invoke('addNotes', notes=[new_note])
print(f"Result: {add_res}")
if add_res.get('result') and add_res['result'][0]:
    print(f"Success! New Note ID: {add_res['result'][0]}")
    # Display the fields for user verification in output
    print("\n--- New Card Fields ---")
    for k, v in new_note['fields'].items():
        print(f"[{k}]: {v[:100]}..." if len(v) > 100 else f"[{k}]: {v}")
else:
    print("Failed to create note.")
