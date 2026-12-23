import os
import requests
import streamlit as st
import pandas as pd

BASE = 'https://api.football-data.org/v4'
TOKEN = os.getenv('FOOTBALL_TOKEN', '').strip()
st.set_page_config(page_title='Football AI Stats', page_icon='⚽', layout='wide')
st.title('⚽ Football AI Stats')
st.caption('Comparaison des statistiques des cinq derniers matchs terminés.')
if not TOKEN:
    st.error('Clé API manquante. Ajoute FOOTBALL_TOKEN dans les secrets de déploiement.')
    st.stop()
HEADERS = {'X-Auth-Token': TOKEN}

@st.cache_data(ttl=300)
def api(path, params=None):
    r = requests.get(BASE + path, headers=HEADERS, params=params, timeout=25)
    if r.status_code == 429:
        raise RuntimeError('Limite API atteinte. Attends environ une minute puis réessaie.')
    r.raise_for_status()
    return r.json()

@st.cache_data(ttl=1800)
def get_competitions(): return api('/competitions').get('competitions', [])
@st.cache_data(ttl=1800)
def get_teams(code): return api(f'/competitions/{code}/teams').get('teams', [])
@st.cache_data(ttl=300)
def get_matches(team_id): return api(f'/teams/{team_id}/matches', {'status':'FINISHED','limit':5}).get('matches', [])

def summarize(team, matches):
    w=d=l=gf=ga=played=0; rows=[]
    for m in matches:
        h,a=m['homeTeam'],m['awayTeam']; hs=m['score']['fullTime']['home']; aws=m['score']['fullTime']['away']
        if hs is None or aws is None: continue
        x,y=(hs,aws) if h['id']==team['id'] else (aws,hs)
        played+=1; gf+=x; ga+=y
        if x>y: w+=1; result='Victoire'
        elif x==y: d+=1; result='Nul'
        else: l+=1; result='Défaite'
        rows.append({'Date':m.get('utcDate','')[:10], 'Adversaire':a['name'] if h['id']==team['id'] else h['name'], 'Score':f'{hs} - {aws}', 'Résultat':result})
    s={'Matchs':played,'Victoires':w,'Nuls':d,'Défaites':l,'Buts marqués':gf,'Buts encaissés':ga,'Moy. buts marqués':round(gf/played,2) if played else 0,'Moy. buts encaissés':round(ga/played,2) if played else 0}
    return s, rows

try:
    comps=get_competitions()
    if not comps: st.warning('Aucune compétition disponible.'); st.stop()
    cmap={f"{c['name']} ({c.get('code','')})":c for c in comps}
    comp=cmap[st.selectbox('Compétition', list(cmap))]
    teams=get_teams(comp['code'])
    if len(teams)<2: st.warning('Pas assez d’équipes disponibles.'); st.stop()
    tmap={t['name']:t for t in teams}
    c1,c2=st.columns(2)
    n1=c1.selectbox('Équipe A',list(tmap))
    n2=c2.selectbox('Équipe B',list(tmap),index=1)
    if st.button('Comparer les statistiques',type='primary'):
        if n1==n2: st.warning('Choisis deux équipes différentes.')
        else:
            t1,t2=tmap[n1],tmap[n2]
            with st.spinner('Chargement des matchs…'):
                s1,r1=summarize(t1,get_matches(t1['id']))
                s2,r2=summarize(t2,get_matches(t2['id']))
            st.subheader(f'{n1} — {n2}')
            st.dataframe(pd.DataFrame([s1,s2],index=[n1,n2]).T,use_container_width=True)
            a,b=st.columns(2)
            a.markdown(f'**Derniers matchs — {n1}**'); a.dataframe(pd.DataFrame(r1),use_container_width=True,hide_index=True)
            b.markdown(f'**Derniers matchs — {n2}**'); b.dataframe(pd.DataFrame(r2),use_container_width=True,hide_index=True)
except Exception as e:
    st.error(f'Erreur : {e}')
st.caption('Statistiques historiques uniquement ; elles ne prédisent ni ne garantissent un résultat futur.')
