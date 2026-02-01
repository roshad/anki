import json
import urllib.request

def request(action, **params):
    return {'action': action, 'params': params, 'version': 6}

def invoke(action, **params):
    requestJson = json.dumps(request(action, **params)).encode('utf-8')
    response = urllib.request.urlopen(urllib.request.Request('http://localhost:8765', requestJson))
    return json.loads(response.read().decode('utf-8'))

try:
    model_name = "双类型文法卡组Note+"
    templates = invoke('modelTemplates', modelName=model_name)
    with open('templates_utf8.json', 'w', encoding='utf-8') as f:
        json.dump(templates, f, ensure_ascii=False, indent=2)
    print("Success: templates_utf8.json created")
except Exception as e:
    print(f"Error: {e}")
