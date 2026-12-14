import streamlit as st
import rag

st.set_page_config(page_title="RvVb · Rechtspraak", page_icon="⚖️")
st.caption("RAAD VOOR VERGUNNINGSBETWISTINGEN")
st.title("Zoeken in rechtspraak")
with rag.connect() as db:
    rag.setup(db)
    count = db.execute("SELECT count(*) FROM arrest").fetchone()[0]
st.caption(f"{count:,} geïndexeerde documenten".replace(",", ".") + " · Lokale verzameling")
with st.form("zoeken"):
    question = st.text_input("Vraag, zoekterm of arrestnummer", max_chars=500,
                             placeholder="Hoe beoordeelt de Raad hinder door inkijk?")
    generate = st.checkbox("Maak ook een antwoord met bronverwijzingen")
    submit = st.form_submit_button("Zoeken", type="primary")
if submit and question.strip():
    if not count:
        st.info("Er zijn nog geen documenten geïndexeerd. Controleer de import.")
        st.stop()
    with st.spinner("Fragmenten zoeken…"):
        with rag.connect() as db:
            hits = rag.find(db, question.strip())
    if generate:
        st.subheader("Conceptantwoord")
        with st.spinner("Bronnen vergelijken…"):
            try:
                st.text(rag.answer(question, hits))
            except (OSError, ValueError, KeyError):
                st.warning("Antwoordmodel niet bereikbaar. De zoekresultaten blijven beschikbaar.")
    st.caption("Controleer de motivering in de originele pdf. Een fragment kan een partijstandpunt weergeven.")
    for i,(number,date,case,url,pos,text) in enumerate(hits,1):
        with st.container(border=True):
            st.subheader(f"[{i}] {number or 'Arrest zonder nummer'}")
            st.caption(f"{date or 'Datum onbekend'} · {case or 'Rol onbekend'} · Fragment {pos+1}")
            st.text(text)
            st.link_button("Open originele pdf", url)
