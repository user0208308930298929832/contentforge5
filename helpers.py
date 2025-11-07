
import re, requests, datetime as dt, os
from typing import List, Dict, Any, Optional
try:
    from openai import OpenAI
except Exception:
    OpenAI = None

def extract_username(url_or_handle: str) -> str:
    s = (url_or_handle or '').strip().replace('@', '')
    if '://' in s:
        s = s.split('://', 1)[1]
    s = s.replace('www.', '')
    s = (s.replace('instagram.com/', '')
           .replace('tiktok.com/@', '')
           .split('/')[0])
    return s

def ig_autofetch(username: str):
    if not username: return None
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        url = f'https://www.instagram.com/{username}/?__a=1&__d=dis'
        r = requests.get(url, headers=headers, timeout=8)
        if r.status_code != 200: return None
        data = r.json()
        user = data.get('graphql', {}).get('user', {})
        if not user: return None
        followers = user.get('edge_followed_by', {}).get('count', 0)
        posts = user.get('edge_owner_to_timeline_media', {}).get('count', 0)
        return {'followers': int(followers), 'posts': int(posts)}
    except Exception:
        return None

def tiktok_autofetch(username: str):
    if not username: return None
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        url = f'https://www.tiktok.com/@{username}'
        r = requests.get(url, headers=headers, timeout=8)
        if r.status_code != 200: return None
        m = re.search(r'"followerCount"\s*:\s*([0-9]+)', r.text)
        if not m: return None
        followers = int(m.group(1))
        return {'followers': followers}
    except Exception:
        return None

def est_reach_per_post(followers: int, er: float) -> int:
    base = 0.15 + (er / 200.0)
    return int(max(0, followers) * base)

def virality_score(caption: str, base_er: float) -> float:
    bonus = 0.0
    if '?' in caption: bonus += 0.3
    if any(x in caption for x in ['👉','➡','👇']): bonus += 0.2
    if any(x in caption for x in ['🔥','⚡','✨']): bonus += 0.2
    if len(caption) <= 240: bonus += 0.15
    return round(min(9.5, 5.0 + base_er/2 + bonus), 2)

WEEK_DAYS_PT = ['Seg','Ter','Qua','Qui','Sex','Sáb','Dom']
def week_dates_from_today():
    today = dt.date.today()
    start = today - dt.timedelta(days=today.weekday())
    return [start + dt.timedelta(days=i) for i in range(7)]

def _client() -> Optional['OpenAI']:
    if OpenAI is None: return None
    key = os.getenv('OPENAI_API_KEY')
    if not key: return None
    return OpenAI(api_key=key)

def tiktok_hashtag_miner(topic: str, brand_style: str = 'neutral') -> List[Dict[str, Any]]:
    if not topic: return []
    cli = _client()
    if not cli:
        base = ['foryou','fy','viral','trending','tiktokportugal','dicas','tutorial','pt']
        return [{'tag': f"{topic.replace(' ','')}", 'intent':'nicho','volume':'médio','ban_risk':'baixo','note':'genérica do nicho'}] + \
               [{'tag': t, 'intent':'ampla','volume':'alto','ban_risk':'baixo','note':'fallback'} for t in base]
    prompt = (
        "Gera 15 linhas de hashtags TikTok (pt-PT) para o tópico: " + topic + "\\n"
        "Formato por linha: tag|intent(nicho/ampla/sazonal/cta)|volume(baixo/médio/alto)|ban(baixo/médio/alto)|note\\n"
        "Sem # na tag. Mistura 6 nicho, 6 amplas, 2 sazonais, 1 CTA. Estilo: " + brand_style + "."
    )
    try:
        res = cli.responses.create(
            model=os.getenv('OPENAI_MODEL','gpt-4o-mini'),
            input=prompt,
            temperature=0.3
        )
        text = res.output_text
        lines = [ln.strip() for ln in text.splitlines() if '|' in ln]
        out = []
        for ln in lines[:15]:
            parts = [p.strip() for p in ln.split('|')]
            if len(parts) >= 5:
                out.append({'tag':parts[0],'intent':parts[1],'volume':parts[2],'ban_risk':parts[3],'note':parts[4]})
        return out
    except Exception:
        return []
