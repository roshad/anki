import json
import urllib.request

def invoke(action, **params):
    req = json.dumps({'action': action, 'params': params, 'version': 6}).encode('utf-8')
    resp = urllib.request.urlopen(urllib.request.Request('http://localhost:8765', req))
    return json.loads(resp.read().decode('utf-8'))

old_model = "双类型文法卡组Note+"
ids = invoke('findNotes', query=f'note:"{old_model}"')['result']

found = False
# Batch process to find a note with multiple images
for i in range(0, len(ids), 50):
    notes = invoke('notesInfo', notes=ids[i:i+50])['result']
    for n in notes:
        img_count = sum(1 for j in range(1, 11) if n['fields'].get(f'Image{j}', {}).get('value', '').strip())
        if img_count > 1:
            print(f"Found a card with multiple images!")
            print(f"Structure: {n['fields']['语法结构']['value']}")
            print(f"Note ID: {n['noteId']}")
            print(f"Number of images: {img_count}")
            # List which image fields are used
            used_fields = [f"Image{j}" for j in range(1, 11) if n['fields'].get(f"Image{j}", {}).get("value", "").strip()]
            print(f"Fields containing data: {', '.join(used_fields)}")
            found = True
            break
    if found: break

if not found:
    print("Checked all notes, no cards with multiple images found.")
