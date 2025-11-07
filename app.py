
import os
import streamlit as st
import pandas as pd
from helpers import (
    extract_username, ig_autofetch, tiktok_autofetch,
    est_reach_per_post, virality_score, week_dates_from_today,
    tiktok_hashtag_miner
)

st.set_page_config(page_title='ContentForge v4.3 🍏', page_icon='🍏', layout='wide')
st.markdown(open('assets/apple.css').read(), unsafe_allow_html=True)

if 'posts' not in st.session_state: st.session_state['posts'] = []
if 'metrics' not in st.session_state: st.session_state['metrics'] = {'followers': 1000, 'engagement': 3.5, 'reach': 1500}
if 'ab_tests' not in st.session_state: st.session_state['ab_tests'] = []

st.title('ContentForge v4.3 🍏')
st.caption('Apple-white • Métricas auto • TikTok Hashtag Miner • A/B Tester • KPIs por copy')

with st.sidebar:
    st.header('Marca')
    st.text_input('Nicho/Tema', key='nicho', value='moda sustentável')
    st.selectbox('Objetivo', ['educar','atrair','vender'], index=1, key='objetivo')
    st.selectbox('Tom', ['casual','motivacional','formal','premium'], index=0, key='tom')
    st.selectbox('Idioma', ['pt-PT','pt-BR','en'], index=0, key='idioma')

    st.markdown('### 📎 Perfil (IG/TikTok)')
    perfil = st.text_input('URL ou @username', value='')
    c1, c2 = st.columns(2)
    if c1.button('🔍 Auto-métricas', use_container_width=True):
        u = extract_username(perfil)
        data = ig_autofetch(u) or tiktok_autofetch(u)
        if data and data.get('followers'):
            flw = int(data['followers'])
            er  = float(st.session_state['metrics'].get('engagement', 3.5))
            st.session_state['metrics'].update({
                'followers': flw,
                'reach': est_reach_per_post(flw, er)
            })
            st.success(f'@{u} • seguidores: {flw:,}'.replace(',', '.'))
        else:
            st.warning('Não consegui obter métricas públicas. Preenche manualmente em baixo.')
    if c2.button('↺ Limpar', use_container_width=True):
        st.session_state['metrics'] = {'followers': 1000, 'engagement': 3.5, 'reach': 1500}

    st.markdown('### 📊 Métricas da conta')
    m = st.session_state['metrics']
    m['followers']  = st.number_input('Seguidores', value=int(m['followers']), step=100)
    m['engagement'] = st.number_input('Engajamento (%)', value=float(m['engagement']), step=0.1, format='%.2f')
    m['reach']      = st.number_input('Alcance por post (estimado)', value=int(m['reach']), step=50)
    st.session_state['metrics'] = m

tabs = st.tabs(['🧠 Conteúdo IA','📈 Performance','🗓️ Calendário'])

with tabs[0]:
    st.subheader('Plataformas & Quantidade')
    colA, colB, colC = st.columns([2,1,1])
    with colA:
        platforms = st.multiselect('Seleciona plataformas', ['instagram','tiktok','linkedin'], default=['instagram','tiktok'])
    with colB:
        n_ideas = st.slider('Ideias por plataforma', 1, 10, 3)
    with colC:
        st.checkbox('A/B Tester rápido', key='ab_on', value=True)

    st.markdown('### 🔬 TikTok Hashtag Miner')
    col1, col2 = st.columns([3,2])
    with col1:
        ht_topic = st.text_input('Tópico/chave', value=st.session_state.get('nicho',''))
    with col2:
        brand_style = st.text_input('Estilo (ex.: minimal, luxury, tech)', value='minimal')
    if st.button('Gerar hashtags', key='mine'):
        mined = tiktok_hashtag_miner(ht_topic, brand_style)
        if mined:
            df = pd.DataFrame(mined)
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.session_state['mined_ht'] = mined
        else:
            st.info('Sem resultados (tenta outro tópico).')

    st.divider()
    st.subheader('⚡ Gerar conteúdo')
    if st.button('Gerar conteúdo otimizado'):
        generated = []
        base_caption = f"Ideia para {st.session_state['nicho']} — {st.session_state['objetivo']}"
        for p in platforms:
            for i in range(n_ideas):
                hashtags = ' '.join([f"#{(st.session_state['nicho'].split()[0] or 'conteudo').lower()}","#foryou","#tendencias"])
                generated.append({
                    'platform': p, 'title': f"{p.title()} — Ideia {i+1}",
                    'caption': base_caption + f" | var {i+1}",
                    'hashtags': hashtags
                })
        st.session_state['posts'] = generated
        st.success('Conteúdo gerado.')

    m = st.session_state['metrics']
    posts = st.session_state['posts']
    if posts:
        st.markdown('#### Resultados')
        for idx, s in enumerate(posts, 1):
            score = virality_score(s.get('caption',''), float(m['engagement']))
            delta_eng = round(score*4, 1)
            est_reach = int(int(m['reach']) * (1 + (score-5)/20))
            k1,k2,k3 = st.columns(3)
            k1.metric('Virality', f'{score}/10')
            k2.metric('+Engajamento', f'~{delta_eng}%')
            k3.metric('Alcance previsto', f"{est_reach:,}".replace(',', '.'))

            st.markdown(f"**{idx}. {s.get('platform','').title()} — {s.get('title','Ideia')}**")
            st.write(s.get('caption',''))
            if s.get('hashtags'):
                st.caption('`' + s['hashtags'] + '`')

            if st.session_state['ab_on']:
                with st.expander('A/B Tester desta ideia'):
                    varA = s['caption'] + ' 👉 Descobre mais!'
                    varB = s['caption'] + ' ✨ Junta-te a nós!'
                    cA, cB = st.columns(2)
                    with cA:
                        scoreA = virality_score(varA, float(m['engagement']))
                        st.metric('Virality A', f'{scoreA}/10')
                        st.text_area('Legenda A', varA, height=120, key=f'abA_{idx}')
                    with cB:
                        scoreB = virality_score(varB, float(m['engagement']))
                        st.metric('Virality B', f'{scoreB}/10')
                        st.text_area('Legenda B', varB, height=120, key=f'abB_{idx}')
                    win = st.radio('Vencedora', ['A','B'], horizontal=True, key=f'win_{idx}')
                    if st.button('Aplicar vencedora', key=f'apply_{idx}'):
                        chosen = st.session_state[f'abA_{idx}'] if win=='A' else st.session_state[f'abB_{idx}']
                        st.session_state['posts'][idx-1]['caption'] = chosen
                        st.session_state['ab_tests'].append({'index': idx, 'winner': win})
                        st.success('Vencedora aplicada.')
        st.divider()

with tabs[1]:
    st.subheader('Previsão de performance')
    m = st.session_state['metrics']
    posts = st.session_state['posts'] or []
    base_er = float(m['engagement'])
    base_reach = int(m['reach'])
    if posts:
        scores = [virality_score(p.get('caption',''), base_er) for p in posts]
        avg = sum(scores)/len(scores)
    else:
        avg = 6.0
    uplift_pct = round((avg - 5.0) * 4, 1)
    er_prev = round(base_er * (1 + uplift_pct/100), 2)
    reach_prev = int(base_reach * (1 + uplift_pct/100))

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric('ER atual', f'{base_er}%')
    c2.metric('ER previsto', f'{er_prev}%')
    c3.metric('Alcance/post', f"{base_reach:,}".replace(',', '.'))
    c4.metric('Alcance c/ IA', f"{reach_prev:,}".replace(',', '.'))
    c5.metric('Uplift estimado', f'+{uplift_pct}%')

    if st.session_state['ab_tests']:
        st.caption(f"A/B realizados: {len(st.session_state['ab_tests'])}")

with tabs[2]:
    st.subheader('Calendário editorial (7 dias)')
    days = week_dates_from_today()
    labels = [d.strftime('%a %d/%m') for d in days]
    bucket = {label: [] for label in labels}
    for i, p in enumerate(st.session_state['posts'][:7]):
        bucket[labels[i]].append(p)
    cols = st.columns(7)
    for i, label in enumerate(labels):
        with cols[i]:
            st.markdown(f'**{label}**')
            if not bucket[label]:
                st.caption('— livre —')
            else:
                for e in bucket[label]:
                    st.success(f"{e.get('platform','').title()} · {e.get('title','Post')}")

st.markdown('---')
st.caption('© 2025 ContentForge v4.3 • Apple White • Streamlit-only (sem BD).')
