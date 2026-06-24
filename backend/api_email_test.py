import httpx
import pathlib

# Load .env values for debugging
env = {}
for line in pathlib.Path('.env').read_text(encoding='utf-8').splitlines():
    if line and not line.strip().startswith('#'):
        k, v = line.split('=', 1)
        env[k.strip()] = v.strip()

print('SMTP_HOST', env.get('SMTP_HOST'))
print('SMTP_PORT', env.get('SMTP_PORT'))
print('SMTP_USERNAME', env.get('SMTP_USERNAME'))
print('SMTP_PASSWORD', env.get('SMTP_PASSWORD'))
print('SMTP_FROM_EMAIL', env.get('SMTP_FROM_EMAIL'))

payload = {
    'customer_phone': '01012345678',
    'customer_email': env.get('SMTP_USERNAME'),
    'file_ids': [],
    'send_channel': 'email',
    'consultation_input': {
        'holdings': [{'name': '글로벌성장형', 'type': '주식형', 'weight_pct': 60}],
        'returns': {'1m': -1.2, '3m': -2.0, '6m': 3.5, '1y': 8.2},
        'nav_trend_text': '테스트',
        'market_data': '테스트',
        'risk_profile': '안정형',
        'consultation_goals': ['불안완화'],
        'fund_mode': 'specified',
        'funds': [{'code': '', 'name': '글로벌성장형'}],
        'nav_periods': ['1M', '3M', '6M'],
        'nav_series': {},
        'customer_phone': '01012345678',
        'send_channel': 'email',
    },
}

try:
    with httpx.Client(timeout=120.0) as client:
        r = client.post('http://127.0.0.1:8000/api/send-to-customer', json=payload)
    print('status_code', r.status_code)
    print('response_text', r.text)
    print('response_json', None)
    try:
        print('json', r.json())
    except Exception as e:
        print('json error:', e)
except Exception as e:
    print('request exception:', repr(e))
